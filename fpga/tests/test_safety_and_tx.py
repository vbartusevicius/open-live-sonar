"""Simulation tests for hardware safety interlocks, TX Vpp ramp limiting, CW/CHIRP, and dead-time."""

from __future__ import annotations

import sys
from pathlib import Path

from amaranth.sim import Simulator

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "fpga"))

from fls_fpga.domain.value_objects import SafetyThresholds, TxLimits
from fls_fpga.safety.interlocks import (
    HardwareOvpInterlock,
    LeakHumidityInterlock,
    OverTempInterlock,
    SubmersionInterlock,
)
from fls_fpga.safety.supervisor import CompositeSafetySupervisor
from fls_fpga.tx.pulser_ctrl import TxPulserController
from fls_fpga.tx.waveforms import CwBurstStrategy, LfmChirpStrategy


def test_composite_safety_ovp_submersion_overtemp_leak_and_vpp_ramp():
    # Compact submersion window (64 cycles): wet <= 6 edges, dry >= 7 edges
    th = SafetyThresholds(submersion_window_cycles=64, submersion_max_wet_edges=7, max_pulser_temp_raw=20000)
    ovp = HardwareOvpInterlock(bit_index=0)
    sub = SubmersionInterlock(th, bit_index=1)
    temp = OverTempInterlock(th, bit_index=2)
    leak = LeakHumidityInterlock(bit_index=3)
    dut = CompositeSafetySupervisor([ovp, sub, temp, leak], TxLimits())

    async def bench(ctx):
        ctx.set(ovp.hv_trip_n, 1)
        ctx.set(leak.hum_int_n, 1)
        ctx.set(temp.pulser_temp_raw, 10000)
        ctx.set(dut.hv_bst_req, 1)

        # Startup is fail-safe inhibited until a wet submersion window completes
        await ctx.tick()
        assert ctx.get(dut.tx_inhibit) == 1
        assert ctx.get(dut.hv_bst_en_safe) == 0

        # Feed wet SUB_OSC (~3 edges in 64 cycles) -> clears submersion inhibit
        for c in range(70):
            ctx.set(sub.sub_osc, 1 if (c % 20) < 10 else 0)
            await ctx.tick()
        assert ctx.get(dut.tx_inhibit) == 0
        assert ctx.get(dut.hv_bst_en_safe) == 1

        # Startup fail-safe inhibit held active_vpp at 50 Vpp; verify clamping (250 -> 200) and <= 20 V/ping ramp
        ctx.set(dut.requested_vpp, 250)
        for expected in (70, 90, 110, 130, 150, 170, 190, 200, 200):
            ctx.set(dut.ping_strobe, 1)
            await ctx.tick()
            ctx.set(dut.ping_strobe, 0)
            await ctx.tick()
            assert ctx.get(dut.active_vpp) == expected

        # OVP hardware trip latches sticky even after hv_trip_n returns high
        ctx.set(ovp.hv_trip_n, 0)
        for _ in range(4):
            await ctx.tick()
        assert ctx.get(dut.tx_inhibit) == 1
        assert (ctx.get(dut.trip_flags) & 0b0001) == 1
        assert ctx.get(dut.active_vpp) == 50  # Drops back to min_vpp on fault

        ctx.set(ovp.hv_trip_n, 1)
        for _ in range(4):
            await ctx.tick()
        assert ctx.get(dut.tx_inhibit) == 1  # Still latched!

        # Explicit rearm clears OVP latch
        ctx.set(dut.rearm, 1)
        await ctx.tick()
        ctx.set(dut.rearm, 0)
        await ctx.tick()
        assert (ctx.get(dut.trip_flags) & 0b0001) == 0

        # Dry air SUB_OSC (~16 edges in 64 cycles >= 7) over two windows guarantees full dry window capture
        for c in range(130):
            ctx.set(sub.sub_osc, 1 if (c % 4) < 2 else 0)
            await ctx.tick()
        assert (ctx.get(dut.trip_flags) & 0b0010) != 0
        assert ctx.get(dut.tx_inhibit) == 1

        # Over-temperature and leak alarms set their respective trip bits
        ctx.set(temp.pulser_temp_raw, 25000)
        ctx.set(leak.hum_int_n, 0)
        for _ in range(3):
            await ctx.tick()
        assert (ctx.get(dut.trip_flags) & 0b1100) == 0b1100

    sim = Simulator(dut)
    sim.add_clock(1 / 16.384e6)
    sim.add_testbench(bench)
    sim.run()


def test_tx_pulser_dead_time_cw_chirp_and_jitter():
    dut = TxPulserController(
        [CwBurstStrategy(half_period_cycles=8), LfmChirpStrategy(fcw_start=516_096, fcw_step=512, step_div=1)],
        TxLimits(dead_time_cycles=2),
    )

    async def bench(ctx):
        ctx.set(dut.safety_inhibit, 0)
        ctx.set(dut.blanking_cycles, 10)
        ctx.set(dut.burst_cycles, 64)

        for wf_sel in (0, 1):
            ctx.set(dut.waveform_sel, wf_sel)
            ctx.set(dut.start, 1)
            await ctx.tick()
            ctx.set(dut.start, 0)

            seen_a = 0
            seen_b = 0
            prev_pair = (0, 0)
            for _ in range(90):
                await ctx.tick()
                a = ctx.get(dut.tx_ina)
                b = ctx.get(dut.tx_inb)
                # Hard MOSFET shoot-through invariant: TX_INA and TX_INB NEVER simultaneously high
                assert not (a and b), "Shoot-through violation: TX_INA & TX_INB both high!"
                # Mandatory dead-time invariant: cannot jump directly (1,0) <-> (0,1) without (0,0) gap
                assert not ((prev_pair == (1, 0) and (a, b) == (0, 1)) or (prev_pair == (0, 1) and (a, b) == (1, 0)))
                seen_a += a
                seen_b += b
                prev_pair = (a, b)
            assert seen_a > 5 and seen_b > 5

        # Per-ping random jitter (IMG-12) advances through distinct delays
        jitters = set()
        for _ in range(16):
            ctx.set(dut.jitter_step, 1)
            await ctx.tick()
            jitters.add(ctx.get(dut.jitter_cycles))
        assert len(jitters) >= 14

    sim = Simulator(dut)
    sim.add_clock(1 / 16.384e6)
    sim.add_testbench(bench)
    sim.run()
