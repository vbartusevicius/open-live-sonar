#!/usr/bin/env python3
"""Emit RTLIL/Verilog + Lattice .lpf and run Yosys + nextpnr-ecp5 + ecppack/ecpmulti (32ch & 128ch)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

# Prevent fpga/fls_fpga/platform/ from shadowing stdlib `platform` when invoked as a script
_THIS_DIR = str(Path(__file__).resolve().parent)
sys.path = [p for p in sys.path if p != _THIS_DIR]

from amaranth.back import rtlil

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT / "fpga") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "fpga"))

from fls_fpga.core.builder import SonarGatewareBuilder  # noqa: E402
from fls_fpga.peripherals.spi_flash_ctrl import GOLDEN_PROTECT_END  # noqa: E402
from fls_fpga.platform.lpf_generator import LpfGenerator  # noqa: E402


def convert_to_verilog(elaboratable, name: str, ports: list, out_dir: Path) -> tuple[Path, Path]:
    """Convert any Amaranth Elaboratable to RTLIL and Verilator-clean Verilog via system Yosys."""
    out_dir.mkdir(parents=True, exist_ok=True)
    il_path = out_dir / f"{name}.il"
    v_path = out_dir / f"{name}.v"
    il_path.write_text(rtlil.convert(elaboratable, name=name, ports=ports), encoding="utf-8")
    subprocess.run(
        ["yosys", "-q", "-p", f"read_rtlil {il_path}; proc; opt; write_verilog -noattr {v_path}"],
        check=True,
    )
    return il_path, v_path


def export_rtl(channels: int, out_dir: Path, for_synth: bool = False) -> tuple[Path, Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    top = SonarGatewareBuilder(channels=channels).with_usrmclk(for_synth).build_ecp5_top()
    top_name = f"fls_colorlight_{channels}ch"
    il_path, v_path = convert_to_verilog(top, top_name, top.ports(), out_dir)
    lpf_path = out_dir / f"{top_name}.lpf"
    lpf_path.write_text(LpfGenerator(top.profile).render(active_ports=top.port_names()), encoding="utf-8")
    return il_path, v_path, lpf_path


def run_ecp5_synth(channels: int, out_dir: Path, multiboot: bool = False) -> dict:
    il_path, _, lpf_path = export_rtl(channels, out_dir, for_synth=True)
    top_name = f"fls_colorlight_{channels}ch"
    json_path = out_dir / f"{top_name}.json"
    cfg_path = out_dir / f"{top_name}.config"
    bit_path = out_dir / f"{top_name}.bit"
    report_path = out_dir / f"{top_name}_report.json"

    subprocess.run(
        ["yosys", "-q", "-p", f"read_rtlil {il_path}; synth_ecp5 -top {top_name} -json {json_path}"],
        check=True,
    )
    subprocess.run(
        [
            "nextpnr-ecp5",
            "--45k",
            "--package",
            "CABGA381",
            "--speed",
            "6",
            "--json",
            str(json_path),
            "--lpf",
            str(lpf_path),
            "--textcfg",
            str(cfg_path),
            "--report",
            str(report_path),
            "--quiet",
        ],
        check=True,
    )
    subprocess.run(["ecppack", "--compress", str(cfg_path), str(bit_path)], check=True)

    summary = _parse_report(channels, bit_path, report_path)
    if multiboot:
        # Assemble factory W25Q64 (64 Mbit) multiboot image: Golden @ 0x000000 + Primary @ 0x200000
        mb_path = out_dir / f"{top_name}_multiboot.bit"
        subprocess.run(
            [
                "ecpmulti",
                "--flashsize",
                "64",
                "--input",
                str(bit_path),
                "--address",
                f"0x{GOLDEN_PROTECT_END:06x}",
                "--input",
                str(bit_path),
                "--output",
                str(mb_path),
            ],
            check=True,
        )
        summary["multiboot_bitstream"] = str(mb_path)
        summary["multiboot_bytes"] = mb_path.stat().st_size
    return summary


def _parse_report(channels: int, bit_path: Path, report_path: Path) -> dict:
    report = json.loads(report_path.read_text(encoding="utf-8"))
    util = report.get("utilization", {})
    fmax = report.get("fmax", {})
    return {
        "channels": channels,
        "bitstream": str(bit_path),
        "bitstream_bytes": bit_path.stat().st_size,
        "lut4_used": util.get("TRELLIS_COMB", {}).get("used", 0),
        "lut4_avail": util.get("TRELLIS_COMB", {}).get("available", 0),
        "ff_used": util.get("TRELLIS_FF", {}).get("used", 0),
        "dsp_used": util.get("MULT18X18D", {}).get("used", 0),
        "dsp_avail": util.get("MULT18X18D", {}).get("available", 0),
        "bram_used": util.get("DP16KD", {}).get("used", 0),
        "fmax_mhz": {k: round(v.get("achieved", 0.0), 2) for k, v in fmax.items()},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Build Colorlight i9 v7.2 ECP5 gateware (32ch / 128ch)")
    ap.add_argument("--channels", type=int, choices=(32, 128), required=True)
    ap.add_argument("--synth", action="store_true", help="Run Yosys + nextpnr-ecp5 + ecppack")
    ap.add_argument("--multiboot", action="store_true", help="Also assemble 64 Mbit Golden+Primary image via ecpmulti")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()

    out_dir = args.out or (REPO_ROOT / "build" / "fpga" / f"{args.channels}ch")
    if args.synth or args.multiboot:
        summary = run_ecp5_synth(args.channels, out_dir, multiboot=args.multiboot)
        print(json.dumps(summary, indent=2))
    else:
        _, v_path, lpf_path = export_rtl(args.channels, out_dir)
        print(f"Exported {v_path} and {lpf_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
