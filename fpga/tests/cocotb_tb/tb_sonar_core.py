"""cocotb Verilator testbenches for synthesized Colorlight i9 32ch/128ch RTL and DSP beamformer."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge

ROOT = Path(__file__).resolve().parents[3]


def _signed32(val: int) -> int:
    return val - (1 << 32) if val >= (1 << 31) else val


@cocotb.test()
async def test_colorlight_top_clocks_and_safety_verilator(dut):
    """Verify synthesized Colorlight i9 32ch/128ch Verilog clocks, Gray LO, and OVP inhibit in Verilator."""
    cocotb.start_soon(Clock(dut.FPGA_CLK16M, 61, units="ns").start())
    dut.HV_TRIP_N.value = 1
    dut.HUM_INT.value = 1
    dut.SUB_OSC.value = 0

    buck_edges = 0
    prev_buck = 0
    lo_seen: list[tuple[int, int]] = []
    prev_lo = None

    for _ in range(160):
        await RisingEdge(dut.FPGA_CLK16M)
        b = int(dut.BUCK_SYNC_2M.value)
        if b == 1 and prev_buck == 0:
            buck_edges += 1
        prev_buck = b
        lo = (int(dut.LO_S0_FPGA.value), int(dut.LO_S1_FPGA.value))
        if lo != prev_lo:
            if prev_lo is not None:
                assert (lo[0] ^ prev_lo[0]) + (lo[1] ^ prev_lo[1]) == 1
            lo_seen.append(lo)
            prev_lo = lo
        # Hardware fail-safe invariant: before wet submersion is measured, HV_BST_EN and TX must be 0
        assert int(dut.HV_BST_EN.value) == 0
        assert int(dut.TX_INA.value) == 0 and int(dut.TX_INB.value) == 0

    assert buck_edges == 20
    assert len(lo_seen) >= 5

    # On 128-ch carrier, S1..S4_CLK_EN_N reset high (Hi-Z empty-slot isolation) before EEPROM ACK
    if hasattr(dut, "S1_CLK_EN_N"):
        for s in range(1, 5):
            assert int(getattr(dut, f"S{s}_CLK_EN_N").value) == 1


@cocotb.test()
async def test_beamformer_verilog_matches_cpp_golden_verilator(dut):
    """Verify synthesized Verilog BistaticDasBeamformerRtl matches C++20 dsp/ bit-for-bit in Verilator."""
    channels = int(os.environ.get("FLS_CHANNELS", "32"))
    cli = ROOT / "build" / "dsp" / "fls_dsp_golden"
    golden = json.loads(
        subprocess.check_output(
            [str(cli), "--channels", str(channels), "--range", "15.0", "--angle-deg", "12.0", "--temp-c", "4.0"],
            text=True,
        )
    )
    cocotb.start_soon(Clock(dut.clk, 10, units="ns").start())
    dut.rst.value = 1
    dut.bf_in_valid.value = 0
    dut.bf_start_pixel.value = 0
    dut.bf_in_last.value = 0
    for _ in range(3):
        await RisingEdge(dut.clk)
    dut.rst.value = 0

    samples = golden["samples"]
    weights = golden["weights"]
    exp = golden["beam"]

    for idx, ((si, sq), (wi, wq)) in enumerate(zip(samples, weights)):
        dut.bf_start_pixel.value = 1 if idx == 0 else 0
        dut.bf_in_last.value = 1 if idx == channels - 1 else 0
        dut.bf_in_valid.value = 1
        dut.bf_in_i.value = si & 0xFFFF
        dut.bf_in_q.value = sq & 0xFFFF
        dut.bf_w_i.value = wi & 0xFFFF
        dut.bf_w_q.value = wq & 0xFFFF
        await RisingEdge(dut.clk)

    dut.bf_in_valid.value = 0
    dut.bf_start_pixel.value = 0
    dut.bf_in_last.value = 0

    got_valid = False
    for _ in range(8):
        await RisingEdge(dut.clk)
        if int(dut.bf_out_valid.value) == 1:
            got_valid = True
            sum_i = _signed32(int(dut.bf_sum_i.value))
            sum_q = _signed32(int(dut.bf_sum_q.value))
            incoh = int(dut.bf_incoh_pwr.value)
            assert sum_i == exp["sum_i"], f"{channels}ch sum_i {sum_i} != {exp['sum_i']}"
            assert sum_q == exp["sum_q"], f"{channels}ch sum_q {sum_q} != {exp['sum_q']}"
            cf = min(((sum_i * sum_i + sum_q * sum_q) * 32767) // (incoh * channels), 32767)
            assert cf == exp["coherence_q15"]
            break
    assert got_valid
