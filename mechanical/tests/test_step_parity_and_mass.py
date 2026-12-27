"""Committed STEP watertightness & parity and pocket-pod O-ring squeeze for the pocket pod.

The legacy 32/128-ch head STEP parity, thermal-expansion, and head mass/buoyancy checks were removed with
the archived stake head (ADR-0041). This file now covers only the surviving pocket pod: committed STEP
parity, O-ring squeeze, and the pocket-pod mass budget (same limits as before).
"""

from pathlib import Path

import cadquery as cq

from fls_mech import pocket_pod

ROOT = Path(__file__).resolve().parents[2]
MECH_OUT = ROOT / "build" / "mechanical"

# Material densities in g/cm^3 (kg/m^3 / 1000)
DENSITY_G_CM3 = {
    "asa": 1.07,
}


def _check_step_matches(step_path: Path, ref_shape, vol_tol: float = 0.005, bb_tol_mm: float = 0.05) -> None:
    assert step_path.exists() and step_path.stat().st_size > 500, f"Missing STEP: {step_path}"
    assert ref_shape.isValid(), f"{step_path.name}: current CAD reference B-Rep invalid"
    loaded = cq.importers.importStep(str(step_path)).val()
    assert len(loaded.Solids()) == 1, f"{step_path.name}: expected 1 closed solid, got {len(loaded.Solids())}"

    l_vol = loaded.Volume()
    r_vol = ref_shape.Volume()
    assert l_vol > 0 and abs(l_vol - r_vol) / max(r_vol, 1.0) <= vol_tol, (
        f"{step_path.name} stale STEP volume {l_vol:.1f} mm^3 vs current CAD {r_vol:.1f} mm^3"
    )
    lb, rb = loaded.BoundingBox(), ref_shape.BoundingBox()
    for axis, lv, rv in (("X", lb.xlen, rb.xlen), ("Y", lb.ylen, rb.ylen), ("Z", lb.zlen, rb.zlen)):
        assert abs(lv - rv) <= bb_tol_mm, f"{step_path.name} stale {axis} span {lv:.2f} vs {rv:.2f} mm"


def test_committed_pocket_pod_step_files_and_oring_compression():
    """Verify committed pocket-pod STEP parity AND 2.50 mm NBR70 O-ring axial groove squeeze & fill."""
    pod_parts = pocket_pod.build_pocket_pod()
    _check_step_matches(MECH_OUT / "pocket-pod" / "pocket-pod-shell.step", pod_parts["pocket-pod-shell"].val())
    _check_step_matches(MECH_OUT / "pocket-pod" / "pocket-pod-lid.step", pod_parts["pocket-pod-lid"].val())

    # Pocket-pod axial tongue-and-groove O-ring gland: width=(6.4-0.8)/2=2.80 mm, depth=1.95 mm, cord=2.50+-0.08 mm
    cs_nom, cs_tol = 2.50, 0.08
    gland_d, gland_w, fdm_z_tol = 1.95, 2.80, 0.12
    sq_nom = (cs_nom - gland_d) / cs_nom
    sq_min = ((cs_nom - cs_tol) - (gland_d + fdm_z_tol)) / (cs_nom - cs_tol)
    sq_max = ((cs_nom + cs_tol) - (gland_d - fdm_z_tol)) / (cs_nom + cs_tol)
    fill_nom = (3.14159265 * (cs_nom / 2.0) ** 2) / (gland_w * gland_d)
    assert 0.18 <= sq_nom <= 0.26, f"pocket-pod nominal O-ring squeeze {sq_nom:.3f}"
    assert sq_min >= 0.12 and sq_max <= 0.34, f"pocket-pod worst-case squeeze [{sq_min:.3f}, {sq_max:.3f}]"
    assert fill_nom <= 0.92, f"pocket-pod O-ring fill {fill_nom:.3f} > 0.92"


def test_pocket_pod_mass_budget():
    """Pocket pod mass budget (ASA shell/lid + 4x 606090 cells ~288 g + TR3000 ~80 g + pocket-poe ~40 g)."""
    pod = pocket_pod.build_pocket_pod()
    pod_asa_g = (pod["pocket-pod-shell"].val().Volume() + pod["pocket-pod-lid"].val().Volume()) * 1e-3 * DENSITY_G_CM3["asa"]
    pod_total_g = pod_asa_g + 288.0 + 80.0 + 40.0 + 35.0
    assert 450.0 <= pod_total_g <= 800.0, f"pocket-pod mass {pod_total_g:.0f} g out of pocket budget"
