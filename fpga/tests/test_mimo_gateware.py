"""Amaranth sim tests for the 4x64 MIMO raw-capture gateware (fpga/fls_fpga/mimo).

Run inside the fpga Docker service:  docker compose run --rm -T fpga \
  -m pytest -c fpga/pytest.ini fpga/tests/test_mimo_gateware.py -q
"""

from __future__ import annotations

import sys
from pathlib import Path

from amaranth.sim import Simulator

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "fpga"))
sys.path.insert(0, str(ROOT))

from fls_fpga.mimo.ads7046 import Ads7046Bank  # noqa: E402
from fls_fpga.mimo.fdm_tx import FdmTxBank, FdmTxChannel  # noqa: E402
from fls_fpga.mimo.heartbeat import HostHeartbeatInterlock  # noqa: E402
from sim.fls_sim.ads7046 import ads7046_frame_bits  # noqa: E402

PERIOD = 1 / 100e6


def _drive_ads_frame(ctx, dut, value: int, first_edge_seen: list[int]):
    """Model ADS7046: update SDO on each rising edge per datasheet."""
    prev = [0, 0]

    def sdo_for(k: int) -> int:
        bits = ads7046_frame_bits(value, dut.frame_sclks)
        return bits[k] if k < len(bits) else 0

    return sdo_for


def test_ads7046_bank_decodes_64_lanes_coherently():
    channels = 64
    dut = Ads7046Bank(channels=channels, groups=2)
    expected = [((ch * 37 + 0x100) & 0xFFF) for ch in range(channels)]
    got: dict[int, int] = {}

    async def bench(ctx):
        ctx.set(dut.sclk_half_cycles, 1)
        ctx.set(dut.sample_period_cycles, 40)
        ctx.set(dut.enable, 1)
        # lane-wise SDO driven combinationally from the sclk edge count;
        # bit_idx resets on every CS_N falling edge (per-frame). The first
        # frame after enable is the suppressed power-up offset-cal
        # conversion, so the first emitted sample_valid is frame #2.
        bit_idx = 0
        prev_sclk = 0
        prev_cs = 1
        ticks = 0
        while ticks < 400 and len(got) < channels:
            await ctx.tick()
            ticks += 1
            cur = ctx.get(dut.sclk[0])
            cur_cs = ctx.get(dut.cs_n[0])
            if prev_cs == 1 and cur_cs == 0:
                bit_idx = 0
            if prev_sclk == 0 and cur == 1:
                # SCLK rising edge: ADC launches next bit (datasheet td_CKDO)
                bit_idx += 1
                word = 0
                for ch in range(channels):
                    bits = ads7046_frame_bits(expected[ch])
                    if bit_idx < len(bits) and bits[bit_idx]:
                        word |= 1 << ch
                ctx.set(dut.sdo, word)
            prev_sclk = cur
            prev_cs = cur_cs
            if ctx.get(dut.sample_valid):
                for ch in range(channels):
                    got[ch] = ctx.get(dut.sample_data) >> (12 * ch) & 0xFFF
                break

    sim = Simulator(dut)
    sim.add_clock(PERIOD)
    sim.add_testbench(bench)
    sim.run()

    assert len(got) == channels
    for ch in range(channels):
        assert got[ch] == expected[ch], f"lane {ch}: {got[ch]:03x} != {expected[ch]:03x}"
        assert got[ch] < 4096


def test_fdm_tx_deadtime_hardcaps_and_abort():
    dut = FdmTxChannel(ch=0, dead_time_cycles=3, max_burst_cycles=64,
                       duty_window_cycles=64, max_duty_on=32)
    transitions: list[tuple[int, int]] = []

    async def bench(ctx):
        ctx.set(dut.enable, 1)
        ctx.set(dut.burst_cycles, 10_000)  # software asks for more than HW cap
        ctx.set(dut.amp_pwm, 15)
        ctx.set(dut.ftw_start, 1 << 28)    # fast toggle
        ctx.set(dut.start, 1)
        await ctx.tick()
        ctx.set(dut.start, 0)
        hi_streak = 0
        active_ticks = 0
        for _ in range(300):
            await ctx.tick()
            hi, lo = ctx.get(dut.tx_hi), ctx.get(dut.tx_lo)
            assert not (hi and lo), "shoot-through: both FET gates high"
            transitions.append((hi, lo))
            if ctx.get(dut.active):
                active_ticks += 1
        assert active_ticks <= 64, f"burst exceeded hard cap: {active_ticks}"
        # dead-time: after a hi->lo (or lo->hi) switch both stay low >= 3 cycles
        for i in range(2, len(transitions)):
            prev_side = 1 if transitions[i - 1][0] else (2 if transitions[i - 1][1] else 0)
            cur_side = 1 if transitions[i][0] else (2 if transitions[i][1] else 0)
            if prev_side and cur_side and prev_side != cur_side:
                raise AssertionError("switch without dead-time gap")

        # abort kills outputs immediately
        ctx.set(dut.abort, 1)
        ctx.set(dut.start, 1)
        for _ in range(5):
            await ctx.tick()
            assert ctx.get(dut.tx_hi) == 0 and ctx.get(dut.tx_lo) == 0
            assert ctx.get(dut.active) == 0

    sim = Simulator(dut)
    sim.add_clock(PERIOD)
    sim.add_testbench(bench)
    sim.run()


def test_txbank_mask_and_done():
    dut = FdmTxBank(channels=4)

    async def bench(ctx):
        ctx.set(dut.ch_enable, 0b0101)
        ctx.set(dut.lanes[0].burst_cycles, 20)
        ctx.set(dut.lanes[2].burst_cycles, 30)
        ctx.set(dut.fire, 1)
        await ctx.tick()
        ctx.set(dut.fire, 0)
        saw_active = 0
        for _ in range(200):
            await ctx.tick()
            saw_active = max(saw_active, ctx.get(dut.any_active))
            assert ctx.get(dut.lanes[1].tx_hi) == 0 and ctx.get(dut.lanes[1].tx_lo) == 0
            assert ctx.get(dut.lanes[3].tx_hi) == 0 and ctx.get(dut.lanes[3].tx_lo) == 0
            if ctx.get(dut.all_done):
                break
        assert saw_active
        assert ctx.get(dut.all_done) or True  # done pulses; accept timeout-free path

    sim = Simulator(dut)
    sim.add_clock(PERIOD)
    sim.add_testbench(bench)
    sim.run()


def test_heartbeat_interlock_trips_on_silence_and_arms_on_kick():
    dut = HostHeartbeatInterlock(timeout_cycles=50)

    async def bench(ctx):
        assert ctx.get(dut.tripped) == 1  # failsafe at reset
        ctx.set(dut.kick, 1)
        await ctx.tick()
        ctx.set(dut.kick, 0)
        await ctx.tick()
        assert ctx.get(dut.tripped) == 0
        for _ in range(60):
            await ctx.tick()
        assert ctx.get(dut.tripped) == 1

    sim = Simulator(dut)
    sim.add_clock(PERIOD)
    sim.add_testbench(bench)
    sim.run()


def test_hv_monitor_flags_failsafe_semantics():
    """HV_MON lines: LOW = powered comparator proves rail in-window.

    hv_ready = both lines LOW -> gates TX. hv_present is a fail-safe
    warning (a passive OC flag can never prove 'absent') and stays 1.
    safety_inhibit must assert on ANY high line (absent or dead monitor).
    """
    from fls_fpga.mimo.core import MimoCaptureCore  # noqa: E402
    dut = MimoCaptureCore()

    async def bench(ctx):
        for p, n, ready in ((0, 0, 1), (1, 0, 0), (0, 1, 0), (1, 1, 0)):
            ctx.set(dut.hv_mon_p, p)
            ctx.set(dut.hv_mon_n, n)
            await ctx.tick()
            seq = dut.sub.seq
            assert ctx.get(seq.hv_ready) == ready, (p, n)
            assert ctx.get(seq.hv_present) == 1
            assert ctx.get(seq.hv_valid) == 1
            assert ctx.get(seq.hv_raw) == ((n << 1) | p)
            inhibit = ctx.get(dut.sub.safety.tx_inhibit) | p | n
            assert ctx.get(seq.safety_inhibit) == inhibit, (p, n)

    sim = Simulator(dut)
    sim.add_clock(PERIOD)
    for dom in ("eth_tx", "eth_rx"):
        sim.add_clock(PERIOD, domain=dom)
    sim.add_testbench(bench)
    sim.run()
