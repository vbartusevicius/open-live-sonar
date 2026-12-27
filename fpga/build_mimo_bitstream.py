#!/usr/bin/env python3
"""CLI: export/synthesize the 4x64 MIMO raw-capture gateware (Colorlight i9).

Usage (inside the fpga Docker service):
  python3 fpga/build_mimo_bitstream.py            # Verilog + LPF (both tops)
  python3 fpga/build_mimo_bitstream.py --synth    # yosys+nextpnr+ecppack
Outputs land in build/fpga/mimo-4x64/<top>/ (git-ignored).
"""

import json
import subprocess
import sys
from pathlib import Path

_THIS_DIR = str(Path(__file__).resolve().parent)
sys.path = [p for p in sys.path if p != _THIS_DIR]

from amaranth.back import rtlil  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "fpga"))

from fls_fpga.mimo.mimo_pins import render_contract_lpf  # noqa: E402
from fls_fpga.mimo.mimo_smoke import Ecp5SmokeTop  # noqa: E402
from fls_fpga.mimo.mimo_top import Ecp5MimoTop  # noqa: E402

TOPS = {
    "fls_mimo_capture_4x64": lambda: Ecp5MimoTop(use_pll=True),
    "fls_mimo_smoke": lambda: Ecp5SmokeTop(use_pll=True),
}


def export(top_name: str, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    top = TOPS[top_name]()
    il = out_dir / f"{top_name}.il"
    lpf = out_dir / f"{top_name}.lpf"
    # non-None platform marker: gateware selects primitive/DP16KD paths that
    # Amaranth simulations (platform=None) replace with behavioural Memory
    il.write_text(rtlil.convert(top, name=top_name, ports=top.ports(),
                                platform=object()),
                  encoding="utf-8")
    lpf.write_text(render_contract_lpf(top.port_names()), encoding="utf-8")
    return il, lpf


# nextpnr must close every constrained clock with >= MARGIN over its
# required frequency on every seed in SEEDS; any failure exits non-zero.
SEEDS = (0, 1, 2)
MARGIN = 1.10
# match order matters: keys are substring-matched against nextpnr clock
# names, so longer names come first
REQ_MHZ = {"clk125": 125.0, "clk90": 125.0, "clk80": 80.0,
           "ETH_RX_CLK": 125.0, "CLK_48M": 48.0}


def _check_margins(rep: dict, seed: int) -> list[str]:
    fails = []
    for clk, info in rep.get("fmax", {}).items():
        achieved = info.get("achieved", 0.0)
        req = next((v for k, v in REQ_MHZ.items() if k in clk), None)
        if req is None:
            req = info.get("requested", info.get("constraint", 0.0)) or 0.0
        if not req:
            fails.append(f"{clk}: unconstrained clock (seed {seed})")
        elif achieved < req * MARGIN:
            fails.append(f"{clk}: {achieved:.2f} < {req * MARGIN:.0f} "
                         f"(seed {seed})")
    return fails


def synth(top_name: str, out_dir: Path) -> dict:
    il, lpf = export(top_name, out_dir)
    json_p = out_dir / f"{top_name}.json"
    cfg = out_dir / f"{top_name}.config"
    bit = out_dir / f"{top_name}.bit"
    subprocess.run(
        ["yosys", "-p",
         f"read_rtlil {il}; synth_ecp5 -top {top_name} -json {json_p}"],
        check=True,
    )
    reports, fails = {}, []
    for seed in SEEDS:
        rep = out_dir / f"{top_name}_seed{seed}_report.json"
        cfg_s = out_dir / f"{top_name}_seed{seed}.config"
        # nextpnr exits 1 when constraints fail but still writes the report —
        # collect every seed's report instead of aborting on the first fail
        p = subprocess.run(
            ["nextpnr-ecp5", "--45k", "--package", "CABGA381", "--speed", "6",
             "--seed", str(seed),
             "--json", str(json_p), "--lpf", str(lpf), "--textcfg", str(cfg_s),
             "--report", str(rep)],
        )
        if not rep.exists():
            raise SystemExit(f"nextpnr seed {seed} produced no report "
                             f"(exit {p.returncode})")
        reports[seed] = json.loads(rep.read_text())
        fails += _check_margins(reports[seed], seed)
        if seed == SEEDS[0]:
            cfg.write_text(cfg_s.read_text())
    if fails:
        raise SystemExit("timing margin failures:\n  " + "\n  ".join(fails))
    # .bit = SRAM (JTAG) + SPI-flash image (i9 boots W25Q64 in SPI mode)
    subprocess.run(["ecppack", "--compress", str(cfg), str(bit)], check=True)
    r = reports[SEEDS[0]]
    return {
        "bitstream": str(bit),
        "lut4": r["utilization"].get("TRELLIS_COMB"),
        "ff": r["utilization"].get("TRELLIS_FF"),
        "bram": r["utilization"].get("DP16KD"),
        "fmax_mhz": {k: round(v.get("achieved", 0.0), 2)
                     for k, v in r.get("fmax", {}).items()},
        "seeds": list(SEEDS),
        "margin": MARGIN,
    }


def main() -> int:
    do_synth = "--synth" in sys.argv
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not names:
        names = list(TOPS)
    results = {}
    for name in names:
        out = REPO_ROOT / "build" / "fpga" / "mimo-4x64" / name
        if do_synth:
            results[name] = synth(name, out)
        else:
            il, lpf = export(name, out)
            print(f"Exported {il} and {lpf}")
    if results:
        print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
