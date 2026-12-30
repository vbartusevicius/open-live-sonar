#!/usr/bin/env python3
"""Export JLCPCB-ready Gerbers, BOM (*_bom_jlc.csv), and CPL (*_cpl_jlc.csv) for the pocket-poe board (eda image).

    docker compose run --rm -T eda "python3 hardware/pipeline/export_fab.py"

The legacy 32/128-ch carrier / rx-front / rx-adc / tx-board fab export was removed with the archived stake
head (ADR-0041); the 4x64 MIMO boards have their own `export_mimo_fab.py`. This script now covers only the
surviving pocket-poe board and regenerates the unified `order_elsewhere.csv` (pocket-poe non-LCSC items).
"""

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

from fls_pcb import circuit  # noqa: E402
from fls_pcb.bom_notes import write_components_csv, write_external_bom_csv, write_order_elsewhere_csv  # noqa: E402
from fls_pcb.footprints import PARTS  # noqa: E402
from fls_pcb.part_catalog import resolve_part  # noqa: E402
from fls_pcb.pocket_poe import pocket_poe_circuit  # noqa: E402

FAB_LAYERS = ["F.Mask", "B.Mask", "F.Paste", "B.Paste", "F.SilkS", "B.SilkS", "Edge.Cuts"]


def _cli(*args: str) -> None:
    subprocess.run(["kicad-cli", *args], check=True, capture_output=True, text=True)


def export_board(tag: str, name: str, pcb_path: Path, circ: circuit.Circuit, out_dir: Path) -> dict:
    shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    board = pcbnew.LoadBoard(str(pcb_path))
    copper = [board.GetLayerName(layer) for layer in board.GetEnabledLayers().CuStack()]
    del board
    smd_refs = {ref for ref, part in circ.parts.items() if not PARTS[part.kind].get("drill")}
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
        with open(raw_pos, encoding="utf-8") as fh, open(cpl_path, "w", newline="", encoding="utf-8") as out_fh:
            w = csv.writer(out_fh)
            w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
            for row in csv.DictReader(fh):
                if row["Ref"] not in smd_refs:
                    continue
                side = "Bottom" if row["Side"].lower().startswith("b") else "Top"
                rot = int(round(float(row["Rot"]))) % 360
                w.writerow([row["Ref"], f"{float(row['PosX']):.3f}mm", f"{float(row['PosY']):.3f}mm", side, rot])
    groups = defaultdict(list)
    for ref, part in sorted(circ.parts.items()):
        if ref not in smd_refs:
            continue
        ps = resolve_part(name, ref, part.kind)
        groups[(ps.spec, ps.mpn, ps.mfr, part.kind, ps.lcsc, ps.mouser, ps.digikey, ps.tme)].append(ref)
    bom_path = out_dir / f"{name}_bom_jlc.csv"
    with open(bom_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "MPN", "Manufacturer",
                    "Mouser_SKU", "DigiKey_SKU", "TME_SKU"])
        for (spec, mpn, mfr, fp, lcsc, mouser, digikey, tme), refs in sorted(groups.items()):
            w.writerow([f"{spec} ({mpn})", ",".join(refs), fp, lcsc, mpn, mfr, mouser, digikey, tme])

    # Per-board order_lcsc.csv (exact columns: LCSC Part Number,Quantity,Manufacturer Part Number,Value,Footprint,Designators)
    lcsc_groups = defaultdict(list)
    lcsc_meta = {}
    for ref, part in sorted(circ.parts.items()):
        ps = resolve_part(name, ref, part.kind)
        if not ps.lcsc or not ps.lcsc.startswith("C"):
            continue
        lcsc_groups[ps.lcsc].append(ref)
        lcsc_meta[ps.lcsc] = (ps.mpn, ps.spec, part.kind)
    with open(out_dir / "order_lcsc.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["LCSC Part Number", "Quantity", "Manufacturer Part Number", "Value", "Footprint", "Designators"])
        for lcsc in sorted(lcsc_groups):
            refs = lcsc_groups[lcsc]
            mpn, spec, fp = lcsc_meta[lcsc]
            w.writerow([lcsc, len(refs), mpn, spec, fp, " ".join(f"{name}:{r}" for r in refs)])

    non_lcsc_smd = []
    for (spec, mpn, mfr, fp, lcsc, mouser, digikey, tme), refs in sorted(groups.items()):
        if not lcsc:
            non_lcsc_smd.append((name, mpn, len(refs), f"{mfr} {mpn} ({spec}, {fp})",
                                 mouser, digikey, tme, ",".join(refs)))

    write_components_csv(name, pcb_path, circ, pcb_path.parent / f"{name}_components.csv")
    write_external_bom_csv(name, out_dir / f"{name}_external_bom.csv")
    return {
        "smd_parts": len(smd_refs),
        "bom_lines": len(groups),
        "lcsc_lines": len(lcsc_groups),
        "non_lcsc_smd": non_lcsc_smd,
        "lcsc_groups": lcsc_groups,
        "lcsc_meta": lcsc_meta,
        "gerbers": zpath.name,
    }


def main() -> None:
    base = ROOT / "build" / "pcb" / "mimo-4x64"
    name = "pocket-poe"
    kpath = base / name / f"{name}-routed.kicad_pcb"
    if not kpath.exists():
        print(f"SKIP {name}: missing {kpath.relative_to(ROOT)}")
        return
    info = export_board(name, name, kpath, pocket_poe_circuit(), base / name / "fab")
    all_non_lcsc = info.pop("non_lcsc_smd")
    info.pop("lcsc_groups")
    info.pop("lcsc_meta")
    print(f"{name}: {info}")
    # Per-board order_lcsc.csv is already written by export_board; no combined merge needed (single board).
    n_else = write_order_elsewhere_csv(base / name / "order_elsewhere.csv", None, all_non_lcsc)
    print(f"order_elsewhere.csv: {n_else} consolidated non-LCSC items")


if __name__ == "__main__":
    main()
