"""End-to-end Verilator + cocotb tests on exported Verilog for 32ch, 128ch, and DSP golden vectors."""

from __future__ import annotations

import sys
from pathlib import Path

from cocotb.runner import get_runner

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "fpga"))

from fls_fpga.build import convert_to_verilog, export_rtl
from fls_fpga.dsp.beamformer import BistaticDasBeamformerRtl

TB_DIR = Path(__file__).resolve().parent / "cocotb_tb"
SIM_BUILD_ROOT = ROOT / "build" / "fpga" / "verilator_sim"


def test_verilator_cocotb_colorlight_32ch_and_128ch():
    for channels in (32, 128):
        out_dir = ROOT / "build" / "fpga" / f"{channels}ch"
        _, v_path, _ = export_rtl(channels, out_dir)
        runner = get_runner("verilator")
        build_dir = SIM_BUILD_ROOT / f"top_{channels}ch"
        runner.build(
            verilog_sources=[v_path],
            hdl_toplevel=f"fls_colorlight_{channels}ch",
            build_dir=build_dir,
            always=True,
            build_args=["-Wno-WIDTHEXPAND", "-Wno-WIDTHTRUNC", "-Wno-UNUSED", "-Wno-UNOPTFLAT", "-Wno-CASEOVERLAP"],
        )
        runner.test(
            hdl_toplevel=f"fls_colorlight_{channels}ch",
            test_module="tb_sonar_core",
            test_dir=TB_DIR,
            testcase="test_colorlight_top_clocks_and_safety_verilator",
            build_dir=build_dir,
        )


def test_verilator_cocotb_beamformer_matches_cpp_golden_32ch_and_128ch():
    bf = BistaticDasBeamformerRtl()
    ports = [
        bf.start_pixel, bf.in_valid, bf.in_last, bf.in_i, bf.in_q,
        bf.weight_i, bf.weight_q, bf.out_valid, bf.out_sum_i, bf.out_sum_q, bf.out_incoh_pwr,
    ]
    _, v_path = convert_to_verilog(bf, "fls_beamformer", ports, SIM_BUILD_ROOT / "beamformer_rtl")

    runner = get_runner("verilator")
    build_dir = SIM_BUILD_ROOT / "beamformer"
    runner.build(
        verilog_sources=[v_path],
        hdl_toplevel="fls_beamformer",
        build_dir=build_dir,
        always=True,
        build_args=["-Wno-WIDTHEXPAND", "-Wno-WIDTHTRUNC", "-Wno-UNUSED", "-Wno-UNOPTFLAT", "-Wno-CASEOVERLAP"],
    )
    for channels in (32, 128):
        runner.test(
            hdl_toplevel="fls_beamformer",
            test_module="tb_sonar_core",
            test_dir=TB_DIR,
            testcase="test_beamformer_verilog_matches_cpp_golden_verilator",
            build_dir=build_dir,
            extra_env={"FLS_CHANNELS": str(channels)},
        )
