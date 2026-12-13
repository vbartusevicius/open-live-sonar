"""Automated PCB gate tests for clean-sheet 4x64 FDM-MIMO 4-layer zero-BGA boards (ADR-0039)."""

from __future__ import annotations

import csv
import json
import re
import sys
import zipfile
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "hardware" / "pipeline"))

from bench_score import score  # noqa: E402
from fls_pcb.footprints import PARTS  # noqa: E402
from fls_pcb.mimo_4x64 import (  # noqa: E402
    MIMO_LIB,
    mimo_carrier_circuit,
    mimo_rx_32_circuit,
    mimo_tx_4ch_circuit,
)
from fls_pcb.part_catalog import LIB, resolve_part  # noqa: E402

# Live-caught bad/wrong/overpriced LCSC SKUs that must NEVER reappear in LIB or MIMO_LIB
BANNED_LCSC_SKUS = {
    "C2654806",   # NXP NFC RFID IC (was mis-assigned to OPA2810IDR)
    "C111604",    # Missing/invalid (was mis-assigned to TS5A23159DGSR)
    "C434394",    # Missing/invalid (was mis-assigned to TC6320TG-G)
    "C1518229",   # Panasonic 680uF cap (was mis-assigned to 48 MHz TCXO)
    "C55471573",  # 60P plug (was mis-assigned to 50P receptacle B0510FAA40-50P)
    "C168107",    # 6.8 mH inductor (was mis-assigned to 820 uH SDR0805-821KL)
    "C1850418",   # $24.73 overpriced JLC ICM-42688-P auto-match
}


def test_mimo_4x64_circuits_zero_bga_and_expected_channel_counts():
    rx = mimo_rx_32_circuit()
    tx = mimo_tx_4ch_circuit()
    car = mimo_carrier_circuit()

    for c in (rx, tx, car):
        for ref, pt in c.parts.items():
            assert "bga" not in pt.kind.lower(), f"{c.name} contains BGA part {ref} ({pt.kind})"

    # 32x ADS7046 + 16x OPA2810 + 16x TS5A23159 on mimo-rx-32
    assert sum(1 for pt in rx.parts.values() if pt.kind == "x2qfn8_15x15") == 32
    assert sum(1 for pt in rx.parts.values() if pt.kind == "soic8") == 16
    assert sum(1 for pt in rx.parts.values() if pt.kind == "vssop10") == 16
    # 5x MD1213 + 5x TC6320 (4 active corner + 1 reserved y=0 Vernier) on mimo-tx-4ch
    assert sum(1 for r in tx.parts if r.startswith("U_MD")) == 5
    assert sum(1 for r in tx.parts if r.startswith("Q_TC")) == 5
    # 64 plain CMOS SDO lines (32 left + 32 right) routed into ECP5 SODIMM on mimo-carrier
    sdo_nets = [n for n in car.nets if n.startswith("SDO_L") or n.startswith("SDO_R")]
    assert len(sdo_nets) == 64
    # All new MIMO silicon parts carry LCSC + >= 2 distributor SKUs
    for key, spec in MIMO_LIB.items():
        assert spec.lcsc.startswith("C") and spec.mouser and spec.digikey, f"Incomplete SKU for {key}"


def test_mimo_4x64_routed_boards_zero_unrouted_zero_drc_violations():
    base = ROOT / "build" / "pcb" / "mimo-4x64"
    for board in ("mimo-rx-32", "mimo-tx-4ch", "mimo-carrier"):
        routed = base / board / f"{board}-routed.kicad_pcb"
        assert routed.exists(), f"Missing routed board: {routed}"
        res = score(routed)
        assert res["unrouted"] == 0, f"{board} has {res['unrouted']} unrouted airwires"
        assert res["violations"] == 0, f"{board} has {res['violations']} DRC violations: {res['kinds']}"
        sc_file = routed.with_suffix(".score.json")
        if sc_file.exists():
            saved = json.loads(sc_file.read_text(encoding="utf-8"))
            assert saved["unrouted"] == 0 and saved["violations"] == 0


def test_mimo_4x64_skus_clean_and_complete_part_resolution():
    # 1. Zero banned/wrong LCSC SKUs across LIB and MIMO_LIB
    for table_name, table in (("LIB", LIB), ("MIMO_LIB", MIMO_LIB)):
        for key, spec in table.items():
            assert spec.lcsc not in BANNED_LCSC_SKUS, f"{table_name}[{key}] uses banned LCSC {spec.lcsc}"
            assert spec.lcsc == "" or re.match(r"^C\d+$", spec.lcsc), f"{table_name}[{key}] invalid LCSC {spec.lcsc}"
            assert spec.mpn and spec.mfr and spec.mouser and spec.digikey and spec.tme, f"{table_name}[{key}] incomplete"

    # 2. Exact live-verified LCSC SKUs on all fixed/added parts
    assert MIMO_LIB["OPA2810"].lcsc == "C1849413"
    assert MIMO_LIB["TS5A23159"].lcsc == "C42751"
    assert MIMO_LIB["TC6320"].lcsc == "C624992"
    assert MIMO_LIB["TCXO_48M"].lcsc == "C55862917"
    assert LIB["B2B_50_REC"].lcsc == "C55471647"
    assert LIB["MD1213"].lcsc == "C621434"
    assert LIB["LMR14030"].lcsc == "C182078"
    assert LIB["IND_820U_HV"].lcsc == ""
    assert LIB["ICM42688"].lcsc == ""

    # 3. Every designator on all 3 MIMO boards resolves cleanly with zero fallback
    for circ in (mimo_rx_32_circuit(), mimo_tx_4ch_circuit(), mimo_carrier_circuit()):
        for ref, pt in circ.parts.items():
            ps = resolve_part(circ.name, ref, pt.kind)
            assert ps.mpn and ps.mouser and ps.digikey and ps.tme, (circ.name, ref, ps)
            assert ps.lcsc not in BANNED_LCSC_SKUS, (circ.name, ref, ps)


def test_mimo_tx_4ch_single_sided_top_smt_only():
    tx = mimo_tx_4ch_circuit()
    b_parts = [r for r, pt in tx.parts.items() if pt.side != "F"]
    assert not b_parts, f"mimo-tx-4ch must be 100% F.Cu; found B.Cu parts: {b_parts}"

    routed = ROOT / "build" / "pcb" / "mimo-4x64" / "mimo-tx-4ch" / "mimo-tx-4ch-routed.kicad_pcb"
    board = pcbnew.LoadBoard(str(routed))
    flipped = [fp.GetReference() for fp in board.GetFootprints() if fp.IsFlipped()]
    assert not flipped, f"mimo-tx-4ch-routed has B.Cu footprints: {flipped}"


def test_mimo_4x64_fab_export_parity_and_combined_orders():
    base = ROOT / "build" / "pcb" / "mimo-4x64"
    circuits = {
        "mimo-rx-32": mimo_rx_32_circuit(),
        "mimo-tx-4ch": mimo_tx_4ch_circuit(),
        "mimo-carrier": mimo_carrier_circuit(),
    }
    for bname, circ in circuits.items():
        fdir = base / bname / "fab"
        zpath = fdir / f"{bname}_gerbers.zip"
        bom_path = fdir / f"{bname}_bom_jlc.csv"
        cpl_path = fdir / f"{bname}_cpl_jlc.csv"
        lcsc_path = fdir / "order_lcsc.csv"
        for p in (zpath, bom_path, cpl_path, lcsc_path):
            assert p.exists() and p.stat().st_size > 0, f"Missing MIMO fab artifact: {p}"
        with zipfile.ZipFile(zpath) as zf:
            names = set(zf.namelist())
            assert any(n.endswith("F_Cu.gbr") for n in names) and any(n.endswith(".drl") for n in names)

        # BOM grouped strictly by LCSC Part # (zero duplicates, zero empty LCSC, zero banned SKUs)
        bom_rows = list(csv.DictReader(bom_path.open(encoding="utf-8")))
        bom_lcscs = [r["LCSC Part #"].strip() for r in bom_rows]
        assert len(bom_lcscs) == len(set(bom_lcscs)), f"{bname} duplicate LCSC rows in BOM"
        assert all(re.match(r"^C\d+$", c) and c not in BANNED_LCSC_SKUS for c in bom_lcscs)
        bom_refs = {ref.strip() for r in bom_rows for ref in r["Designator"].split(",") if ref.strip()}

        cpl_rows = list(csv.DictReader(cpl_path.open(encoding="utf-8")))
        cpl_refs = {r["Designator"] for r in cpl_rows}
        expected_jlc_smd = {
            ref for ref, pt in circ.parts.items()
            if not PARTS[pt.kind].get("drill") and resolve_part(bname, ref, pt.kind).lcsc.startswith("C")
        }
        assert bom_refs == cpl_refs == expected_jlc_smd, f"{bname} JLC SMD parity mismatch"
        if bname in ("mimo-tx-4ch", "mimo-carrier"):
            assert all(r["Layer"] == "Top" for r in cpl_rows), f"{bname} CPL must be Top-only"

    # Combined 1x 64-ch unit order_lcsc.csv (2x mimo-rx-32 + 1x mimo-tx-4ch + 1x mimo-carrier)
    comb_lcsc = list(csv.DictReader((base / "order_lcsc.csv").open(encoding="utf-8")))
    qty_by_lcsc = {}
    for row in comb_lcsc:
        refs = [r for r in row["Designators"].split() if r.strip()]
        assert int(row["Quantity"]) == len(refs), row
        assert row["LCSC Part Number"] not in BANNED_LCSC_SKUS, row
        qty_by_lcsc[row["LCSC Part Number"]] = int(row["Quantity"])
    assert qty_by_lcsc["C543003"] == 64     # 64x ADS7046IRUGR
    assert qty_by_lcsc["C1849413"] == 32    # 32x OPA2810IDR
    assert qty_by_lcsc["C42751"] == 32      # 32x TS5A23159DGSR
    assert qty_by_lcsc["C621434"] == 5      # 5x MD1213K6-G
    assert qty_by_lcsc["C624992"] == 5      # 5x TC6320TG-G
    assert qty_by_lcsc["C55471647"] == 4    # 4x B0510FAA40-50P
    assert qty_by_lcsc["C182078"] == 2      # 2x LMR14030SDDAR
    assert qty_by_lcsc["C55862917"] == 1    # 1x 48 MHz TCXO

    # Combined order_elsewhere.csv includes all 6 non-LCSC SMDs + mechanical BOM
    else_txt = (base / "order_elsewhere.csv").read_text(encoding="utf-8")
    for req in (
        "1827341-4", "ICM-42688-P", "LM5001MAX/NOPB",
        "C4532X7T2E106M250KA", "SDR0805-821KL", "NR4018T2R2M", "mech-mimo-4x64:",
    ):
        assert req in else_txt, f"Missing {req} in mimo-4x64/order_elsewhere.csv"
