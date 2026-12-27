"""Simulation tests for MultiBeamScanner, MDIO, RFC-1071 IPv4 UDP, ControlDispatcher, Telemetry, Doppler, Cavitation, SelfTest, and Reboot."""

from __future__ import annotations

import struct
import sys
from pathlib import Path

from amaranth import Module
from amaranth.sim import Simulator

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "fpga"), str(ROOT)]

from fls_fpga.comms.control_dispatcher import ControlDispatcher
from fls_fpga.comms.mdio_ctrl import MdioController
from fls_fpga.comms.rgmii_rx import RgmiiUdpReceiver
from fls_fpga.comms.rgmii_udp import RgmiiUdpTransmitter
from fls_fpga.core.ecp5_reboot import Ecp5RebootController
from fls_fpga.core.self_test import BootSelfTest
from fls_fpga.dsp.beam_scanner import MultiBeamScanner
from fls_fpga.dsp.beamformer import BistaticDasBeamformerRtl
from fls_fpga.dsp.doppler_engine import SlowTimeDopplerEngine
from fls_fpga.peripherals.telemetry_poller import TelemetryPoller
from fls_fpga.safety.cavitation_guard import CavitationGuard
from tools.protocol.fls1 import ControlPayload, Fls1Codec, MessageType


def test_multi_beam_scanner_sweeps_beams_32ch_and_128ch():
    for channels in (32, 128):
        dut = MultiBeamScanner(BistaticDasBeamformerRtl(), max_channels=channels, max_beams=4)
        ch_shift = 5 if channels == 32 else 7
        results: dict[int, int] = {}

        async def bench(ctx):
            # Load channel samples = (4000, 0) on every channel
            for ch in range(channels):
                ctx.set(dut.ch_wr_en, 1)
                ctx.set(dut.ch_wr_addr, ch)
                ctx.set(dut.ch_wr_i, 4000)
                ctx.set(dut.ch_wr_q, 0)
                await ctx.tick()
            ctx.set(dut.ch_wr_en, 0)

            # Beam 0: coherent (+32767); Beam 1: alternating (+32767 / -32767) -> cancels to 0
            for beam in (0, 1):
                for ch in range(channels):
                    w_i = 32767 if (beam == 0 or (ch % 2 == 0)) else -32767
                    ctx.set(dut.w_wr_en, 1)
                    ctx.set(dut.w_wr_addr, (beam << ch_shift) | ch)
                    ctx.set(dut.w_wr_i, w_i)
                    ctx.set(dut.w_wr_q, 0)
                    await ctx.tick()
            ctx.set(dut.w_wr_en, 0)

            ctx.set(dut.active_channels, channels)
            ctx.set(dut.num_beams, 2)
            ctx.set(dut.scan_start, 1)
            await ctx.tick()
            ctx.set(dut.scan_start, 0)

            for _ in range(channels * 3 + 20):
                await ctx.tick()
                if ctx.get(dut.beam_valid) == 1:
                    results[ctx.get(dut.beam_index)] = ctx.get(dut.beam_mag)
                    if ctx.get(dut.beam_last) == 1:
                        break

        sim = Simulator(dut)
        sim.add_clock(1 / 16.384e6)
        sim.add_testbench(bench)
        sim.run()

        assert set(results.keys()) == {0, 1}
        assert results[0] > 3000
        # Alternating +-32767 Q15 pairs round by -1 LSB/pair under >>15 (|sum| >> 5 <= 2 -> >60 dB null)
        assert results[1] <= 4


def test_mdio_controller_reads_bmsr_link_up():
    dut = MdioController(phy_addr=1, clk_div=2)
    bmsr_word = 0x796D  # Bit 2 = 1 -> Link Up
    rd_val = 0
    link = 0

    async def bench(ctx):
        nonlocal rd_val, link
        ctx.set(dut.is_read, 1)
        ctx.set(dut.reg_addr, 1)  # BMSR
        ctx.set(dut.start, 1)
        await ctx.tick()
        ctx.set(dut.start, 0)

        prev_mdc = 0
        clk_edges = 0
        for _ in range(400):
            mdc = ctx.get(dut.mdc)
            if prev_mdc == 1 and mdc == 0:
                clk_edges += 1
            prev_mdc = mdc
            # PHY drives BMSR bits 15..0 during clocks 48..63
            if 48 <= clk_edges <= 63:
                bit_pos = 63 - clk_edges
                ctx.set(dut.mdio_i, (bmsr_word >> bit_pos) & 1)
            else:
                ctx.set(dut.mdio_i, 1)
            await ctx.tick()
            if ctx.get(dut.done) == 1:
                rd_val = ctx.get(dut.rd_data)
                link = ctx.get(dut.link_up)
                break

    sim = Simulator(dut)
    sim.add_clock(1 / 16.384e6)
    sim.add_testbench(bench)
    sim.run()

    assert rd_val == bmsr_word
    assert link == 1


def test_rgmii_udp_dynamic_ipv4_checksum_valid_rfc1071():
    tx = RgmiiUdpTransmitter(udp_port=5120)
    payload = b"FLS1" + bytes(range(28))  # 32-byte UDP payload
    out: list[int] = []

    async def bench(ctx):
        ctx.set(tx.out_ready, 1)
        ctx.set(tx.udp_payload_len, len(payload))
        idx = 0
        for _ in range(600):
            if idx < len(payload):
                ctx.set(tx.in_valid, 1)
                ctx.set(tx.in_byte, payload[idx])
                ctx.set(tx.in_last, 1 if idx == len(payload) - 1 else 0)
            else:
                ctx.set(tx.in_valid, 0)
                ctx.set(tx.in_last, 0)
            if ctx.get(tx.in_ready) == 1 and idx < len(payload):
                idx += 1
            await ctx.tick()
            if ctx.get(tx.out_valid) and ctx.get(tx.out_ready):
                out.append(ctx.get(tx.out_byte))
            if ctx.get(tx.out_last) and ctx.get(tx.out_valid) \
                    and ctx.get(tx.out_ready):
                break

    sim = Simulator(tx)
    sim.add_clock(1 / 16.384e6)
    sim.add_testbench(bench)
    sim.run()

    raw = bytes(out)
    # Byte stream is a complete Ethernet frame: 8B preamble+SFD,
    # 14B Ethernet header, then the 20-byte IPv4 header.
    ip_hdr = raw[22:42]
    words = struct.unpack("!10H", ip_hdr)
    total = sum(words)
    folded = (total & 0xFFFF) + (total >> 16)
    assert (folded & 0xFFFF) == 0xFFFF
    assert words[1] == len(payload) + 28


def test_control_dispatcher_and_telemetry_poller():
    # 1. ControlDispatcher decodes real FLS1 ControlPayload via RgmiiUdpReceiver
    codec = Fls1Codec()
    ctrl_msg = ControlPayload(settings_id=99, range_m_x10=350, tx_vpp=160, waveform_mode=1, raw_iq_enable=1, rearm_hv=1)
    wire = b"\x55" * 7 + b"\xD5" + bytes(42) + codec.encode_message(MessageType.CONTROL, 12, 500, ctrl_msg)

    rx = RgmiiUdpReceiver()
    disp = ControlDispatcher()
    top = Module()
    top.submodules.rx = rx
    top.submodules.disp = disp
    top.d.comb += [
        disp.rx_frame_ok.eq(rx.frame_ok),
        disp.rx_msg_type.eq(rx.msg_type),
        disp.rx_seq.eq(rx.sequence),
        disp.rx_pl_valid.eq(rx.pl_valid),
        disp.rx_pl_byte.eq(rx.pl_byte),
        disp.rx_pl_index.eq(rx.pl_index),
    ]
    got_ack = False
    got_rearm = False
    snap: dict[str, int] = {}

    async def bench_ctrl(ctx):
        nonlocal got_ack, got_rearm
        # MAC forwards the Ethernet FCS too: rx_last must fall after the
        # FLS1 CRC bytes or it pre-empts the final comparison.
        padded = wire + b"\xde\xad\xbe\xef"
        ctx.set(rx.rx_valid, 1)
        for i, b in enumerate(padded):
            ctx.set(rx.rx_byte_in, b)
            ctx.set(rx.rx_last, 1 if i == len(padded) - 1 else 0)
            await ctx.tick()
            if ctx.get(disp.ack_pulse) == 1:
                got_ack = True
            if ctx.get(disp.rearm_hv_pulse) == 1:
                got_rearm = True
        ctx.set(rx.rx_valid, 0)
        ctx.set(rx.rx_last, 0)
        for _ in range(40):
            await ctx.tick()
            if ctx.get(disp.ack_pulse) == 1:
                got_ack = True
            if ctx.get(disp.rearm_hv_pulse) == 1:
                got_rearm = True
        snap["sid"] = ctx.get(disp.settings_id)
        snap["rng"] = ctx.get(disp.range_m_x10)
        snap["vpp"] = ctx.get(disp.tx_vpp)
        snap["wf"] = ctx.get(disp.waveform_mode)
        snap["raw"] = ctx.get(disp.raw_iq_enable)

    sim = Simulator(top)
    sim.add_clock(1 / 16.384e6)
    sim.add_testbench(bench_ctrl)
    sim.run()
    assert got_ack and got_rearm
    assert snap == {"sid": 99, "rng": 350, "vpp": 160, "wf": 1, "raw": 1}

    # 2. TelemetryPoller polls all 4 carrier I2C sensors (IMU, Mag, ADS1115, HDC2080)
    poller = TelemetryPoller(i2c_clk_div=1)
    online = 0

    async def bench_poller(ctx):
        nonlocal online
        ctx.set(poller.sda_in, 0)  # All 4 I2C devices ACK
        ctx.set(poller.poll_start, 1)
        await ctx.tick()
        ctx.set(poller.poll_start, 0)
        for _ in range(1200):
            await ctx.tick()
            if ctx.get(poller.poll_done) == 1:
                online = ctx.get(poller.sensors_online)
                break

    sim_p = Simulator(poller)
    sim_p.add_clock(1 / 16.384e6)
    sim_p.add_testbench(bench_poller)
    sim_p.run()
    assert online == 0b1111


def test_doppler_cavitation_boot_selftest_and_reboot():
    # 1. Slow-Time Doppler separates stationary boulder vs moving fish (+ and - velocity)
    dop = SlowTimeDopplerEngine()
    outs: list[tuple[int, int, int]] = []

    async def bench_dop_collect(ctx):
        vectors = [
            (2000, 1000, 2000, 1000),
            (1732, 1000, 2000, 0),
            (1732, -1000, 2000, 0),
        ]
        for idx in range(len(vectors) + 4):
            if idx < len(vectors):
                ci, cq, pi, pq = vectors[idx]
                ctx.set(dop.cur_i, ci); ctx.set(dop.cur_q, cq)
                ctx.set(dop.prev_i, pi); ctx.set(dop.prev_q, pq)
                ctx.set(dop.in_valid, 1)
            else:
                ctx.set(dop.in_valid, 0)
            await ctx.tick()
            if ctx.get(dop.out_valid) == 1:
                outs.append((ctx.get(dop.mti_power), ctx.get(dop.vel_signed), ctx.get(dop.is_moving)))

    sim_d = Simulator(dop)
    sim_d.add_clock(1 / 16.384e6)
    sim_d.add_testbench(bench_dop_collect)
    sim_d.run()
    assert outs[0] == (0, 0, 0)
    assert outs[1][2] == 1 and outs[1][1] > 0
    assert outs[2][2] == 1 and outs[2][1] < 0

    # 2. CavitationGuard steps back 20 V when echo stagnates after Vpp increase
    cav = CavitationGuard()
    cav_res: tuple[int, int] = (0, 0)

    async def bench_cav(ctx):
        nonlocal cav_res
        for vpp, energy in ((100, 5000), (120, 5200)):  # +20 V but only +4% echo -> cavitation!
            ctx.set(cav.active_vpp, vpp)
            ctx.set(cav.echo_energy, energy)
            ctx.set(cav.ping_eval, 1)
            await ctx.tick()
            ctx.set(cav.ping_eval, 0)
            await ctx.tick()
        cav_res = (ctx.get(cav.cavitation_detected), ctx.get(cav.recommended_vpp))

    sim_c = Simulator(cav)
    sim_c.add_clock(1 / 16.384e6)
    sim_c.add_testbench(bench_cav)
    sim_c.run()
    assert cav_res == (1, 100)

    # 3. BootSelfTest (SW-2) detects a single disconnected element during CAL_DRV pulse
    st = BootSelfTest(min_cal_amp=200, max_noise_amp=150)
    st_res: tuple[int, int] = (0, 0)

    async def bench_st(ctx):
        nonlocal st_res
        ctx.set(st.start, 1)
        await ctx.tick()
        ctx.set(st.start, 0)
        # Noise phase: 4 quiet channels (amp=40 <= 150)
        for ch in range(4):
            assert ctx.get(st.cal_drv) == 0
            ctx.set(st.sample_valid, 1)
            ctx.set(st.sample_last, 1 if ch == 3 else 0)
            ctx.set(st.sample_i, 20); ctx.set(st.sample_q, 20)
            await ctx.tick()
        # CAL phase: ch 2 disconnected (amp=10 < 200), others healthy (amp=600)
        for ch in range(4):
            assert ctx.get(st.cal_drv) == 1
            ctx.set(st.sample_valid, 1)
            ctx.set(st.sample_last, 1 if ch == 3 else 0)
            val = 5 if ch == 2 else 300
            ctx.set(st.sample_i, val); ctx.set(st.sample_q, val)
            await ctx.tick()
        ctx.set(st.sample_valid, 0)
        await ctx.tick()
        st_res = (ctx.get(st.passed), ctx.get(st.fault_count))

    sim_s = Simulator(st)
    sim_s.add_clock(1 / 16.384e6)
    sim_s.add_testbench(bench_st)
    sim_s.run()
    assert st_res == (0, 1)

    # 4. Ecp5RebootController waits for TX drain before triggering reconfiguration
    rb = Ecp5RebootController(ack_drain_cycles=4)
    trig = 0

    async def bench_rb(ctx):
        nonlocal trig
        ctx.set(rb.tx_busy, 1)
        ctx.set(rb.reboot_req, 1)
        await ctx.tick()
        ctx.set(rb.reboot_req, 0)
        for _ in range(5):
            await ctx.tick()
            assert ctx.get(rb.reconfig_trigger) == 0  # Held off while ACK transmits
        ctx.set(rb.tx_busy, 0)
        for _ in range(8):
            await ctx.tick()
        trig = ctx.get(rb.reconfig_trigger)

    sim_r = Simulator(rb)
    sim_r.add_clock(1 / 16.384e6)
    sim_r.add_testbench(bench_rb)
    sim_r.run()
    assert trig == 1
