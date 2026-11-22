"""Force and seal budgets (docs/mechanical-fixing.md); pure arithmetic on the parameters."""

from dataclasses import replace

from fls_mech import budget
from fls_mech.params import PRINTED


def test_support_lip_and_crosstalk(built):
    p, _ = built
    f = budget.forces(p)
    assert budget.crosstalk(p) <= -40.0                  # rib path, worst case (est.); RFQ target −30 dB in total
    assert budget.crosstalk(replace(p, **PRINTED)) <= -40.0
    assert f["rib_mpa"] < 1.0 and f["rib_sag"] < 0.05
    assert budget.lip_clear_angle(p) >= 45.0
    assert f["lip_mpa"] < 1.0


def test_stiffening_keeps_pin_stroke(built):
    p, _ = built
    for q in (p, replace(p, **PRINTED)):                 # JLC metal + CNC PC (default) and own-printer variants
        sw = budget.stroke_window(q)
        assert q.pin_work[0] <= sw["min"] and sw["max"] <= q.pin_work[1], q.stiff_material
        assert sw["bond_range"][0] > 0.1, q.rib_material


JLCCNC_SHEET = (0.5, 0.8, 1.0, 1.2, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0)   # jlccnc.com sheet-metal thicknesses


def test_metal_parts_come_from_jlccnc_sheet(built):
    p, _ = built
    assert p.rib_material == "steel" and min(abs(p.rib_h - t) for t in JLCCNC_SHEET) < 1e-6
    assert p.stiff_material == "steel" and p.stiff_t in JLCCNC_SHEET          # one metal: SUS304 ribs and bars
    assert abs(p.stiff_t - p.rib_h) < 1e-6, "ribs and bars come from one 3 mm sheet"


def test_tx_board_stiffened(built):
    p, parts = built
    assert "tx-stiffener" in parts
    for q in (p, replace(p, **PRINTED)):
        assert budget.tx_sag(q) < 0.05, q.stiff_material


def test_module_pcb_area_fits(built):
    """The ribs, bars and posts must leave the module PCB placeable (est. parts list in fls_mech/pcb_area.py)."""
    from fls_mech import pcb_area
    p, _ = built
    for side, u in pcb_area.utilisation(p).items():
        assert u["util"] <= pcb_area.LIMIT, (side, round(u["util"], 2))
