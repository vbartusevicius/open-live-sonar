"""End-to-end Verilator + cocotb tests on exported Verilog for 32ch, 128ch, and DSP golden vectors."""

from __future__ import annotations

import sys
from pathlib import Path

import subprocess

from cocotb.runner import get_runner

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "fpga"))

from amaranth.back import rtlil
from fls_fpga.build import convert_to_verilog, export_rtl
from fls_fpga.comms.eth_mac import RgmiiPacketMac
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
            results_xml=str(build_dir / "results.xml"),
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
            results_xml=str(build_dir / f"results_{channels}ch.xml"),
        )


def test_verilator_cocotb_eth_mac_dp16kd_primitive():
    """eth_mac packet buffer against a real DP16KD instance + vendor
    behavioural model (Amaranth sims only use the Memory fallback)."""
    mac = RgmiiPacketMac()
    ports = [
        mac.tx_w_data, mac.tx_w_en, mac.tx_w_last, mac.tx_w_ready,
        mac.tx_w_overflow, mac.tx_en, mac.tx_err, mac.tx_byte,
        mac.rx_dv_i, mac.rx_err_i, mac.rx_byte_i,
        mac.rx_valid, mac.rx_byte, mac.rx_last, mac.rx_err,
    ]
    out_dir = SIM_BUILD_ROOT / "eth_mac_prim_rtl"
    out_dir.mkdir(parents=True, exist_ok=True)
    il_path = out_dir / "fls_eth_mac_prim.il"
    v_path = out_dir / "fls_eth_mac_prim.v"
    # platform=object() selects the synthesis DP16KD path
    import os
    use_prim = os.environ.get("MAC_PRIM", "1") == "1"
    il_path.write_text(
        rtlil.convert(mac, name="fls_eth_mac_prim", ports=ports,
                      platform=object() if use_prim else None),
        encoding="utf-8",
    )
    subprocess.run(
        ["yosys", "-q", "-p",
         f"read_rtlil {il_path}; proc; opt; write_verilog -noattr {v_path}"],
        check=True,
    )
    model = TB_DIR / "dp16kd_model.v"
    runner = get_runner("verilator")
    build_dir = SIM_BUILD_ROOT / ("eth_mac_prim" if use_prim else "eth_mac_mem")
    runner.build(
        verilog_sources=[v_path, model],
        hdl_toplevel="fls_eth_mac_prim",
        build_dir=build_dir,
        always=True,
        build_args=["-Wno-WIDTHEXPAND", "-Wno-WIDTHTRUNC", "-Wno-UNUSED",
                    "-Wno-UNOPTFLAT", "-Wno-CASEOVERLAP", "-Wno-DECLFILENAME",
                    "-Wno-PINMISSING", "--public-flat-rw"],
    )
    runner.test(
        hdl_toplevel="fls_eth_mac_prim",
        test_module="tb_eth_mac",
        test_dir=TB_DIR,
        testcase="test_eth_mac_dp16kd_frame_roundtrip",
        build_dir=build_dir,
        results_xml=str(build_dir / "results.xml"),
    )
