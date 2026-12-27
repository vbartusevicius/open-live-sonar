"""Simulation tests for I2C EEPROM slot auto-detect, 64 MB HyperRAM, FLS1 CRC32 framer, RGMII, and Scheduler."""

from __future__ import annotations

import sys
from pathlib import Path

from amaranth.sim import Simulator

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "fpga"), str(ROOT)]

from fls_fpga.comms.fls1_framer import Fls1Framer
from fls_fpga.comms.rgmii_udp import RgmiiUdpTransmitter
from fls_fpga.core.ping_scheduler import PingScheduler, SchedulerTimings
from fls_fpga.peripherals.hyperram_ctrl import HyperRamController
from fls_fpga.peripherals.sensor_hub import SensorHub
from tools.protocol.fls1 import Fls1Codec, MessageType


def test_sensor_hub_auto_detects_partial_slots_on_carrier_128():
    dut = SensorHub(slots=4, i2c_clk_div=1)
    # Simulate 24LC02B ACK (pull SDA low during 9th bit) on slots 0 and 2 only (64ch populated)
    populated_mask = 0b0101
    detected = 0

    async def bench(ctx):
        nonlocal detected
        ctx.set(dut.probe_start, 1)
        await ctx.tick()
        ctx.set(dut.probe_start, 0)
        for _ in range(800):
            # When master releases SDA during ACK bit (slot_sda_oe == 0 while SCL is active), populated slots pull low
            sda_in = 0b1111
            for s in range(4):
                if (populated_mask >> s) & 1:
                    sda_in &= ~(1 << s)
            ctx.set(dut.slot_sda_in, sda_in)
            await ctx.tick()
            if ctx.get(dut.probe_done) == 1:
                detected = ctx.get(dut.slot_present_mask)
                break

    sim = Simulator(dut)
    sim.add_clock(1 / 16.384e6)
    sim.add_testbench(bench)
    sim.run()

    assert detected == populated_mask


def test_hyperram_dual_chip_select_write_and_read():
    dut = HyperRamController(latency_cycles=4)
    seen_cs0 = False
    seen_cs1 = False
    read_val = 0

    async def bench(ctx):
        nonlocal seen_cs0, seen_cs1, read_val
        # 1. Write 0xCAFE to bank 0 (addr bit 25 == 0 -> CS0_N low)
        ctx.set(dut.req_valid, 1)
        ctx.set(dut.req_write, 1)
        ctx.set(dut.req_addr, 0x0000123)
        ctx.set(dut.req_wdata, 0xCAFE)
        await ctx.tick()
        ctx.set(dut.req_valid, 0)
        for _ in range(30):
            await ctx.tick()
            if ctx.get(dut.cs0_n) == 0:
                seen_cs0 = True
                assert ctx.get(dut.cs1_n) == 1
            if ctx.get(dut.resp_valid) == 1:
                break

        await ctx.tick()
        # 2. Read from bank 1 (addr bit 25 == 1 -> CS1_N low), mock returning 0xBEEF
        ctx.set(dut.req_valid, 1)
        ctx.set(dut.req_write, 0)
        ctx.set(dut.req_addr, (1 << 25) | 0x0000055)
        await ctx.tick()
        ctx.set(dut.req_valid, 0)
        oe_low_cycles = 0
        for _ in range(30):
            if ctx.get(dut.cs1_n) == 0:
                seen_cs1 = True
                assert ctx.get(dut.cs0_n) == 1
            if ctx.get(dut.dq_oe) == 0 and ctx.get(dut.cs1_n) == 0:
                # 5 latency cycles (cnt 4..0) -> cycle 5 is DATA_XFER hi byte (0xBE), cycle 6 is lo byte (0xEF)
                ctx.set(dut.dq_i, 0xBE if oe_low_cycles <= 5 else 0xEF)
                oe_low_cycles += 1
            await ctx.tick()
            if ctx.get(dut.resp_valid) == 1:
                read_val = ctx.get(dut.resp_rdata)
                break

    sim = Simulator(dut)
    sim.add_clock(1 / 16.384e6)
    sim.add_testbench(bench)
    sim.run()

    assert seen_cs0 and seen_cs1
    assert read_val == 0xBEEF


def test_hardware_fls1_framer_decodes_cleanly_with_python_fls1_codec():
    dut = Fls1Framer()
    payload = b"\x11\x22\x33\x44\x55\x66\x77\x88"
    emitted = bytearray()

    async def bench(ctx):
        ctx.set(dut.msg_type, int(MessageType.BEAM_FRAME))
        ctx.set(dut.sequence, 0x01020304)
        ctx.set(dut.timestamp_us, 0x00000001_00001234)
        ctx.set(dut.payload_len, len(payload))
        ctx.set(dut.out_ready, 1)
        ctx.set(dut.start, 1)
        await ctx.tick()
        ctx.set(dut.start, 0)

        pl_idx = 0
        for _ in range(64):
            if pl_idx < len(payload):
                ctx.set(dut.payload_valid, 1)
                ctx.set(dut.payload_byte, payload[pl_idx])
            else:
                ctx.set(dut.payload_valid, 0)
            if ctx.get(dut.out_valid) == 1:
                emitted.append(ctx.get(dut.out_byte))
                is_last = ctx.get(dut.out_last) == 1
                if ctx.get(dut.payload_ready) == 1 and pl_idx < len(payload):
                    pl_idx += 1
                await ctx.tick()
                if is_last:
                    break
            else:
                await ctx.tick()

    sim = Simulator(dut)
    sim.add_clock(1 / 16.384e6)
    sim.add_testbench(bench)
    sim.run()

    # Decode raw RTL bytes directly with the host Python FLS1 protocol reader!
    frame = Fls1Codec().decode_frame(bytes(emitted))
    assert frame.header.msg_type == MessageType.BEAM_FRAME
    assert frame.header.sequence == 0x01020304
    assert frame.header.timestamp_us == 0x00000001_00001234
    assert frame.payload == payload


def test_rgmii_udp_transmitter_and_ping_scheduler_lifecycle():
    tx = RgmiiUdpTransmitter()
    sent = False

    async def bench_tx(ctx):
        nonlocal sent
        data = b"FLS1" + b"\xAA" * 8
        idx = 0
        for step in range(260):
            # consumer mostly ready with periodic stalls (back-pressure)
            ctx.set(tx.out_ready, 0 if step % 7 == 6 else 1)
            if idx < len(data):
                ctx.set(tx.in_valid, 1)
                ctx.set(tx.in_byte, data[idx])
                ctx.set(tx.in_last, 1 if idx == len(data) - 1 else 0)
            else:
                ctx.set(tx.in_valid, 0)
            if ctx.get(tx.in_ready) == 1 and idx < len(data):
                idx += 1
            await ctx.tick()
            if ctx.get(tx.frame_sent) == 1:
                sent = True
                break

    sim = Simulator(tx)
    sim.add_clock(1 / 16.384e6)
    sim.add_testbench(bench_tx)
    sim.run()
    assert sent

    # PingScheduler completes full BOOT_PROBE -> TX -> RX -> STREAM -> FAULT_LOCKOUT cycle
    sched = PingScheduler(SchedulerTimings(hv_charge_cycles=2, rx_window_cycles=4, inter_ping_cycles=2))
    states: set[int] = set()
    seq_end = 0

    async def bench_sched(ctx):
        nonlocal seq_end
        ctx.set(sched.slot_present_mask, 0b1111)
        ctx.set(sched.jitter_cycles, 2)
        for step in range(40):
            st = ctx.get(sched.state_code)
            states.add(st)
            ctx.set(sched.probe_done, 1 if st == 0 and step >= 2 else 0)
            ctx.set(sched.tx_done, 1 if st == 5 else 0)
            ctx.set(sched.rx_blanking, 0)
            ctx.set(sched.framer_busy, 0)
            if step == 30:
                ctx.set(sched.safety_inhibit, 1)
            await ctx.tick()
        seq_end = ctx.get(sched.ping_sequence)

    sim_s = Simulator(sched)
    sim_s.add_clock(1 / 16.384e6)
    sim_s.add_testbench(bench_sched)
    sim_s.run()

    assert seq_end >= 1
    assert {0, 2, 3, 5, 7, 8, 9}.issubset(states)
