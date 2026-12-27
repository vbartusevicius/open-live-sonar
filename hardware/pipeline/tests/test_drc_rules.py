"""HV clearance rules of mimo-tx-4ch: values, generator parity, and planted violations KiCad must flag."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pcbnew
import pytest

ROOT = Path(__file__).resolve().parents[3]
TX = ROOT / "build" / "pcb" / "mimo-4x64" / "mimo-tx-4ch"
RULE = re.compile(r"\(rule (\w+)\s*\(constraint clearance \(min ([\d.]+)mm\)\)")
FLOORS = {"hv_dom_p": 0.2, "hv_dom_n": 0.2, "hv_term": 0.45, "hv_lv": 1.0, "hv_board": 1.25}


def _rules(text: str) -> dict[str, float]:
    return {n: float(v) for n, v in RULE.findall(text)}


def _clearance_errors(tmp_path: Path, plant=None) -> list[str]:
    for ext in ("kicad_pcb", "kicad_pro", "kicad_dru"):
        shutil.copy(TX / f"mimo-tx-4ch-routed.{ext}", tmp_path / f"t.{ext}")
    pcb, rep = tmp_path / "t.kicad_pcb", tmp_path / "drc.json"
    if plant:
        board = pcbnew.LoadBoard(str(pcb))
        plant(board)
        text = (tmp_path / "t.kicad_pro").read_text()
        board.Save(str(pcb))
        (tmp_path / "t.kicad_pro").write_text(text)
    subprocess.run(["kicad-cli", "pcb", "drc", "--severity-error", "--format", "json", "-o", str(rep), str(pcb)],
                   check=True, capture_output=True)
    return [v["description"] for v in json.loads(rep.read_text())["violations"] if v["type"] == "clearance"]


@pytest.mark.parametrize("name", ["mimo-tx-4ch.kicad_dru", "mimo-tx-4ch-routed.kicad_dru"])
def test_hv_rule_values_not_weakened(name):
    rules = _rules((TX / name).read_text())
    assert rules.keys() == FLOORS.keys()
    assert all(rules[n] >= floor for n, floor in FLOORS.items()), rules
    assert list(rules)[-1] == "hv_board", "last match wins: a rule after hv_board would relax the 1.25 mm limit"


def test_generator_matches_board_rules():
    src = (ROOT / "hardware" / "pipeline" / "fls_pcb" / "kicad_board.py").read_text()
    generated = _rules(re.sub(r'\\n"\s*f?"', "\n", src))
    assert generated == _rules((TX / "mimo-tx-4ch-routed.kicad_dru").read_text())


def test_routed_board_has_no_clearance_errors(tmp_path):
    assert _clearance_errors(tmp_path) == []


def _plant_pad(board):
    pads = {p.GetNumber(): p for p in board.FindFootprintByReference("R_OVP1").Pads()}
    a, b = pads["1"], pads["2"]
    assert "HV_POS" in (a.GetNetname(), b.GetNetname())
    d = b.GetPosition() - a.GetPosition()
    along_x = abs(d.x) > abs(d.y)
    ba, bb = a.GetBoundingBox(), b.GetBoundingBox()
    pitch = ((ba.GetWidth() + bb.GetWidth()) if along_x else (ba.GetHeight() + bb.GetHeight())) // 2 + pcbnew.FromMM(0.3)
    step = pcbnew.VECTOR2I(pitch if d.x > 0 else -pitch, 0) if along_x else pcbnew.VECTOR2I(0, pitch if d.y > 0 else -pitch)
    b.SetPosition(a.GetPosition() + step)


def _plant_track(board):
    hv = next(t for t in board.GetTracks() if t.GetNetname() == "HV_POS" and t.GetClass() == "PCB_TRACK"
              and t.GetLength() > pcbnew.FromMM(2) and (t.GetStart().x == t.GetEnd().x or t.GetStart().y == t.GetEnd().y))
    off = hv.GetWidth() // 2 + pcbnew.FromMM(0.1 + 1.1)
    shift = pcbnew.VECTOR2I(off, 0) if hv.GetStart().x == hv.GetEnd().x else pcbnew.VECTOR2I(0, off)
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(hv.GetStart() + shift)
    t.SetEnd(hv.GetEnd() + shift)
    t.SetWidth(pcbnew.FromMM(0.2))
    t.SetLayer(hv.GetLayer())
    t.SetNet(board.FindNet("GND"))
    board.Add(t)


@pytest.mark.parametrize("plant,rule,gap", [(_plant_pad, "hv_term", 0.3), (_plant_track, "hv_board", 1.1)])
def test_planted_hv_violation_is_caught(tmp_path, plant, rule, gap):
    hits = [d for d in _clearance_errors(tmp_path, plant) if f"'{rule}'" in d]
    assert any(abs(float(re.search(r"actual ([\d.]+)", d).group(1)) - gap) < 0.02 for d in hits), hits


def test_mimo_tx_4ch_pad_local_clearance_pads_keep_0p45mm_gap():
    """The Q_TC0-4 (TC6320) pads carry a 0.2 mm pad-local clearance override that bypasses the hv_term DRC rule.
    Measure the real pad-to-pad gap (GetEffectiveShape + Collide) between pads on different nets for every
    footprint whose pads have a local-clearance override, and assert the minimum is >= 0.45 mm and that at
    least 5 such footprints (Q_TC0-4) were found. Expected minimum is about 0.67 mm (DS20005697A pin pitch)."""
    board = pcbnew.LoadBoard(str(TX / "mimo-tx-4ch-routed.kicad_pcb"))
    layer = pcbnew.F_Cu

    def _gap_mm(shape_a, shape_b) -> float:
        # Smallest clearance (nm) at which the two shapes collide == the real pad-to-pad gap.
        lo, hi = 0, pcbnew.FromMM(5.0)
        for _ in range(50):
            mid = (lo + hi) // 2
            if shape_a.Collide(shape_b, mid):
                hi = mid
            else:
                lo = mid
        return pcbnew.ToMM(hi)

    fps_with_override = []
    for fp in board.GetFootprints():
        pads = list(fp.Pads())
        if not pads:
            continue
        if not any((p.GetLocalClearance() or 0) > 0 for p in pads):
            continue
        fps_with_override.append(fp)

    assert len(fps_with_override) >= 5, (
        f"expected >= 5 footprints with pad-local clearance override (Q_TC0-4), found {len(fps_with_override)}"
    )

    min_gap = 1e9
    min_pair = None
    for fp in fps_with_override:
        pads = list(fp.Pads())
        shapes = [(p, p.GetEffectiveShape(layer)) for p in pads]
        for i, (pa, sa) in enumerate(shapes):
            for pb, sb in shapes[i + 1:]:
                if pa.GetNetname() == pb.GetNetname() or not pa.GetNetname() or not pb.GetNetname():
                    continue
                gap = _gap_mm(sa, sb)
                if gap < min_gap:
                    min_gap, min_pair = gap, (fp.GetReference(), pa.GetNumber(), pb.GetNumber())
    assert min_gap >= 0.45 - 1e-3, (
        f"pad-local-clearance pad gap {min_gap:.3f} mm < 0.45 mm on {min_pair[0]} pads {min_pair[1]}-{min_pair[2]}"
    )
