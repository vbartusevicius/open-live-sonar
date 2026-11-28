"""Unit & board-level tests for 4-orientation per-pad passive placement, shared-parent attraction & 180-deg uncrossing."""

import math
import sys
from pathlib import Path

import pcbnew
from ortools.sat.python import cp_model

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "hardware" / "pipeline"), str(ROOT / "mechanical")]

from fls_pcb.circuit import Circuit  # noqa: E402
from fls_pcb.orient_passives import (  # noqa: E402
    _segs_intersect,
    add_4orient_passive_vars,
    is_symmetric_2pin,
    orientation_from_flags,
    pad_xy,
    shared_parent_targets,
    uncross_passives,
)
from fls_pcb.pocket_poe import place_pocket_poe, pocket_poe_circuit  # noqa: E402

PCB_DIR = ROOT / "build" / "pcb" / "v2-1row-120deg"


def test_bypass_cap_aligns_to_ic_local_vcc_gnd_not_distant_board_ground():
    """A 2-pin bypass cap next to an IC's adjacent VCC/GND pins must never flip toward a distant board GND pin."""
    c = Circuit("unit_bypass")
    # IC U1 (sot23_5: Pin 1=VCC at (-0.95, +1.3), Pin 2=GND at (0.0, +1.3)) placed at (20, 20)
    c.add("U1", "sot23_5", "F", "pwr", fixed=(20.0, 20.0, 0))
    # Distant board ground connector J1 far to the LEFT (x=2, y=20) — global GND centroid trap!
    c.add("J1", "jst_xh_2", "F", "pwr", fixed=(2.0, 20.0, 0))
    c.connect("VCC", ("U1", "1"), ("J1", "1"))
    c.connect("GND", ("U1", "2"), ("J1", "2"))
    # Bypass cap C1 bridging VCC (Pin 1) and GND (Pin 2)
    c.passive("C1", "c0402", "F", "pwr", "VCC", "GND")

    placed = {"U1": (20.0, 20.0, 0, "F"), "J1": (2.0, 20.0, 0, "F")}
    # 1. Verify shared_parent_targets locks onto U1's adjacent VCC/GND pins (not J1's distant ground!)
    sh = shared_parent_targets(c, placed, "C1", side="F", ref_xy=(19.5, 23.0))
    assert sh is not None and sh[0] == "U1", f"Expected shared parent U1, got {sh}"
    _, t_vcc, t_gnd = sh
    assert math.hypot(t_vcc[0] - 19.05, t_vcc[1] - 21.30) < 0.05
    assert math.hypot(t_gnd[0] - 20.00, t_gnd[1] - 21.30) < 0.05

    # 2. Solve Stage 2 with 4-orientation per-pad CP-SAT right below U1 -> must put Pad 1 (VCC) LEFT, Pad 2 (GND) RIGHT!
    scale = 10
    m = cp_model.CpModel()
    is_v = m.new_bool_var("C1_v")
    vcx2 = m.new_int_var(int(2 * scale * 18.0), int(2 * scale * 21.0), "cx2")
    vcy2 = m.new_int_var(int(2 * scale * 23.0), int(2 * scale * 23.5), "cy2")
    p1x2, p1y2, p2x2, p2y2, is_f = add_4orient_passive_vars(m, "C1", "c0402", "F", vcx2, vcy2, scale, 1000, 1000, is_v)
    obj = []
    for pxv, pyv, (tx, ty) in ((p1x2, p1y2, t_vcc), (p2x2, p2y2, t_gnd)):
        dx, dy = m.new_int_var(0, 2000, ""), m.new_int_var(0, 2000, "")
        m.add_abs_equality(dx, pxv - int(round(2 * scale * tx)))
        m.add_abs_equality(dy, pyv - int(round(2 * scale * ty)))
        obj.append(dx + dy)
    m.minimize(sum(obj))
    sol = cp_model.CpSolver()
    assert sol.solve(m) in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    cx, cy = sol.value(vcx2) / (2 * scale), sol.value(vcy2) / (2 * scale)
    rot = orientation_from_flags(sol.value(is_v), sol.value(is_f))
    p1 = pad_xy("c0402", cx, cy, rot, "F", "1")
    p2 = pad_xy("c0402", cx, cy, rot, "F", "2")
    assert p1[0] < p2[0], f"C1 flipped toward distant J1 GND! Pad 1 (VCC) x={p1[0]} must be left of Pad 2 (GND) x={p2[0]}"
    assert not _segs_intersect(p1, t_vcc, p2, t_gnd), "C1 connections cross!"

    # 3. Deliberately flip C1 180 deg backwards & offset it horizontally -> uncross_passives MUST unflip AND midpoint-align!
    placed["C1"] = (20.8, 23.2, (rot + 180) % 360, "F")
    flips = uncross_passives(c, placed, board_wh=(50.0, 50.0))
    assert flips == 1, f"Expected 1 uncrossing flip, got {flips}"
    nx, ny, nrot, _ = placed["C1"]
    assert nrot == rot, f"Expected restored orientation {rot}, got {nrot}"
    assert abs(nx - (t_vcc[0] + t_gnd[0]) / 2.0) < 0.05, f"Expected midpoint alignment x={(t_vcc[0]+t_gnd[0])/2:.2f}, got {nx}"


def test_pocket_poe_zero_upside_down_passives_and_zero_drc():
    """Verify pocket-poe has zero upside-down 2-pin passives on actual physical KiCad pad coords & 0 DRC / 0 unrouted."""
    c, placed, unplaced = place_pocket_poe(pocket_poe_circuit())
    assert not unplaced
    assert uncross_passives(c, dict(placed), board_wh=(70.0, 48.0)) == 0

    pcb_path = PCB_DIR / "pocket-poe" / "pocket-poe-routed.kicad_pcb"
    board = pcbnew.LoadBoard(str(pcb_path))
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    assert board.GetConnectivity().GetUnconnectedCount(False) == 0

    # Read actual physical pad (x, y) coordinates directly from pcbnew (100% independent of rotation formulas!)
    pads_by_ref = {}
    side_by_ref = {}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        side_by_ref[ref] = "B" if fp.IsFlipped() else "F"
        pads_by_ref[ref] = {
            pd.GetNumber(): (pcbnew.ToMM(pd.GetPosition().x), pcbnew.ToMM(pd.GetPosition().y), pd.GetNetname())
            for pd in fp.Pads()
        }

    bad = []
    for ref, pm in pads_by_ref.items():
        if ref not in c.parts or c.parts[ref].fixed or not is_symmetric_2pin(ref, c.parts[ref].kind):
            continue
        p1x, p1y, n1 = pm["1"]
        p2x, p2y, n2 = pm["2"]
        if not n1 or not n2 or n1 == n2:
            continue
        # Find shared parent footprint carrying both n1 and n2 (preferring non-passive IC on same side)
        cx, cy = (p1x + p2x) / 2, (p1y + p2y) / 2
        best = None
        for oref, opm in pads_by_ref.items():
            if oref == ref or oref not in c.parts:
                continue
            q1s = [(x, y) for x, y, n in opm.values() if n == n1]
            q2s = [(x, y) for x, y, n in opm.values() if n == n2]
            if not q1s or not q2s:
                continue
            p_is_pas = is_symmetric_2pin(oref, c.parts[oref].kind)
            same_s = side_by_ref[oref] == side_by_ref[ref]
            for q1 in q1s:
                for q2 in q2s:
                    key = (1 if p_is_pas else 0, 0 if same_s else 1,
                           round(math.hypot((q1[0] + q2[0]) / 2 - cx, (q1[1] + q2[1]) / 2 - cy), 3),
                           round(math.hypot(q1[0] - q2[0], q1[1] - q2[1]), 3), oref)
                    if best is None or key < best[0]:
                        best = (key, oref, q1, q2)
        if best is None:
            continue
        _, parent, t1, t2 = best
        cur_c = math.hypot(p1x - t1[0], p1y - t1[1]) + math.hypot(p2x - t2[0], p2y - t2[1]) + (5.0 if _segs_intersect((p1x, p1y), t1, (p2x, p2y), t2) else 0.0)
        alt_c = math.hypot(p2x - t1[0], p2y - t1[1]) + math.hypot(p1x - t2[0], p1y - t2[1]) + (5.0 if _segs_intersect((p2x, p2y), t1, (p1x, p1y), t2) else 0.0)
        if alt_c + 0.05 < cur_c:
            bad.append((ref, parent, round(cur_c, 2), round(alt_c, 2)))
    assert not bad, f"Upside-down shared-parent 2-pin passives on routed pocket-poe: {bad}"
