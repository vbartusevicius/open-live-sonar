"""Unit tests for 4-orientation per-pad passive placement, shared-parent attraction & 180-deg uncrossing."""

import math
import sys
from pathlib import Path

from ortools.sat.python import cp_model

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "hardware" / "pipeline"), str(ROOT / "mechanical")]

from fls_pcb.circuit import Circuit  # noqa: E402
from fls_pcb.orient_passives import (  # noqa: E402
    _segs_intersect,
    add_4orient_passive_vars,
    orientation_from_flags,
    pad_xy,
    shared_parent_targets,
    uncross_passives,
)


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
