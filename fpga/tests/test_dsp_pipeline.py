"""Bit-exact FPGA DSP verification against C++20 dsp/ golden vectors (32ch & 128ch, DAT-3)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from amaranth.sim import Simulator

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "fpga"))

from fls_fpga.dsp.beamformer import BistaticDasBeamformerRtl, RawIqPassthroughStrategy
from fls_fpga.dsp.dc_cal_stage import DcCalStage
from fls_fpga.dsp.matched_filter import MatchedFilterFir


def _load_cpp_golden(channels: int) -> dict:
    cli = ROOT / "build" / "dsp" / "fls_dsp_golden"
    assert cli.exists(), f"Missing compiled C++20 golden binary {cli}"
    out = subprocess.check_output(
        [str(cli), "--channels", str(channels), "--range", "15.0", "--angle-deg", "12.0", "--temp-c", "4.0"],
        text=True,
    )
    return json.loads(out)


def test_dc_cal_stage_removes_offset_and_applies_complex_weight():
    dut = DcCalStage()
    got: list[tuple[int, int]] = []

    async def bench(ctx):
        # Rotate (1000, 0) by +90 deg using weight (0, 32767) -> (0, 999) after DC removal
        ctx.set(dut.dc_i, 500)
        ctx.set(dut.dc_q, -250)
        ctx.set(dut.cal_i, 0)
        ctx.set(dut.cal_q, 32767)
        ctx.set(dut.in_i, 1500)
        ctx.set(dut.in_q, -250)
        ctx.set(dut.in_valid, 1)
        await ctx.tick()
        ctx.set(dut.in_valid, 0)
        for _ in range(4):
            await ctx.tick()
            if ctx.get(dut.out_valid) == 1:
                got.append((ctx.get(dut.out_i), ctx.get(dut.out_q)))

    sim = Simulator(dut)
    sim.add_clock(1 / 16.384e6)
    sim.add_testbench(bench)
    sim.run()

    assert got == [(0, 999)]


def test_matched_filter_fir_matches_cpp_golden_bit_for_bit():
    golden = _load_cpp_golden(32)
    taps = golden["fir_taps"]
    fir_in = golden["fir_in"]
    fir_exp = golden["fir_out"]
    dut = MatchedFilterFir(taps=len(taps))
    got: list[list[int]] = []

    async def bench(ctx):
        for k, (hi, hq) in enumerate(taps):
            ctx.set(dut.tap_wr_en, 1)
            ctx.set(dut.tap_wr_addr, k)
            ctx.set(dut.tap_wr_i, hi)
            ctx.set(dut.tap_wr_q, hq)
            await ctx.tick()
        ctx.set(dut.tap_wr_en, 0)
        await ctx.tick()

        for xi, xq in fir_in:
            while ctx.get(dut.in_ready) == 0:
                await ctx.tick()
            ctx.set(dut.in_i, xi)
            ctx.set(dut.in_q, xq)
            ctx.set(dut.in_valid, 1)
            await ctx.tick()
            ctx.set(dut.in_valid, 0)
            for _ in range(len(taps) + 4):
                await ctx.tick()
                if ctx.get(dut.out_valid) == 1:
                    got.append([ctx.get(dut.out_i), ctx.get(dut.out_q)])
                    break

    sim = Simulator(dut)
    sim.add_clock(1 / 16.384e6)
    sim.add_testbench(bench)
    sim.run()

    assert got == fir_exp


def test_bistatic_beamformer_32ch_and_128ch_match_cpp_golden_bit_for_bit():
    for channels in (32, 128):
        golden = _load_cpp_golden(channels)
        samples = golden["samples"]
        weights = golden["weights"]
        exp = golden["beam"]

        dut = BistaticDasBeamformerRtl()
        result: dict[str, int] = {}

        async def bench(ctx):
            for idx, ((si, sq), (wi, wq)) in enumerate(zip(samples, weights)):
                ctx.set(dut.start_pixel, 1 if idx == 0 else 0)
                ctx.set(dut.in_last, 1 if idx == channels - 1 else 0)
                ctx.set(dut.in_valid, 1)
                ctx.set(dut.in_i, si)
                ctx.set(dut.in_q, sq)
                ctx.set(dut.weight_i, wi)
                ctx.set(dut.weight_q, wq)
                await ctx.tick()
            ctx.set(dut.in_valid, 0)
            ctx.set(dut.start_pixel, 0)
            ctx.set(dut.in_last, 0)
            for _ in range(6):
                await ctx.tick()
                if ctx.get(dut.out_valid) == 1:
                    result["sum_i"] = ctx.get(dut.out_sum_i)
                    result["sum_q"] = ctx.get(dut.out_sum_q)
                    result["incoh_pwr"] = ctx.get(dut.out_incoh_pwr)
                    break

        sim = Simulator(dut)
        sim.add_clock(1 / 16.384e6)
        sim.add_testbench(bench)
        sim.run()

        assert result["sum_i"] == exp["sum_i"]
        assert result["sum_q"] == exp["sum_q"]
        coh_pwr = result["sum_i"] ** 2 + result["sum_q"] ** 2
        cf_q15 = min((coh_pwr * 32767) // (result["incoh_pwr"] * channels), 32767)
        assert cf_q15 == exp["coherence_q15"]


def test_raw_iq_passthrough_strategy_liskov_contract():
    dut = RawIqPassthroughStrategy()
    got: list[tuple[int, int]] = []

    async def bench(ctx):
        for sample in ((1234, -5678), (-321, 654)):
            ctx.set(dut.in_valid, 1)
            ctx.set(dut.in_i, sample[0])
            ctx.set(dut.in_q, sample[1])
            await ctx.tick()
            assert ctx.get(dut.out_valid) == 1
            got.append((ctx.get(dut.out_sum_i), ctx.get(dut.out_sum_q)))
            ctx.set(dut.in_valid, 0)
            await ctx.tick()

    sim = Simulator(dut)
    sim.add_clock(1 / 16.384e6)
    sim.add_testbench(bench)
    sim.run()

    assert got == [(1234, -5678), (-321, 654)]
