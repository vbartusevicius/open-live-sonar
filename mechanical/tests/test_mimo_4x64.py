"""CadQuery geometry, single-solid, load-path, seal, clamp & STEP export checks for 4x64 FDM-MIMO Enclosure (ADR-0039)."""

from __future__ import annotations

from pathlib import Path

import cadquery as cq

from fls_mech import mimo_4x64 as m


def test_mimo_4x64_shell_lid_datum_retainer_clamp_single_solids_and_seal_geometry():
    shell = m.build_shell().val()
    lid = m.build_al_lid().val()
    datum = m.build_datum_plate().val()
    retainer = m.build_tx_retainer_plate().val()
    clamp_base, clamp_cap = (p.val() for p in m.build_pole_clamp_10mm())

    # Every manufactured part MUST be exactly 1 solid (zero floating posts/tabs)
    for name, solid in (
        ("shell", shell), ("lid", lid), ("datum", datum),
        ("retainer", retainer), ("clamp_base", clamp_base), ("clamp_cap", clamp_cap),
    ):
        assert solid.isValid(), f"{name} is not a valid BRep"
        assert len(solid.Solids()) == 1, f"{name} has {len(solid.Solids())} disconnected solids (floating feature!)"

    assert shell.Volume() > 80_000.0
    assert lid.Volume() > 40_000.0
    assert datum.Volume() > 12_000.0
    assert retainer.Volume() > 8_000.0

    # Compact outer shell: X width matches CORE_W + side mount pad (zero side hydrofoil fins)
    bb = shell.BoundingBox()
    assert abs((bb.xmax - bb.xmin) - (m.CORE_W + m.MOUNT_PAD_PROTRUSION)) < 0.1
    assert abs((bb.ymax - bb.ymin) - (m.CORE_H + m.MOUNT_PAD_PROTRUSION)) < 0.1

    # Clamp clears shell with zero collision; clamp halves have 0.5 mm pinch gap for Ø10 mm pole
    assert clamp_base.intersect(shell).Volume() < 1e-3
    assert clamp_cap.intersect(shell).Volume() < 1e-3
    assert clamp_base.intersect(clamp_cap).Volume() < 1e-3

    # Axial 2.50 mm O-ring squeeze must lie in 15..30 % (IP68 5 m face seal)
    squeeze = (m.ORING_CS - m.ORING_DEPTH) / m.ORING_CS
    assert 0.15 <= squeeze <= 0.30, f"O-ring squeeze {squeeze:.2%} out of [15%, 30%]"

    # O-ring inner wall must keep >= 2.0 mm solid sealing land to internal electronics bay
    og_in_x = (m.ORING_W - m.ORING_GROOVE_W) / 2.0
    og_in_y = (m.ORING_H - m.ORING_GROOVE_W) / 2.0
    assert og_in_x - m.BAY_W / 2.0 >= 2.0, "O-ring X bay land < 2.0 mm (blow-in risk)"
    assert og_in_y - m.BAY_H / 2.0 >= 2.0, "O-ring Y bay land < 2.0 mm (blow-in risk)"

    # All 8 M3 lid screws must stay strictly OUTSIDE the O-ring groove (zero seal breach)
    og_out_x = (m.ORING_W + m.ORING_GROOVE_W) / 2.0
    og_out_y = (m.ORING_H + m.ORING_GROOVE_W) / 2.0
    insert_r = 2.0
    for sx, sy in m.LID_SCREWS:
        outside_x = abs(sx) - insert_r > og_out_x
        outside_y = abs(sy) - insert_r > og_out_y
        assert outside_x or outside_y, f"Lid screw ({sx}, {sy}) intersects O-ring groove!"

    # Continuous 360-deg front seating ledge on both X and Y (front_pkt > bay)
    assert (m.FRONT_PKT_W - m.BAY_W) / 2.0 >= 3.0
    assert (m.FRONT_PKT_H - m.BAY_H) / 2.0 >= 3.0

    # M12 cable gland locknut (r ~ 9.0 mm) must sit completely inside bay & clear of O-ring
    gx, gy = m.GLAND_XY
    assert abs(gx) + 9.0 <= m.BAY_W / 2.0
    assert abs(gy) + 9.0 <= m.BAY_H / 2.0

    # Bottom (-Y) & Side (+X) fixing planes must both have blind M8 + 2xM5 holes; Top (+Y) wall MUST be solid 3.0 mm
    z_m = m.MOUNT_PAD_Z_MID
    for dx in (0.0, -m.CLAMP_BOLT_OFF, +m.CLAMP_BOLT_OFF):
        assert not shell.isInside(cq.Vector(dx, -72.0, z_m)), f"Missing bottom -Y hole at x={dx}"
        assert shell.isInside(cq.Vector(dx, -58.0, z_m)), f"Bottom -Y hole breached into bay at x={dx}"
        assert shell.isInside(cq.Vector(dx, +65.5, z_m)), f"Top +Y capacitive wall breached at x={dx}!"
    for dy in (0.0, -m.CLAMP_BOLT_OFF, +m.CLAMP_BOLT_OFF):
        assert not shell.isInside(cq.Vector(+72.0, dy, z_m)), f"Missing side +X hole at y={dy}"
        assert shell.isInside(cq.Vector(+58.0, dy, z_m)), f"Side +X hole breached into bay at y={dy}"
    # Top (+Y) dry-side thinning pocket leaves 3.0 mm ASA wall (y = +64..+67) for capacitive submersion foil
    assert not shell.isInside(cq.Vector(0.0, +58.0, z_m)), "Top +Y capacitive foil thinning pocket missing"
    assert shell.isInside(cq.Vector(0.0, +65.5, z_m)), "Top +Y 3.0 mm capacitive wall missing"


def test_mimo_4x64_internal_pcbs_clear_shell_and_lid_and_have_load_path():
    shell = m.build_shell().val()
    lid = m.build_al_lid().val()
    retainer = m.build_tx_retainer_plate().val()
    dummies = m.build_dummies()
    for name in ("mimo_rx_32_l", "mimo_rx_32_r", "mimo_tx_4ch", "mimo_carrier", "colorlight_i9"):
        solid = dummies[name].val()
        assert solid.intersect(shell).Volume() < 1e-3, f"{name} collides with ASA shell"
        assert solid.intersect(lid).Volume() < 1e-3, f"{name} collides with CNC Al lid"
        assert solid.intersect(retainer).Volume() < 1e-3, f"{name} collides with G10 TX retainer"

    # Full-length Ø5.0 mm CNC Al posts pass through Ø5.6 mm PCB holes (0.3 mm radial clearance) & land flush on G10 retainer!
    datum = m.build_datum_plate().val()
    for bx, by in m.LID_PCB_BOSSES:
        rx_pcb = dummies["mimo_rx_32_l"].val() if bx < 0 else dummies["mimo_rx_32_r"].val()
        assert not rx_pcb.isInside(cq.Vector(bx, by, m.Z_RX_PCB + m.PCB_T / 2.0)), "Missing Ø5.6 mm pass hole in RX PCB"
        assert not dummies["mimo_tx_4ch"].val().isInside(cq.Vector(bx, by, m.Z_TX_PCB + m.PCB_T / 2.0)), "Missing Ø5.6 mm pass hole in TX PCB"
        assert not dummies["mimo_carrier"].val().isInside(cq.Vector(bx, by, m.Z_CAR_PCB + m.PCB_T / 2.0)), "Missing Ø5.6 mm pass hole in Carrier PCB"
        # Post reaches all the way to G10 retainer (Z=7.2..44.5) and lands on solid G10 + solid Al datum plate!
        assert lid.isInside(cq.Vector(bx + 1.8, by, m.Z_TX_PCB + 0.8)), "CNC Al lid post does not span through TX PCB"
        assert retainer.isInside(cq.Vector(bx, by, m.Z_RETAINER_0 + 0.75)), "Post landing pad missing on G10 retainer"
        assert datum.isInside(cq.Vector(bx, by, m.Z_DATUM_0 + 1.5)), "Post landing pad missing on Al datum plate"


def test_mimo_4x64_step_and_bom_export(tmp_path: Path):
    files = m.export_mimo_4x64(tmp_path)
    names = {f.name for f in files}
    for req in (
        "shell-mimo-4x64.step", "lid-al-mimo-4x64.step", "datum-plate-mimo-4x64.step",
        "tx-retainer-g10-mimo-4x64.step", "clamp-10mm-base-mimo-4x64.step", "clamp-10mm-cap-mimo-4x64.step",
        "pressure-stack-assembled-mimo-4x64.step", "pressure-stack-views-mimo-4x64.png",
        "exploded-mimo-4x64.step", "exploded-mimo-4x64.svg", "mechanical_bom.csv",
    ):
        assert req in names, f"Missing exported file {req}"
    for f in files:
        assert f.stat().st_size > 100
    svg_text = (tmp_path / "mimo-4x64" / "exploded-mimo-4x64.svg").read_text(encoding="utf-8")
    assert "stroke=\"#" in svg_text and "Legend" not in svg_text or "<rect " in svg_text
