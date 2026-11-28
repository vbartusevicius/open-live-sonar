"""4-orientation per-pad passive modeling, shared-parent pin attraction, and zero-courtyard 180-deg uncrossing."""

import math
from ortools.sat.python import cp_model

from .footprints import PARTS

# Symmetric non-polarized 2-pin passives safe to rotate 0/90/180/270 deg (excludes diodes, LEDs, TVS, polarized caps)
SYMMETRIC_2PIN_KINDS = {
    "r0402", "c0402", "r0603", "c0603", "r0805", "c0805", "r1206", "c1206", "c1812", "ptc_1812", "ind_4x4", "ind_6x6_hv",
}


def is_symmetric_2pin(ref: str, kind: str) -> bool:
    return kind in SYMMETRIC_2PIN_KINDS and not ref.startswith(("D", "LED"))


def pad_offset(kind: str, rot: int, side: str, pin: str) -> tuple:
    """Exact (dx, dy) mm offset from footprint center matching kicad_board.py (SetOrientationDegrees then Flip)."""
    for p, px, py, *_ in PARTS[kind]["pads"]:
        if p == pin:
            a = math.radians(rot)
            rx = px * math.cos(a) + py * math.sin(a)
            ry = -px * math.sin(a) + py * math.cos(a)
            return (-rx if side == "B" else rx, ry)
    return (0.0, 0.0)


def pad_xy(kind: str, cx: float, cy: float, rot: int, side: str, pin: str) -> tuple:
    dx, dy = pad_offset(kind, rot, side, pin)
    return (cx + dx, cy + dy)


def _segs_intersect(a: tuple, b: tuple, c: tuple, d: tuple) -> bool:
    """True if open segments (a->b) and (c->d) strictly cross (detects 180-deg upside-down wrap-around)."""
    def ccw(p, q, r):
        return (r[1] - p[1]) * (q[0] - p[0]) - (q[1] - p[1]) * (r[0] - p[0])
    d1, d2 = ccw(a, b, c), ccw(a, b, d)
    d3, d4 = ccw(c, d, a), ccw(c, d, b)
    return ((d1 > 1e-6 and d2 < -1e-6) or (d1 < -1e-6 and d2 > 1e-6)) and (
        (d3 > 1e-6 and d4 < -1e-6) or (d3 < -1e-6 and d4 > 1e-6)
    )


def _part_pad_nets(c, ref: str) -> dict:
    return {pin: net for net, pins in c.nets.items() for r, pin in pins if r == ref}


def shared_parent_targets(c, placed: dict, ref: str, side: str | None = None,
                          ref_xy: tuple | None = None) -> tuple | None:
    """If passive `ref` bridges 2 nets both present on a single placed parent footprint, return (parent, t1, t2)."""
    pmap = _part_pad_nets(c, ref)
    n1, n2 = pmap.get("1"), pmap.get("2")
    if not n1 or not n2 or n1 == n2:
        return None
    p1_by_r, p2_by_r = {}, {}
    for r, pin in c.nets.get(n1, ()):
        if r != ref and r in placed:
            cx, cy, rot, s = placed[r]
            p1_by_r.setdefault(r, []).append(pad_xy(c.parts[r].kind, cx, cy, rot, s, pin))
    for r, pin in c.nets.get(n2, ()):
        if r != ref and r in placed:
            cx, cy, rot, s = placed[r]
            p2_by_r.setdefault(r, []).append(pad_xy(c.parts[r].kind, cx, cy, rot, s, pin))

    shared = set(p1_by_r) & set(p2_by_r)
    if not shared:
        return None
    best = None
    for parent in sorted(shared):
        # Prefer active/multi-pin ICs & connectors over other 2-pin passives when both nets appear on an IC
        p_kind = c.parts[parent].kind
        p_is_passive = is_symmetric_2pin(parent, p_kind)
        same_side = (side is None) or (placed[parent][3] == side)
        for q1 in p1_by_r[parent]:
            for q2 in p2_by_r[parent]:
                pair_d = math.hypot(q1[0] - q2[0], q1[1] - q2[1])
                prox = (math.hypot((q1[0] + q2[0]) / 2 - ref_xy[0], (q1[1] + q2[1]) / 2 - ref_xy[1])
                        if ref_xy is not None else 0.0)
                key = (1 if p_is_passive else 0, 0 if same_side else 1, round(prox, 3), round(pair_d, 3), parent)
                if best is None or key < best[0]:
                    best = (key, parent, q1, q2)
    return (best[1], best[2], best[3]) if best else None


def add_4orient_passive_vars(model: cp_model.CpModel, ref: str, kind: str, side: str,
                             vcx2, vcy2, scale: int, max_x2: int, max_y2: int, is_vert):
    """Add exact 4-orientation (0/90/180/270) per-pad CP-SAT coordinates (p1x2, p1y2, p2x2, p2y2, is_flip)."""
    is_flip = model.new_bool_var(f"{ref}_f")
    p1x2 = model.new_int_var(-max_x2, 2 * max_x2, f"{ref}_p1x2")
    p1y2 = model.new_int_var(-max_y2, 2 * max_y2, f"{ref}_p1y2")
    p2x2 = model.new_int_var(-max_x2, 2 * max_x2, f"{ref}_p2x2")
    p2y2 = model.new_int_var(-max_y2, 2 * max_y2, f"{ref}_p2y2")
    for rot, cond in (
        (0, (~is_vert, ~is_flip)),
        (90, (is_vert, ~is_flip)),
        (180, (~is_vert, is_flip)),
        (270, (is_vert, is_flip)),
    ):
        dx1, dy1 = pad_offset(kind, rot, side, "1")
        dx2, dy2 = pad_offset(kind, rot, side, "2")
        o1x, o1y = int(round(2 * scale * dx1)), int(round(2 * scale * dy1))
        o2x, o2y = int(round(2 * scale * dx2)), int(round(2 * scale * dy2))
        model.add(p1x2 == vcx2 + o1x).only_enforce_if(cond)
        model.add(p1y2 == vcy2 + o1y).only_enforce_if(cond)
        model.add(p2x2 == vcx2 + o2x).only_enforce_if(cond)
        model.add(p2y2 == vcy2 + o2y).only_enforce_if(cond)
    return p1x2, p1y2, p2x2, p2y2, is_flip


def orientation_from_flags(is_vert_val: int, is_flip_val: int) -> int:
    return (270 if is_flip_val else 90) if is_vert_val else (180 if is_flip_val else 0)


def _nearest_net_pin(c, placed: dict, ref: str, net: str, pxy: tuple, side: str) -> tuple | None:
    best = None
    for r, pin in c.nets.get(net, ()):
        if r == ref or r not in placed:
            continue
        cx, cy, rot, s = placed[r]
        q = pad_xy(c.parts[r].kind, cx, cy, rot, s, pin)
        d = math.hypot(q[0] - pxy[0], q[1] - pxy[1])
        key = (0 if s == side else 1, d)
        if best is None or key < best[0]:
            best = (key, q)
    return best[1] if best else None


def _pair_cost(kind: str, cx: float, cy: float, rot: int, side: str, t1: tuple, t2: tuple) -> float:
    p1 = pad_xy(kind, cx, cy, rot, side, "1")
    p2 = pad_xy(kind, cx, cy, rot, side, "2")
    cross = 5.0 if _segs_intersect(p1, t1, p2, t2) else 0.0
    return math.hypot(p1[0] - t1[0], p1[1] - t1[1]) + math.hypot(p2[0] - t2[0], p2[1] - t2[1]) + cross


def _box_free(c, placed: dict, ref: str, cx: float, cy: float, rot: int, side: str,
              keep: dict | None, board_wh: tuple | None, pad_margin: float) -> bool:
    cw, ch = PARTS[c.parts[ref].kind]["court"]
    hw, hh = ((ch, cw) if rot in (90, 270) else (cw, ch))
    x0, y0, x1, y1 = cx - hw / 2 - pad_margin, cy - hh / 2 - pad_margin, cx + hw / 2 + pad_margin, cy + hh / 2 + pad_margin
    if board_wh is not None:
        bw, bh = board_wh
        if x0 < 0.5 or y0 < 0.5 or x1 > bw - 0.5 or y1 > bh - 0.5:
            return False
    if keep:
        for kr in keep.get(side, ()):
            if x0 < kr.x1 and kr.x0 < x1 and y0 < kr.y1 and kr.y0 < y1:
                return False
    for oref, (ox, oy, orot, oside) in placed.items():
        if oref == ref or (oside != side and not PARTS[c.parts[oref].kind].get("drill")):
            continue
        ocw, och = PARTS[c.parts[oref].kind]["court"]
        ohw, ohh = ((och, ocw) if orot in (90, 270) else (ocw, och))
        if x0 < ox + ohw / 2 + 0.15 and ox - ohw / 2 - 0.15 < x1 and y0 < oy + ohh / 2 + 0.15 and oy - ohh / 2 - 0.15 < y1:
            return False
    return True


def uncross_passives(c, placed: dict, keep: dict | None = None, board_wh: tuple | None = None,
                     locked: set | None = None, pad_margin: float = 0.20) -> int:
    """Zero-courtyard post-placement 180-deg uncrossing & shared-parent pin-pair midpoint alignment."""
    locked = locked or set()
    flips = 0
    for ref, (cx, cy, rot, side) in list(placed.items()):
        pt = c.parts[ref]
        if pt.fixed or ref in locked or not is_symmetric_2pin(ref, pt.kind):
            continue
        pmap = _part_pad_nets(c, ref)
        n1, n2 = pmap.get("1"), pmap.get("2")
        if not n1 or not n2 or n1 == n2:
            continue
        sh = shared_parent_targets(c, placed, ref, side=side, ref_xy=(cx, cy))
        if sh is not None:
            _, t1, t2 = sh
            pair_d = math.hypot(t1[0] - t2[0], t1[1] - t2[1])
            # Center passive along the shared-parent pin-pair midpoint (along the pair axis) when clash-free!
            if 0.1 <= pair_d <= 4.0:
                mx, my = (t1[0] + t2[0]) / 2.0, (t1[1] + t2[1]) / 2.0
                if abs(t1[0] - t2[0]) >= abs(t1[1] - t2[1]):
                    cand_x, cand_y = mx, cy
                else:
                    cand_x, cand_y = cx, my
                if math.hypot(cand_x - cx, cand_y - cy) > 0.05 and _box_free(
                    c, placed, ref, cand_x, cand_y, rot, side, keep, board_wh, pad_margin
                ):
                    cx, cy = round(cand_x, 3), round(cand_y, 3)
        else:
            p1 = pad_xy(pt.kind, cx, cy, rot, side, "1")
            p2 = pad_xy(pt.kind, cx, cy, rot, side, "2")
            t1 = _nearest_net_pin(c, placed, ref, n1, p1, side)
            t2 = _nearest_net_pin(c, placed, ref, n2, p2, side)
            if t1 is None or t2 is None:
                continue

        rot_alt = (rot + 180) % 360
        c_cur = _pair_cost(pt.kind, cx, cy, rot, side, t1, t2)
        c_alt = _pair_cost(pt.kind, cx, cy, rot_alt, side, t1, t2)
        if c_alt + 1e-4 < c_cur:
            rot = rot_alt
            flips += 1
        placed[ref] = (cx, cy, rot, side)
    return flips
