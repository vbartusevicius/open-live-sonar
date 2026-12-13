#!/usr/bin/env python3
"""Export JLCPCB-ready Gerbers, BOM (*_bom_jlc.csv), and CPL (*_cpl_jlc.csv) from routed boards (pcb image).

    docker compose run --rm -T pcb hardware/pipeline/export_fab.py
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
sys.path[:0] = [str(ROOT / "hardware" / "pipeline"), str(ROOT / "mechanical")]

from fls_mech.params import for_channels  # noqa: E402
from fls_pcb import circuit, split  # noqa: E402
from fls_pcb.bom_notes import write_components_csv, write_external_bom_csv, write_order_elsewhere_csv  # noqa: E402
from fls_pcb.carrier import carrier_circuit  # noqa: E402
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


UNIT_32CH_BOARDS = ("rx-front-32", "rx-adc-32", "carrier", "tx-board", "pocket-poe")


def write_combined_order_lcsc(
    out_path: Path,
    per_board: dict[str, tuple[dict[str, list[str]], dict[str, tuple[str, str, str]]]],
    boards: tuple[str, ...] = UNIT_32CH_BOARDS,
) -> int:
    """Merge per-board LCSC items into one deduplicated BOM for 1x 32-ch unit + pocket pod."""
    merged_refs: dict[str, list[str]] = defaultdict(list)
    merged_meta: dict[str, tuple[str, str, str]] = {}
    for bname in boards:
        if bname not in per_board:
            continue
        groups, meta = per_board[bname]
        for lcsc, refs in groups.items():
            merged_refs[lcsc].extend(f"{bname}:{r}" for r in refs)
            if lcsc not in merged_meta:
                merged_meta[lcsc] = meta[lcsc]
    with open(out_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["LCSC Part Number", "Quantity", "Manufacturer Part Number", "Value", "Footprint", "Designators"])
        for lcsc in sorted(merged_refs):
            refs = merged_refs[lcsc]
            mpn, spec, fp = merged_meta[lcsc]
            w.writerow([lcsc, len(refs), mpn, spec, fp, " ".join(refs)])
    return len(merged_refs)


def main() -> None:
    p = for_channels(32)
    pins = [(x - p.mod_x0(0), y + p.mod_ear) for x, y in p.pin_xy(0)]
    gnd = [(x - p.mod_x0(0), y + p.mod_ear) for x, y in p.ground_xy(0)]
    yc = p.plate_h / 2 + p.mod_ear
    b2b = (p.slot_centre(0) - p.mod_x0(0), yc)
    front_c, adc_c, _ = split.split(pins, gnd, b2b)
    tx_c = circuit.tx_board(
        [(p.tx_pcb_in, p.border + (s + 0.5) * p.row_pitch + p.mod_ear) for s in range(p.rows)],
        [(p.tx_pcb_in, y + p.mod_ear) for _, y in p.tx_tabs()],
    )
    v2 = ROOT / "build" / "pcb" / "v2-1row-120deg"
    targets = [
        ("rx-front-32", "rx-front-32", v2 / "rx-front-32" / "rx-front-32-routed.kicad_pcb", front_c, v2 / "rx-front-32" / "fab"),
        ("rx-adc-32", "rx-adc-32", v2 / "rx-adc-32" / "rx-adc-32-routed.kicad_pcb", adc_c, v2 / "rx-adc-32" / "fab"),
        ("tx-board", "tx-board", v2 / "tx-board" / "tx-board-routed.kicad_pcb", tx_c, v2 / "tx-board" / "fab"),
        ("carrier", "carrier", v2 / "carrier" / "carrier-routed.kicad_pcb", carrier_circuit(p), v2 / "carrier" / "fab"),
        ("carrier-128", "carrier-128", v2 / "carrier-128" / "carrier-128-routed.kicad_pcb",
         carrier_circuit(for_channels(128)), v2 / "carrier-128" / "fab"),
        ("pocket-poe", "pocket-poe", v2 / "pocket-poe" / "pocket-poe-routed.kicad_pcb",
         pocket_poe_circuit(), v2 / "pocket-poe" / "fab"),
    ]
    all_non_lcsc = []
    per_board_lcsc: dict[str, tuple[dict[str, list[str]], dict[str, tuple[str, str, str]]]] = {}
    for tag, name, kpath, circ, fab_dir in targets:
        if not kpath.exists():
            print(f"SKIP {tag}/{name}: missing {kpath.relative_to(ROOT)}")
            continue
        info = export_board(tag, name, kpath, circ, fab_dir)
        all_non_lcsc.extend(info.pop("non_lcsc_smd"))
        per_board_lcsc[name] = (info.pop("lcsc_groups"), info.pop("lcsc_meta"))
        print(f"{tag}/{name}: {info}")
    n_lcsc = write_combined_order_lcsc(v2 / "order_lcsc.csv", per_board_lcsc)
    print(f"order_lcsc.csv: {n_lcsc} consolidated LCSC lines ({', '.join(UNIT_32CH_BOARDS)})")
    mech_csv = ROOT / "build" / "mechanical" / "32ch" / "mechanical_bom.csv"
    n_else = write_order_elsewhere_csv(v2 / "order_elsewhere.csv", mech_csv, all_non_lcsc)
    print(f"order_elsewhere.csv: {n_else} consolidated non-LCSC items")


if __name__ == "__main__":
    main()
