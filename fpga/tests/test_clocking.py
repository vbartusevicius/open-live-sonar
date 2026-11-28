"""Simulation tests for coherent ClockTree and 32ch/128ch ClockGate policies."""

from __future__ import annotations

import sys
from pathlib import Path

from amaranth.sim import Simulator

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "fpga"))

from fls_fpga.clocking.clock_gate import ClockGatePolicyFactory
from fls_fpga.clocking.clock_tree import ClockTree


def test_clock_tree_exact_coherent_dividers_and_gray_quadrature():
    dut = ClockTree()
    buck_edges = 0
    imu_edges = 0
    lo_seq: list[tuple[int, int]] = []
    ts_end = 0

    async def bench(ctx):
        nonlocal buck_edges, imu_edges, ts_end
        prev_buck = ctx.get(dut.buck_sync_2m)
        prev_imu = ctx.get(dut.imu_clk32k)
        prev_lo = (ctx.get(dut.lo_s0), ctx.get(dut.lo_s1))
        lo_seq.append(prev_lo)
        # 2048 cycles at 16.384 MHz = exactly 125.000 us
        for _ in range(2048):
            await ctx.tick()
            b = ctx.get(dut.buck_sync_2m)
            im = ctx.get(dut.imu_clk32k)
            lo = (ctx.get(dut.lo_s0), ctx.get(dut.lo_s1))
            if b == 1 and prev_buck == 0:
                buck_edges += 1
            if im == 1 and prev_imu == 0:
                imu_edges += 1
            if lo != prev_lo:
                # Gray-code invariant: strictly 1 bit changes on every LO transition
                hamming = (lo[0] ^ prev_lo[0]) + (lo[1] ^ prev_lo[1])
                assert hamming == 1, f"Glitch transition {prev_lo} -> {lo}"
                lo_seq.append(lo)
            prev_buck, prev_imu, prev_lo = b, im, lo
        ts_end = ctx.get(dut.timestamp_us)

    sim = Simulator(dut)
    sim.add_clock(1 / 16.384e6)
    sim.add_testbench(bench)
    sim.run()

    # 2048 cycles / 8 = 256 buck cycles (2.048 MHz); 2048 / 500 = 4 IMU rising edges (32.768 kHz)
    assert buck_edges == 256
    assert imu_edges == 4
    assert ts_end == 125
    assert lo_seq[:5] == [(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]


def test_clock_gate_policies_32ch_static_vs_128ch_dynamic():
    # 32-ch static policy keeps single slot permanently enabled (clk_en_n == 0)
    gate32 = ClockGatePolicyFactory.create(slots=1, has_per_slot_gate=False)
    sim32 = Simulator(gate32)

    async def bench32(ctx):
        ctx.set(gate32.slot_enable_mask, 0)
        assert ctx.get(gate32.clk_en_n) == 0

    sim32.add_testbench(bench32)
    sim32.run()

    # 128-ch per-slot policy drives active-low S1..S4_CLK_EN_N so empty slots stay silent Hi-Z
    gate128 = ClockGatePolicyFactory.create(slots=4, has_per_slot_gate=True)
    sim128 = Simulator(gate128)
    sim128.add_clock(1 / 16.384e6)

    async def bench128(ctx):
        # Reset default: all slots Hi-Z (0b1111) until EEPROM probe confirms population
        assert ctx.get(gate128.clk_en_n) == 0b1111
        for mask in (0b0001, 0b0011, 0b0101, 0b1111, 0b0000):
            ctx.set(gate128.slot_enable_mask, mask)
            await ctx.tick()
            assert ctx.get(gate128.clk_en_n) == ((~mask) & 0xF)

    sim128.add_testbench(bench128)
    sim128.run()
