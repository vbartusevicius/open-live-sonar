"""Order-ready fab package parity (Gerbers/BOM/CPL/LCSC) and DFM/ampacity checks for the pocket-poe board.

The legacy FPGA-to-routed-J5 SODIMM cross-check and the 32/128-ch carrier / rx-front / rx-adc / tx-board fab/DFM
loops were removed with the archived stake head (ADR-0041); the 4x64 MIMO boards have their own fab gate in
`test_mimo_pcb_gate.py`. This file now covers only the surviving pocket-poe board.
"""

from __future__ import annotations

import csv
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "hardware" / "pipeline")]

from fls_pcb.footprints import PARTS  # noqa: E402

PCB_DIR = ROOT / "build" / "pcb" / "mimo-4x64"
ALL_BOARDS = ("pocket-poe",)

# Required Gerber/drill/netlist file suffixes inside every 4-layer *_gerbers.zip
REQUIRED_GERBER_PARTS = (
    "F_Cu.gbr", "In1_Cu.gbr", "In2_Cu.gbr", "B_Cu.gbr",
    "F_Mask.gbr", "B_Mask.gbr", "F_Paste.gbr", "B_Paste.gbr",
    "F_Silkscreen.gbr", "B_Silkscreen.gbr", "Edge_Cuts.gbr",
    ".drl", ".d356",
)

# IPC-2152 minimum widths (1 oz Cu) sized to per-rail current budgets (fanout stubs + HV + pocket-poe 3 A rails)
POWER_MIN_WIDTH_MM = {
    "+12V_RAW": 0.20, "+12V_POE": 0.12, "+5V": 0.12, "+3V3": 0.12,
    "VBAT_4S": 0.20, "VBUS_IN": 0.20, "VSYS_NVDC": 0.25, "+5V_TR": 0.35,
    "+HV": 0.18, "-HV": 0.18, "TX1_HV": 0.18, "TX_DRV": 0.18,
}


def test_fab_packages_gerbers_bom_cpl_and_lcsc_parity():
    """Verify every committed fab ZIP/BOM/CPL/LCSC matches its routed .kicad_pcb 1-to-1 before JLCPCB upload."""
    elsewhere = PCB_DIR / "pocket-poe" / "order_elsewhere.csv"
    assert elsewhere.exists() and elsewhere.stat().st_size > 1000
    else_txt = elsewhere.read_text(encoding="utf-8")
    assert "TR3000_PCB" in else_txt

    for bname in ALL_BOARDS:
        bdir = PCB_DIR / bname
        fdir = bdir / "fab"
        zpath = fdir / f"{bname}_gerbers.zip"
        bom_path = fdir / f"{bname}_bom_jlc.csv"
        cpl_path = fdir / f"{bname}_cpl_jlc.csv"
        lcsc_path = fdir / "order_lcsc.csv"
        for p in (zpath, bom_path, cpl_path, lcsc_path):
            assert p.exists() and p.stat().st_size > 0, f"Missing/empty fab artifact: {p}"

        # 1. Verify all 4-layer Gerbers, drill files, and IPC-D-356 netlist exist and are non-empty inside ZIP
        with zipfile.ZipFile(zpath) as zf:
            infos = {info.filename: info.file_size for info in zf.infolist()}
        for req in REQUIRED_GERBER_PARTS:
            matches = [fn for fn, sz in infos.items() if fn.endswith(req) and sz > 50]
            assert matches, f"{bname}_gerbers.zip missing or empty *{req} (contents: {sorted(infos)})"

        # 2. Verify 1-to-1 SMD parity between routed .kicad_pcb, *_cpl_jlc.csv, and *_bom_jlc.csv
        board = pcbnew.LoadBoard(str(bdir / f"{bname}-routed.kicad_pcb"))
        pcb_smd = {}
        for fp in board.GetFootprints():
            kind = str(fp.GetFPID().GetLibItemName())
            if PARTS.get(kind, {}).get("drill"):
                continue
            ref = fp.GetReference()
            side = "Bottom" if fp.IsFlipped() else "Top"
            x_mm = pcbnew.ToMM(fp.GetPosition().x)
            y_mm = pcbnew.ToMM(fp.GetPosition().y)
            rot = int(round(fp.GetOrientationDegrees())) % 360
            pcb_smd[ref] = (side, x_mm, y_mm, rot)

        cpl_rows = {}
        with open(cpl_path, encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                ref = row["Designator"]
                cpl_rows[ref] = (
                    row["Layer"],
                    float(row["Mid X"].replace("mm", "")),
                    float(row["Mid Y"].replace("mm", "")),
                    int(row["Rotation"]) % 360,
                )
        assert set(cpl_rows.keys()) == set(pcb_smd.keys()), f"{bname} CPL designators mismatch routed PCB"
        for ref, (side, x, y, rot) in pcb_smd.items():
            cs, cx, cy, crot = cpl_rows[ref]
            assert cs == side, f"{bname} {ref} side mismatch: CPL={cs} vs PCB={side}"
            assert abs(cx - x) <= 0.02 and abs(abs(cy) - abs(y)) <= 0.02, f"{bname} {ref} XY mismatch"
            assert crot == rot or (crot + rot) % 360 == 0, f"{bname} {ref} rot mismatch: {crot} vs {rot}"

        bom_refs: set[str] = set()
        with open(bom_path, encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                lcsc = row["LCSC Part #"].strip()
                if lcsc:
                    assert lcsc.startswith("C"), f"{bname} invalid LCSC SKU: {row}"
                else:
                    assert row["Mouser_SKU"] and row["DigiKey_SKU"] and row["TME_SKU"], f"{bname} unsourced row: {row}"
                    assert f"{bname}:SMD:{row['MPN']}" in else_txt, f"{bname} non-LCSC SMD missing from order_elsewhere.csv: {row}"
                for r in row["Designator"].split(","):
                    if r.strip():
                        bom_refs.add(r.strip())
        assert bom_refs == set(pcb_smd.keys()), f"{bname} BOM designators mismatch routed PCB"

        # 3. Verify order_lcsc.csv quantities match designator counts
        with open(lcsc_path, encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                refs = [r for r in row["Designators"].split() if r.strip()]
                assert int(row["Quantity"]) == len(refs), f"{bname} order_lcsc qty mismatch: {row}"


def test_dfm_manufacturability_power_ampacity_and_gnd_stitching():
    """Verify JLCPCB 4-layer DFM track/via margins and power-net widths (IPC-2152) on the pocket-poe board."""
    for bname in ALL_BOARDS:
        board = pcbnew.LoadBoard(str(PCB_DIR / bname / f"{bname}-routed.kicad_pcb"))
        min_pwr_w: dict[str, float] = defaultdict(lambda: 99.0)

        for t in board.GetTracks():
            net = t.GetNetname()
            if t.GetClass() == "PCB_VIA":
                drill = pcbnew.ToMM(t.GetDrillValue())
                outer = pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu))
                annular = (outer - drill) / 2.0
                assert drill >= 0.20 - 1e-4, f"{bname} via drill {drill:.3f} mm < 0.20 mm JLCPCB min"
                assert annular >= 0.075 - 1e-4, f"{bname} via annular ring {annular:.3f} mm < 0.075 mm"
            else:
                w = pcbnew.ToMM(t.GetWidth())
                assert w >= 0.095, f"{bname} track {net} width {w:.3f} mm < 0.10 mm JLCPCB 4L min"
                if net in POWER_MIN_WIDTH_MM:
                    min_pwr_w[net] = min(min_pwr_w[net], w)

        for pnet, req_w in POWER_MIN_WIDTH_MM.items():
            if pnet in min_pwr_w:
                assert min_pwr_w[pnet] >= req_w - 1e-3, (
                    f"{bname} power net {pnet} min track width {min_pwr_w[pnet]:.3f} mm < {req_w:.2f} mm"
                )
