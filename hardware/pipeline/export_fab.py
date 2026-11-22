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
from fls_pcb.bom_notes import write_components_csv, write_external_bom_csv  # noqa: E402
from fls_pcb.carrier import carrier_circuit  # noqa: E402
from fls_pcb.footprints import PARTS  # noqa: E402
from fls_pcb.part_catalog import resolve_part  # noqa: E402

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
    write_components_csv(name, pcb_path, circ, pcb_path.parent / f"{name}_components.csv")
    write_external_bom_csv(name, out_dir / f"{name}_external_bom.csv")
    return {"smd_parts": len(smd_refs), "bom_lines": len(groups), "gerbers": zpath.name}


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
    ]
    for tag, name, kpath, circ, fab_dir in targets:
        if not kpath.exists():
            print(f"SKIP {tag}/{name}: missing {kpath.relative_to(ROOT)}")
            continue
        info = export_board(tag, name, kpath, circ, fab_dir)
        print(f"{tag}/{name}: {info}")


if __name__ == "__main__":
    main()
