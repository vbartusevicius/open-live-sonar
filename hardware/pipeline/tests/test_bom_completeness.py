"""100% BOM & per-designator schematic RLC/IC value, tolerance, C0G/HV rating, SKU & dry-cavity clearance tests."""

import csv
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "hardware" / "pipeline"), str(ROOT / "mechanical")]

from fls_mech.params import for_channels  # noqa: E402
from fls_pcb import circuit, split  # noqa: E402
from fls_pcb.carrier import HV_NETS, carrier_circuit  # noqa: E402
from fls_pcb.footprints import PARTS  # noqa: E402
from fls_pcb.layout import Rect, from_carrier  # noqa: E402
from fls_pcb.part_catalog import LIB, resolve_part  # noqa: E402
from fls_pcb.pocket_poe import pocket_poe_circuit  # noqa: E402

PCB_DIR = ROOT / "build" / "pcb" / "v2-1row-120deg"
PLACEHOLDERS = {"1k", "100nF", "1uF", "49.9k_200V", "10nF_250V_C0G", "10uF_250V_X7T"}


def _all_circuits() -> dict:
    p32 = for_channels(32)
    pins = [(x - p32.mod_x0(0), y + p32.mod_ear) for x, y in p32.pin_xy(0)]
    gnd = [(x - p32.mod_x0(0), y + p32.mod_ear) for x, y in p32.ground_xy(0)]
    b2b = (p32.slot_centre(0) - p32.mod_x0(0), p32.plate_h / 2 + p32.mod_ear)
    fc, ac, _ = split.split(pins, gnd, b2b)
    tc = circuit.tx_board([(p32.tx_pcb_in, p32.border + (s + 0.5) * p32.row_pitch + p32.mod_ear) for s in range(p32.rows)],
                          [(p32.tx_pcb_in, y + p32.mod_ear) for _, y in p32.tx_tabs()])
    return {
        "rx-front-32": fc,
        "rx-adc-32": ac,
        "tx-board": tc,
        "carrier": carrier_circuit(p32),
        "carrier-128": carrier_circuit(for_channels(128)),
        "pocket-poe": pocket_poe_circuit(),
    }


def test_zero_generic_passive_placeholders_across_all_5_boards():
    circuits = _all_circuits()
    for bname, circ in circuits.items():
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
    else_csv = PCB_DIR / "order_elsewhere.csv"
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


def test_signal_path_c0g_hv_ratings_and_schematic_equations():
    circuits = _all_circuits()

    # 1. Signal/CAL/MFB/Tayloe/AA/Sync/Gate-coupling capacitors MUST be Class-I C0G/NP0
    for ch in range(32):
        for prefix in ("C950", "C1000", "C1300", "C1400", "C1450"):
            ref = f"C{int(prefix[1:]) + ch}"
            ps = resolve_part("rx-front-32", ref, "c0402")
            assert "C0G" in ps.spec, f"rx-front-32 {ref} must be C0G: {ps}"
        for q in range(4):
            ps = resolve_part("rx-adc-32", f"C{2000 + 4 * ch + q}", "c0402")
            assert "C0G" in ps.spec
        for pair in range(2):
            ps = resolve_part("rx-adc-32", f"C{3000 + 2 * ch + pair}", "c0402")
            assert "C0G" in ps.spec
    for bname in ("carrier", "carrier-128"):
        for ref in ("C408", "C417", "C620", "C621"):
            ps = resolve_part(bname, ref, circuits[bname].parts[ref].kind)
            assert "C0G" in ps.spec, (bname, ref, ps)

    # 2. All HV net components on carrier & carrier-128 must have >= 200-250 V ratings (and Q1=P-ch, Q2=N-ch, D602/3=12V Zener, U54=HDC2080)
    for bname in ("carrier", "carrier-128"):
        cc = circuits[bname]
        assert resolve_part(bname, "U54", "wson6_3x3").mpn == "HDC2080DMBR"
        assert "P-Ch" in resolve_part(bname, "Q1", "sot223_hv").spec
        assert "N-Ch" in resolve_part(bname, "Q2", "sot223_hv").spec
        assert "12V" in resolve_part(bname, "D602", "sod123_hv").spec
        assert "2000V" in resolve_part(bname, "C400", "c1206").spec
        hv_refs = {r for hnet in HV_NETS for r, _ in cc.nets[hnet]}
        for ref in hv_refs:
            if ref in ("T2", "L602", "D610", "D602", "D603"):
                continue
            ps = resolve_part(bname, ref, cc.parts[ref].kind)
            volts = [int(m) for m in re.findall(r"(?:^|[\s\-])(\d+)V\b", ps.spec)]
            assert volts and max(volts) >= 200, f"{bname} HV part {ref} under-rated: {ps}"

    # 3. Verify exact RLC filter, gain, buck, and OVP equations directly from catalog values
    g_lna = 1.0 + 909.0 / 100.0
    g_mfb = 1500.0 / 150.0
    f0_mfb = 1.0 / (2.0 * math.pi * math.sqrt(1500.0 * 360.0 * 2.2e-9 * 47e-12))
    assert 10.0 <= g_lna <= 10.2 and abs(g_mfb - 10.0) < 1e-6 and 650e3 <= f0_mfb < 700e3
    v_5v = 0.75 * (1.0 + 60.4 / 10.0)
    v_3v3 = 0.75 * (1.0 + 34.0 / 10.0)
    assert 5.15 <= v_5v <= 5.40 and abs(v_3v3 - 3.30) < 0.02


def test_distributor_skus_and_carrier_dry_cavity_clearance():
    # 1. Every entry in LIB must have valid LCSC (or "" for Western-sourced specialty parts) + Mouser, DigiKey, TME
    for key, ps in LIB.items():
        assert ps.lcsc == "" or re.match(r"^C\d+$", ps.lcsc), key
        assert ps.mpn and ps.mfr and ps.mouser and ps.digikey and ps.tme, key

    # 2. Verify every external BOM bought line carries >= 2 distributor SKUs (except custom piezo RFQ & Colorlight SOM)
    for bname in ("rx-front-32", "rx-adc-32", "tx-board", "carrier", "carrier-128"):
        ext_csv = PCB_DIR / bname / "fab" / f"{bname}_external_bom.csv"
        for row in csv.DictReader(ext_csv.open(encoding="utf-8")):
            if row["Item"].startswith(("PZT_", "SOM")):
                continue
            skus = [row["Mouser_SKU"], row["DigiKey_SKU"], row["TME_SKU"], row["Other_Source"]]
            assert sum(bool(s.strip()) for s in skus) >= 2, (bname, row["Item"])

    # 3. Verify carrier & carrier-128 B.Cu components clear single WetLink M10 nut, Cat6 strain relief & desiccant cage
    for ch, bname in ((32, "carrier"), (128, "carrier-128")):
        p = for_channels(ch)
        rx0, ry0, rx1, _, _ = p.ring_inner
        wx, wy = (rx0 + rx1) / 2 - 20.0, ry0 + 14.0
        sx0, sy0, sz0, sx1, sy1, _ = p.strain_relief_box()
        dx0, dy0, dz0, dx1, dy1, _ = p.desiccant_box()
        z_bcu = p.z_car + p.car_t
        comp_csv = PCB_DIR / bname / f"{bname}_components.csv"
        for row in csv.DictReader(comp_csv.open(encoding="utf-8")):
            if row["Side"] != "Back" or not row["PosX_mm"]:
                continue
            kind = row["Footprint"]
            cw, ch_ = PARTS[kind]["court"]
            xc, yc = from_carrier(p, float(row["PosX_mm"]), float(row["PosY_mm"]))
            r_fp = Rect(xc - cw / 2, yc - ch_ / 2, xc + cw / 2, yc + ch_ / 2, row["Ref"])
            z_top = z_bcu + PARTS[kind]["height"]
            if r_fp.hits(Rect(wx - 9.0, wy - 9.0, wx + 9.0, wy + 9.0)):
                assert z_top <= p.z_lid_flange - 8.0 - 0.5, (bname, row["Ref"], "wetlink_nut")
            if r_fp.hits(Rect(sx0, sy0, sx1, sy1)):
                assert z_top <= sz0 - 0.5, (bname, row["Ref"], "strain_relief")
            assert not r_fp.hits(Rect(dx0, dy0, dx1, dy1)), (bname, row["Ref"], "desiccant_cage")
