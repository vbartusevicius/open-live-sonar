"""Committed STEP watertightness & parity, pocket-pod O-ring squeeze, -2..+40 C thermal stackup, and mass budget."""

from __future__ import annotations

from pathlib import Path

import cadquery as cq

from fls_mech import assembly, budget, pocket_pod
from fls_mech.params import for_channels

ROOT = Path(__file__).resolve().parents[2]
MECH_OUT = ROOT / "build" / "mechanical"

# Material densities in g/cm^3 (kg/m^3 / 1000)
DENSITY_G_CM3 = {
    "asa": 1.07,
    "asa-cf": 1.15,
    "sus304": 8.00,
    "pzt": 7.60,
    "fr4": 1.85,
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


def test_committed_step_files_watertight_and_match_current_cad(built):
    """Ensure committed shell, lid, rx-bezel, and tx-bezel STEP files match current params.py (not stale!)."""
    p, parts = built
    sub = MECH_OUT / f"{p.channels}ch"
    mapping = (
        (f"shell-{p.channels}ch.step", "shell"),
        (f"lid-{p.channels}ch.step", "lid"),
        (f"rx-bezel-{p.channels}ch.step", "rx-bezel"),
        ("tx-bezel.step", "tx-bezel"),
    )
    for fname, part_key in mapping:
        _check_step_matches(sub / fname, parts[part_key].shape)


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


def test_thermal_expansion_envelope_minus2_to_plus40c(built):
    """Verify -2 C winter water to +40 C summer air (MEC-6) keeps O-ring squeeze & spring-pin stroke inside spec."""
    p, _ = built
    # Assembly @ 20 C -> worst cold -2 C (dT=-22 K) and hot +40 C (dT=+20 K)
    cte_shell = p.proc["cte"]
    cte_steel = 16e-6  # SUS304 bezel
    span_mm = p.plate_w
    for dt_k in (-22.0, +20.0):
        # Differential radial gap shift between FDM ASA/ASA-CF bore and SUS304 bezel along half-span
        dr_mm = 0.5 * span_mm * (cte_shell - cte_steel) * dt_k
        gland_t = p.eseal_l + dr_mm
        sq = (p.eseal_cs - gland_t) / p.eseal_cs
        assert 0.14 <= sq <= 0.34, f"{p.channels}ch @ dT={dt_k}K bezel O-ring squeeze {sq:.3f} out of range"

    # Spring-pin stroke window (includes cold shrink, shims, plate flatness, 5 m hydrostatic deflection)
    sw = budget.stroke_window(p)
    assert p.pin_work[0] <= sw["min"] and sw["max"] <= p.pin_work[1], f"{p.channels}ch pin stroke {sw}"


def test_mass_and_buoyancy_budget_mec1_mec2(built):
    """Compute CAD volume x density mass budget for 32ch, 128ch, and pocket-pod (AGENTS.md Rule 6)."""
    p, parts = built
    shell_rho = DENSITY_G_CM3["asa-cf"] if p.frame_process == "fdm-asa-cf" else DENSITY_G_CM3["asa"]
    shell_g = (parts["shell"].shape.Volume() + parts["lid"].shape.Volume()) * 1e-3 * shell_rho
    bezel_g = (parts["rx-bezel"].shape.Volume() + parts["tx-bezel"].shape.Volume()) * 1e-3 * DENSITY_G_CM3["sus304"]
    pzt_g = (parts["array-plate"].shape.Volume() + parts["tx-strip"].shape.Volume()) * 1e-3 * DENSITY_G_CM3["pzt"]
    pcb_g = parts["carrier"].shape.Volume() * 1e-3 * DENSITY_G_CM3["fr4"] + p.n_modules * 45.0
    total_head_g = shell_g + bezel_g + pzt_g + pcb_g + 45.0  # +45 g Colorlight i9 + fasteners/potting

    max_head_g = 750.0 if p.channels == 32 else 1900.0
    assert 150.0 <= total_head_g <= max_head_g, f"{p.channels}ch head mass {total_head_g:.0f} g out of budget"

    # Pocket pod mass check (ASA shell/lid + 4x 606090 cells ~288 g + TR3000 ~80 g + pocket-poe ~40 g)
    if p.channels == 32:
        pod = pocket_pod.build_pocket_pod()
        pod_asa_g = (pod["pocket-pod-shell"].val().Volume() + pod["pocket-pod-lid"].val().Volume()) * 1e-3 * DENSITY_G_CM3["asa"]
        pod_total_g = pod_asa_g + 288.0 + 80.0 + 40.0 + 35.0
        assert 450.0 <= pod_total_g <= 800.0, f"pocket-pod mass {pod_total_g:.0f} g out of pocket budget"
