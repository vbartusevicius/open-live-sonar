"""CadQuery geometry, seal, clearance & STEP export checks for 4x64 FDM-MIMO Hybrid Enclosure (ADR-0039)."""

from __future__ import annotations

from pathlib import Path

from fls_mech import mimo_4x64 as m


def test_mimo_4x64_shell_lid_datum_valid_solids_and_seal_squeeze():
    shell = m.build_shell()
    lid = m.build_al_lid()
    datum = m.build_datum_plate()
    assert shell.val().isValid() and shell.val().Volume() > 80_000.0
    assert lid.val().isValid() and lid.val().Volume() > 40_000.0
    assert datum.val().isValid() and datum.val().Volume() > 12_000.0

    # Axial 2.50 mm O-ring squeeze must lie in 15..30 % (IP68 5-10 m face seal)
    squeeze = (m.ORING_CS - m.ORING_DEPTH) / m.ORING_CS
    assert 0.15 <= squeeze <= 0.30, f"O-ring squeeze {squeeze:.2%} out of [15%, 30%]"


def test_mimo_4x64_internal_pcbs_clear_shell_and_lid():
    shell = m.build_shell().val()
    lid = m.build_al_lid().val()
    dummies = m.build_dummies()
    for name in ("mimo_rx_32_l", "mimo_rx_32_r", "mimo_tx_4ch", "mimo_carrier", "colorlight_i9"):
        solid = dummies[name].val()
        assert solid.intersect(shell).Volume() < 1e-3, f"{name} collides with ASA shell"
        assert solid.intersect(lid).Volume() < 1e-3, f"{name} collides with CNC Al lid"


def test_mimo_4x64_step_and_bom_export(tmp_path: Path):
    files = m.export_mimo_4x64(tmp_path)
    names = {f.name for f in files}
    for req in ("shell-mimo-4x64.step", "lid-al-mimo-4x64.step", "datum-plate-mimo-4x64.step",
                "exploded-mimo-4x64.step", "exploded-mimo-4x64.svg", "mechanical_bom.csv"):
        assert req in names, f"Missing exported file {req}"
    for f in files:
        assert f.stat().st_size > 100
