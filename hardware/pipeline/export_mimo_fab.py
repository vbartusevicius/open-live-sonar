#!/usr/bin/env python3
"""Export JLCPCB-ready Gerbers, deduplicated BOM, CPL (B.Cu flipped), and order CSVs for 4x64 FDM-MIMO (ADR-0039).

    docker compose run --rm -T eda "python3 hardware/pipeline/export_mimo_fab.py"
"""

from __future__ import annotations

import csv
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "hardware" / "pipeline")]

from fls_pcb.bom_notes import write_components_csv  # noqa: E402
from fls_pcb.circuit import Circuit  # noqa: E402
from fls_pcb.footprints import PARTS  # noqa: E402
from fls_pcb.mimo_4x64 import (  # noqa: E402
    mimo_carrier_circuit,
    mimo_pvdf_array_circuit,
    mimo_rx_32_circuit,
    mimo_tx_4ch_circuit,
)
from fls_pcb.mimo_catalog import resolve_mimo_part  # noqa: E402

FAB_LAYERS = ["F.Mask", "B.Mask", "F.Paste", "B.Paste", "F.SilkS", "B.SilkS", "Edge.Cuts"]

# 1x 64-ch MIMO unit = 2x mimo-rx-32 (L + R) + 1x mimo-tx-4ch + 1x mimo-carrier
MIMO_UNIT_MULTIPLIERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("mimo-rx-32", ("mimo-rx-32-L", "mimo-rx-32-R")),
    ("mimo-tx-4ch", ("mimo-tx-4ch",)),
    ("mimo-carrier", ("mimo-carrier",)),
    ("mimo-pvdf-array", ("mimo-pvdf-array",)),
)

# Off-board & acoustic items specific to 1x 4x64 FDM-MIMO head (Branch B, ADR-0039)
MIMO_OFFBOARD_ITEMS: tuple[tuple[str, str, str, str, str, str, str], ...] = (
    ("mimo-carrier:SOM1 (J_I9)", "1 (+1 spare)",
     "Colorlight / Muse Lab Colorlight i9 v7.2 (LFE5U-45F-6BG381C DDR2-200 ECP5 SOM)",
     "", "", "", "Muse Lab / AliExpress"),
    ("mimo-carrier:SOM1_PROG_DOCK (Bench JTAG)", "1",
     "Muse Lab Colorlight-i9-ExtBoard (zero-solder pogo JTAG + USB-C CMSIS-DAP bootstrap dock)",
     "", "", "", "Muse Lab / AliExpress"),
    ("mimo-rx-32:PVDF_FILM (64x1 RX)", "1",
     "TE Connectivity 11031469-00 (110 um Ag-ink metallized PVDF piezo film sheet for 64x1 RX-on-PCB)",
     "824-11031469-00", "223-11031469-00-ND", "11031469-00", "TE / Mouser / DigiKey"),
    ("mimo-tx-4ch:PZT4_TX_STRIP (J_TX0..3)", "4 (+1 Vernier opt)",
     "Stock narrowband PZT-4 400-800 kHz TX strips (2.6 x 20.0 mm, 4 corner-symmetric sub-bands)",
     "", "", "", "Steminc / Piezo Hannas / AliExpress"),
    ("mimo-carrier:NTC_BEZEL (J_NTC)", "1",
     "TDK / EPCOS B57861S0103F040 (10k +-1% B=3988K PTFE-insulated bead NTC) + SHR-02V-S-B",
     "871-B57861S0103F040", "495-2142-ND", "B57861S0103F040", "LCSC C209896"),
    ("mimo-carrier:PAD1_CU (J_FOIL)", "1",
     "3M 1181 0.066 mm solderable copper EMI foil tape (20x40 mm dry inside top ASA wall)",
     "517-1181-1.0", "3M1181C-ND", "3M-1181-25", "3M / Mouser / DigiKey"),
    ("mimo-tx-4ch:W_TX_HSG (J_TX0..4)", "5",
     "JST XHP-2 2P 2.50 mm 250 V receptacle housing + SXH-001T-P0.6 crimp contacts (HV TX leads)",
     "306-XHP-2", "455-2266-ND", "XHP-2", "LCSC C158014 / C158016"),
)

_NON_LCSC_WARNINGS = {
    "ICM-42688-P": "DO NOT auto-match JLCPCB C1850418 ($24.73); source from DigiKey/Mouser (~EUR 4.50)",
    "SDR0805-821KL": "DO NOT use LCSC C168107 (6.8 mH wrong inductance); source 820 uH from Mouser/DigiKey",
}


def _cli(*args: str) -> None:
    subprocess.run(["kicad-cli", *args], check=True, capture_output=True, text=True)


def export_mimo_board(name: str, pcb_path: Path, circ: Circuit, out_dir: Path) -> dict:
    """Export Gerbers, LCSC-deduplicated BOM, B.Cu-flipped CPL, and per-board order_lcsc.csv."""
    shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    board = pcbnew.LoadBoard(str(pcb_path))
    copper = [board.GetLayerName(layer) for layer in board.GetEnabledLayers().CuStack()]
    del board

    # Partition parts: JLCPCB SMT BOM/CPL gets ONLY LCSC-backed SMDs (prevents unwanted JLC auto-match)
    jlc_smd_refs: set[str] = set()
    non_lcsc_groups: dict[tuple, list[str]] = defaultdict(list)
    lcsc_bom_refs: dict[str, list[str]] = defaultdict(list)
    lcsc_bom_meta: dict[str, tuple[str, str, str, str, str, str, str]] = {}
    lcsc_order_refs: dict[str, list[str]] = defaultdict(list)
    lcsc_order_meta: dict[str, tuple[str, str, str]] = {}

    for ref, part in sorted(circ.parts.items()):
        ps = resolve_mimo_part(name, ref, part.kind)
        is_tht = bool(PARTS[part.kind].get("drill"))
        has_lcsc = bool(ps.lcsc and ps.lcsc.startswith("C"))
        if has_lcsc:
            lcsc_order_refs[ps.lcsc].append(ref)
            lcsc_order_meta.setdefault(ps.lcsc, (ps.mpn, ps.spec, part.kind))
        if is_tht:
            continue
        if has_lcsc:
            jlc_smd_refs.add(ref)
            lcsc_bom_refs[ps.lcsc].append(ref)
            lcsc_bom_meta.setdefault(
                ps.lcsc, (ps.spec, ps.mpn, ps.mfr, part.kind, ps.mouser, ps.digikey, ps.tme)
            )
        else:
            non_lcsc_groups[(ps.mpn, ps.mfr, ps.spec, part.kind, ps.mouser, ps.digikey, ps.tme)].append(ref)

    with tempfile.TemporaryDirectory() as td:
        gdir = Path(td) / "gerbers"
        gdir.mkdir()
        _cli("pcb", "export", "gerbers", "--output", f"{gdir}/",
             "--layers", ",".join(copper + FAB_LAYERS), "--no-protel-ext", str(pcb_path))
        _cli("pcb", "export", "drill", "--output", f"{gdir}/",
             "--format", "excellon", "--excellon-separate-th", str(pcb_path))
        _cli("pcb", "export", "ipcd356", "--output", str(gdir / f"{name}.d356"), str(pcb_path))
        zpath = out_dir / f"{name}_gerbers.zip"
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in sorted(gdir.iterdir()):
                zf.write(f, f.name)

        raw_pos = Path(td) / "pos.csv"
        _cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
             "--output", str(raw_pos), str(pcb_path))
        cpl_path = out_dir / f"{name}_cpl_jlc.csv"
        top_cnt, bot_cnt = 0, 0
        with open(raw_pos, encoding="utf-8") as fh, open(cpl_path, "w", newline="", encoding="utf-8") as out_fh:
            w = csv.writer(out_fh)
            w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
            for row in csv.DictReader(fh):
                if row["Ref"] not in jlc_smd_refs:
                    continue
                is_bot = row["Side"].lower().startswith("b")
                side = "Bottom" if is_bot else "Top"
                raw_rot = int(round(float(row["Rot"]))) % 360
                # KiCad 10 fp.Flip() stores (180 - user_rot) % 360 on B.Cu; undo flip for JLCPCB Bottom CPL
                rot = (180 - raw_rot) % 360 if is_bot else raw_rot
                if is_bot:
                    bot_cnt += 1
                else:
                    top_cnt += 1
                w.writerow([row["Ref"], f"{float(row['PosX']):.3f}mm", f"{float(row['PosY']):.3f}mm", side, rot])

    # Strictly deduplicated by LCSC Part # (1 row per unique LCSC SKU)
    bom_path = out_dir / f"{name}_bom_jlc.csv"
    with open(bom_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "MPN", "Manufacturer",
                    "Mouser_SKU", "DigiKey_SKU", "TME_SKU"])
        for lcsc in sorted(lcsc_bom_refs):
            spec, mpn, mfr, fp, mouser, digikey, tme = lcsc_bom_meta[lcsc]
            w.writerow([f"{spec} ({mpn})", ",".join(lcsc_bom_refs[lcsc]), fp, lcsc, mpn, mfr,
                        mouser, digikey, tme])

    with open(out_dir / "order_lcsc.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["LCSC Part Number", "Quantity", "Manufacturer Part Number", "Value", "Footprint", "Designators"])
        for lcsc in sorted(lcsc_order_refs):
            refs = lcsc_order_refs[lcsc]
            mpn, spec, fp = lcsc_order_meta[lcsc]
            w.writerow([lcsc, len(refs), mpn, spec, fp, " ".join(f"{name}:{r}" for r in refs)])

    non_lcsc_smd = [
        (name, mpn, len(refs), f"{mfr} {mpn} ({spec}, {fp})", mouser, digikey, tme, ",".join(refs))
        for (mpn, mfr, spec, fp, mouser, digikey, tme), refs in sorted(non_lcsc_groups.items())
    ]

    write_components_csv(name, pcb_path, circ, pcb_path.parent / f"{name}_components.csv")
    return {
        "jlc_smd": len(jlc_smd_refs),
        "top_smd": top_cnt,
        "bot_smd": bot_cnt,
        "bom_lines": len(lcsc_bom_refs),
        "lcsc_lines": len(lcsc_order_refs),
        "non_lcsc_smd": non_lcsc_smd,
        "lcsc_order_refs": lcsc_order_refs,
        "lcsc_order_meta": lcsc_order_meta,
        "gerbers": zpath.name,
    }


def write_mimo_combined_order_lcsc(
    out_path: Path,
    per_board: dict[str, tuple[dict[str, list[str]], dict[str, tuple[str, str, str]]]],
) -> int:
    """Write combined 1x 64-ch MIMO order_lcsc.csv (2x mimo-rx-32 + 1x mimo-tx-4ch + 1x mimo-carrier)."""
    merged_refs: dict[str, list[str]] = defaultdict(list)
    merged_meta: dict[str, tuple[str, str, str]] = {}
    for bname, tags in MIMO_UNIT_MULTIPLIERS:
        if bname not in per_board:
            continue
        groups, meta = per_board[bname]
        for lcsc, refs in groups.items():
            for tag in tags:
                merged_refs[lcsc].extend(f"{tag}:{r}" for r in refs)
            merged_meta.setdefault(lcsc, meta[lcsc])
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["LCSC Part Number", "Quantity", "Manufacturer Part Number", "Value", "Footprint", "Designators"])
        for lcsc in sorted(merged_refs):
            refs = merged_refs[lcsc]
            mpn, spec, fp = merged_meta[lcsc]
            w.writerow([lcsc, len(refs), mpn, spec, fp, " ".join(refs)])
    return len(merged_refs)


def write_mimo_order_elsewhere(
    out_path: Path,
    non_lcsc_smd: list[tuple],
    mech_bom_csv: Path | None,
) -> int:
    """Write combined 1x 64-ch MIMO order_elsewhere.csv (non-LCSC SMDs + off-board + mechanical_bom.csv)."""
    mult_by_board = {bname: len(tags) for bname, tags in MIMO_UNIT_MULTIPLIERS}
    rows: list[tuple[str, str, str, str, str, str, str]] = []

    for bname, mpn, qty, desc, mouser, digikey, tme, refs in non_lcsc_smd:
        mult = mult_by_board.get(bname, 1)
        note = _NON_LCSC_WARNINGS.get(mpn, "Non-LCSC SMT — procure from Mouser/DigiKey/TME")
        rows.append((f"{bname}:SMD:{mpn} ({refs})", str(qty * mult), desc, mouser, digikey, tme, note))

    rows.extend(MIMO_OFFBOARD_ITEMS)

    if mech_bom_csv and mech_bom_csv.exists():
        with open(mech_bom_csv, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                rows.append((
                    f"mech-mimo-4x64:{r['Part']}",
                    r["Qty"],
                    f"{r['Material/Process']} ({r['Est_Mass_g']} g est.) — {r['Notes']}",
                    "", "", "", r["Material/Process"],
                ))

    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Item", "Quantity", "Part", "Mouser", "Digi-Key", "TME", "Other sources"])
        for row in rows:
            w.writerow(row)
    return len(rows)


def main() -> None:
    base = ROOT / "build" / "pcb" / "mimo-4x64"
    targets = (
        ("mimo-rx-32", mimo_rx_32_circuit()),
        ("mimo-tx-4ch", mimo_tx_4ch_circuit()),
        ("mimo-carrier", mimo_carrier_circuit()),
        ("mimo-pvdf-array", mimo_pvdf_array_circuit()),
    )
    all_non_lcsc: list[tuple] = []
    per_board_lcsc: dict[str, tuple[dict[str, list[str]], dict[str, tuple[str, str, str]]]] = {}
    for name, circ in targets:
        pcb_path = base / name / f"{name}-routed.kicad_pcb"
        if not pcb_path.exists():
            raise FileNotFoundError(f"Missing routed MIMO board: {pcb_path}")
        info = export_mimo_board(name, pcb_path, circ, base / name / "fab")
        all_non_lcsc.extend(info.pop("non_lcsc_smd"))
        per_board_lcsc[name] = (info.pop("lcsc_order_refs"), info.pop("lcsc_order_meta"))
        print(f"{name}: {info}")

    n_lcsc = write_mimo_combined_order_lcsc(base / "order_lcsc.csv", per_board_lcsc)
    print(f"mimo-4x64/order_lcsc.csv: {n_lcsc} consolidated LCSC lines (2x mimo-rx-32 + 1x mimo-tx-4ch + 1x mimo-carrier)")
    mech_csv = ROOT / "build" / "mechanical" / "mimo-4x64" / "mechanical_bom.csv"
    n_else = write_mimo_order_elsewhere(base / "order_elsewhere.csv", all_non_lcsc, mech_csv)
    print(f"mimo-4x64/order_elsewhere.csv: {n_else} consolidated non-LCSC items")


if __name__ == "__main__":
    main()
