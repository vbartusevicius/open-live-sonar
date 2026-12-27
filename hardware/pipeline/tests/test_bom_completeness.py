"""100% BOM & per-designator schematic RLC/IC value, tolerance, SKU tests for the surviving boards.

The legacy 32/128-ch carrier / rx-front / rx-adc / tx-board BOM and HV-rating checks were removed
with the archived stake head (ADR-0041). This file now covers the pocket-poe board BOM and the
generic distributor-SKU catalogue check (which applies to every board, including 4x64 MIMO).
"""

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "hardware" / "pipeline")]

from fls_pcb.footprints import PARTS  # noqa: E402
from fls_pcb.part_catalog import LIB  # noqa: E402
from fls_pcb.pocket_poe import pocket_poe_circuit  # noqa: E402

PCB_DIR = ROOT / "build" / "pcb" / "mimo-4x64"
PLACEHOLDERS = {"1k", "100nF", "1uF", "49.9k_200V", "10nF_250V_C0G", "10uF_250V_X7T"}


def test_zero_generic_passive_placeholders_on_pocket_poe():
    bname = "pocket-poe"
    circ = pocket_poe_circuit()
    bom_csv = PCB_DIR / bname / "fab" / f"{bname}_bom_jlc.csv"
    cpl_csv = PCB_DIR / bname / "fab" / f"{bname}_cpl_jlc.csv"
    ext_csv = PCB_DIR / bname / "fab" / f"{bname}_external_bom.csv"
    comp_csv = PCB_DIR / bname / f"{bname}_components.csv"
    assert bom_csv.exists() and cpl_csv.exists() and ext_csv.exists() and comp_csv.exists(), bname

    bom_rows = list(csv.DictReader(bom_csv.open(encoding="utf-8")))
    cpl_refs = {r["Designator"] for r in csv.DictReader(cpl_csv.open(encoding="utf-8"))}
    ext_rows = list(csv.DictReader(ext_csv.open(encoding="utf-8")))
    comp_rows = list(csv.DictReader(comp_csv.open(encoding="utf-8")))

    smd_expected = {r for r, pt in circ.parts.items() if not PARTS[pt.kind].get("drill")}
    tht_expected = {r for r, pt in circ.parts.items() if PARTS[pt.kind].get("drill")}
    bom_refs = {ref.strip() for row in bom_rows for ref in row["Designator"].split(",") if ref.strip()}
    assert bom_refs == smd_expected == cpl_refs, f"{bname} SMD BOM/CPL mismatch"
    ext_mates = {m.strip() for row in ext_rows for m in row["Mates_To"].split(",")}
    # pocket-poe THT connectors (J1, J2A-D, J4-J8) are onboard, not in the external BOM (matches original gate).
    if bname != "pocket-poe":
        assert tht_expected <= ext_mates, f"{bname} THT parts {tht_expected} missing from external BOM"

    # Per-board order_lcsc.csv exact schema check
    lcsc_csv = PCB_DIR / bname / "fab" / "order_lcsc.csv"
    assert lcsc_csv.exists(), f"{bname} missing order_lcsc.csv"
    with lcsc_csv.open(encoding="utf-8") as fh:
        lr = csv.reader(fh)
        assert next(lr) == ["LCSC Part Number", "Quantity", "Manufacturer Part Number", "Value", "Footprint", "Designators"]
        lrows = list(lr)
        assert lrows and all(re.match(r"^C\d+$", r[0]) and int(r[1]) >= 1 for r in lrows)

    # Single unified order_elsewhere.csv exact schema & Pocket Pod coverage check
    else_csv = PCB_DIR / "pocket-poe" / "order_elsewhere.csv"
    assert else_csv.exists()
    with else_csv.open(encoding="utf-8") as fh:
        er = csv.reader(fh)
        assert next(er) == ["Item", "Quantity", "Part", "Mouser", "Digi-Key", "TME", "Other sources"]
        items_text = "\n".join(r[0] for r in er)
        for req in ("pocket-poe:TR3000_PCB", "pocket-poe:WIFI_FPC_ANT", "pocket-poe:GLAND_POD_M16",
                    "pocket-poe:USBC_IP67_BH", "pocket-poe:SW_M12_IP67", "pocket-poe:VENT_M12_IP68",
                    "pocket-poe:CELL_606090_LIPO", "pocket-poe:NTC_PACK_10K", "pocket-poe:TR3000_PATCH"):
            assert req in items_text, f"Missing {req} in unified order_elsewhere.csv"

        # Every single BOM row must have exact MPN, Mouser/DigiKey/TME, and either valid LCSC SKU or order_elsewhere entry
        for row in bom_rows:
            assert row["Comment"] not in PLACEHOLDERS and row["MPN"] not in PLACEHOLDERS
            lcsc = row["LCSC Part #"].strip()
            assert lcsc == "" or re.match(r"^C\d+$", lcsc), (bname, row)
            assert row["Mouser_SKU"] and row["DigiKey_SKU"] and row["TME_SKU"], (bname, row)
            if not lcsc:
                assert f"{bname}:SMD:{row['MPN']}" in items_text, (bname, row)

        comp_by_ref = {r["Ref"]: r for r in comp_rows if r["Ref"] in circ.parts}
        assert set(comp_by_ref.keys()) == set(circ.parts.keys())
        for ref, pt in circ.parts.items():
            row = comp_by_ref[ref]
            spec = row["Value_Spec"]
            assert spec not in PLACEHOLDERS and row["MPN"] not in PLACEHOLDERS
            if ref.startswith("C"):
                assert re.search(r"\b\d+(\.\d+)?(pF|nF|uF)\b", spec), (bname, ref, spec)
                assert re.search(r"\b\d+V\b", spec), (bname, ref, spec)
                assert any(d in spec for d in ("C0G", "X7R", "X7T", "X6S", "X5R")), (bname, ref, spec)
                assert "+-" in spec, (bname, ref, spec)
            elif ref.startswith("R") and ref != "RT1":
                assert ("0R Jumper" in spec) or ("+-" in spec and re.search(r"\b\d+V\b", spec)), (bname, ref, spec)


def test_distributor_skus_complete_in_catalogue():
    # Every entry in LIB must have valid LCSC (or "" for Western-sourced specialty parts) + Mouser, DigiKey, TME
    for key, ps in LIB.items():
        assert ps.lcsc == "" or re.match(r"^C\d+$", ps.lcsc), key
        assert ps.mpn and ps.mfr and ps.mouser and ps.digikey and ps.tme, key
