"""Symmetric two-stage OR-Tools CP-SAT 2D-no-overlap placement for rx-front-32."""

import math
import os

from ortools.sat.python import cp_model

from .footprints import PARTS
from .orient_passives import (
    add_4orient_passive_vars, is_symmetric_2pin, orientation_from_flags,
    shared_parent_targets, uncross_passives,
)

SCALE = 10
PLANE_NETS = {"GND", "+5VA", "VCM", "+3V3"}


def _u(mm: float) -> int:
    return int(round(mm * SCALE))


def _pad_offset(kind: str, rot: int, side: str, pin: str) -> tuple:
    px, py = next((p[1], p[2]) for p in PARTS[kind]["pads"] if p[0] == pin)
    th = math.radians(rot)
    rx = px * math.cos(th) + py * math.sin(th)
    ry = -px * math.sin(th) + py * math.cos(th)
    return (-rx if side == "B" else rx), ry


def _fixed_box(model: cp_model.CpModel, ix: list, iy: list, x0: float, y0: float, x1: float, y1: float, tag: str) -> None:
    ix0, iy0, ix1, iy1 = _u(x0), _u(y0), _u(x1), _u(y1)
    if ix1 > ix0 and iy1 > iy0:
        ix.append(model.new_fixed_size_interval_var(ix0, ix1 - ix0, f"{tag}_x"))
        iy.append(model.new_fixed_size_interval_var(iy0, iy1 - iy0, f"{tag}_y"))


def _pair_of_ref(ref: str) -> int:
    num = int("".join(c for c in ref if c.isdigit()))
    if ref.startswith("U20"):
        return num - 200
    if ref.startswith("U25"):
        return num - 250
    if ref.startswith("D"):
        return num // 2
    if ref.startswith("C9"):
        return (num - 950) // 2
    for base in (1750, 1700, 1650, 1600, 1540, 1500, 1450, 1400, 1300, 1200, 1100, 1000):
        if num >= base:
            return (num - base) // 2
    raise ValueError(f"unexpected rx-front-32 ref {ref}")


def _non_overlapping_rects(rects: list, w: float, h: float) -> list:
    clipped = []
    for r in rects:
        x0, y0, x1, y1 = max(0.0, r.x0), max(0.0, r.y0), min(w, r.x1), min(h, r.y1)
        if x1 > x0 and y1 > y0:
            clipped.append((x0, y0, x1, y1))
    out = []
    for i, (x0, y0, x1, y1) in enumerate(clipped):
        if any(i != j and ox0 <= x0 and x1 <= ox1 and oy0 <= y0 and y1 <= oy1
               and ((ox0, oy0, ox1, oy1) != (x0, y0, x1, y1) or j < i)
               for j, (ox0, oy0, ox1, oy1) in enumerate(clipped)):
            continue
        out.append((x0, y0, x1, y1))
    return out


def _solve_ics(fc, keep: dict, w: float, h: float, b2b_xy: tuple) -> dict:
    model = cp_model.CpModel()
    fx, fy, bx, by, cx_int, cy_int = [], [], [], [], [], []
    bx0, yc = b2b_xy

    for idx, (x0, y0, x1, y1) in enumerate(_non_overlapping_rects(keep["F"], w, h)):
        _fixed_box(model, fx, fy, x0, y0, x1, y1, f"kof_{idx}")
    for idx, (x0, y0, x1, y1) in enumerate(_non_overlapping_rects(keep["B"], w, h)):
        _fixed_box(model, bx, by, x0, y0, x1, y1, f"kob_{idx}")

    _fixed_box(model, fx, fy, 17.8, 1.3, 29.5, 3.1, "title_f")
    # Protect J2 + GND stitching via rows (dy=2.3..2.9 mm) and B_SilkS labels on B.Cu.
    _fixed_box(model, bx, by, bx0 - 11.35, yc - 3.8, bx0 + 11.35, yc + 3.8, "J2_b")
    _fixed_box(model, cx_int, cy_int, bx0 - 10.85, yc - 3.2, bx0 + 10.85, yc + 3.2, "J2_cf")
    # Protect pogo row on F.Cu (y = yc ± 1.2 mm).
    _fixed_box(model, fx, fy, 0.0, yc - 1.2, w, yc + 1.2, "pogo_row")

    placed = {"J2": (bx0, yc, 0, "B")}
    pogo_x = {}
    for ref, pt in fc.parts.items():
        if pt.fixed and ref != "J2":
            px, py = pt.fixed
            placed[ref] = (px, py, 0, "F")
            if ref.startswith("JG"):
                _fixed_box(model, fx, fy, px - 1.1, py - 1.1, px + 1.1, py + 1.1, f"jg_{ref}")
            elif ref.endswith("A"):
                ch = int(ref[1:-1]) - 1
                pogo_x[ch] = px

    # Match both LNA (F) and Stage-2 MFB (B) halves to J2's top/bottom pin rows ((pair // 2) % 2 == 0)
    # so zero LO{ch} or MX{ch} nets ever cross y = yc, and enforce exact (w - x, h - y) inversion symmetry!
    top_pairs = [pair for pair in range(16) if (pair // 2) % 2 == 0]
    ic_vars = {}
    lna_xs, bpf_xs = [], []

    def add_ic_pair(top_ref, bot_ref, side, top_rot, bot_rot, w_res, h_res, w_cf, h_cf, x_lo, x_hi, y_lo, y_hi):
        iw, ih, cw, ch = _u(w_res), _u(h_res), _u(w_cf), _u(h_cf)
        vx0 = model.new_int_var(_u(max(0.6, x_lo)), _u(min(w - 0.6, x_hi)) - iw, f"{top_ref}_x0")
        vy0 = model.new_int_var(_u(y_lo), _u(y_hi) - ih, f"{top_ref}_y0")
        vcx, vcy = model.new_int_var(0, _u(w), f"{top_ref}_cx"), model.new_int_var(0, _u(h), f"{top_ref}_cy")
        model.add(vcx == vx0 + iw // 2)
        model.add(vcy == vy0 + ih // 2)

        bcx, bcy = model.new_int_var(0, _u(w), f"{bot_ref}_cx"), model.new_int_var(0, _u(h), f"{bot_ref}_cy")
        model.add(bcx == _u(w) - vcx)
        model.add(bcy == _u(h) - vcy)
        bx0_v, by0_v = model.new_int_var(0, _u(w), f"{bot_ref}_x0"), model.new_int_var(0, _u(h), f"{bot_ref}_y0")
        model.add(bx0_v == bcx - iw // 2)
        model.add(by0_v == bcy - ih // 2)

        tx_l, ty_l = (fx, fy) if side == "F" else (bx, by)
        for rname, x0v, y0v, cxv, cyv, rot in ((top_ref, vx0, vy0, vcx, vcy, top_rot),
                                               (bot_ref, bx0_v, by0_v, bcx, bcy, bot_rot)):
            tx_l.append(model.new_fixed_size_interval_var(x0v, iw, f"{rname}_sx"))
            ty_l.append(model.new_fixed_size_interval_var(y0v, ih, f"{rname}_sy"))
            cfx0, cfy0 = model.new_int_var(0, _u(w), f"{rname}_cfx0"), model.new_int_var(0, _u(h), f"{rname}_cfy0")
            model.add(cfx0 == cxv - cw // 2)
            model.add(cfy0 == cyv - ch // 2)
            cx_int.append(model.new_fixed_size_interval_var(cfx0, cw, f"{rname}_cfx"))
            cy_int.append(model.new_fixed_size_interval_var(cfy0, ch, f"{rname}_cfy"))
            ic_vars[rname] = (cxv, cyv, rot, side)
        return vcx, vcy

    for pair in top_pairs:
        twin = 15 - pair
        px = (pogo_x[2 * pair] + pogo_x[2 * pair + 1]) / 2
        lx, ly = add_ic_pair(f"U{200 + pair}", f"U{200 + twin}", "F", 90, 270, 4.7, 8.3, 4.1, 7.6,
                             max(0.6, px - 10.0), min(w - 0.6, px + 10.0), 14.6, 34.5)
        bx_v, by_v = add_ic_pair(f"U{250 + pair}", f"U{250 + twin}", "B", 90, 270, 4.9, 8.5, 4.1, 7.6,
                                 max(0.6, px - 14.0), min(w - 0.6, px + 14.0), 1.5, 33.5)
        lna_xs.append((lx, ly, px, pair))
        bpf_xs.append((bx_v, by_v, lx, ly, pair))

    for i in range(len(lna_xs) - 1):
        model.add(lna_xs[i][0] + _u(4.5) <= lna_xs[i + 1][0])
        model.add(bpf_xs[i][0] + _u(4.7) <= bpf_xs[i + 1][0])

    model.add_no_overlap_2d(fx, fy)
    model.add_no_overlap_2d(bx, by)
    model.add_no_overlap_2d(cx_int, cy_int)

    obj = []

    def add_dist(x1, y1, x2, y2, weight: int) -> None:
        dx, dy = model.new_int_var(0, _u(w), ""), model.new_int_var(0, _u(h), "")
        model.add_abs_equality(dx, x1 - x2)
        model.add_abs_equality(dy, y1 - y2)
        obj.append(weight * (dx + dy))

    j2_pin_of = {net: p for net, pins in fc.nets.items() for r, p in pins if r == "J2"}
    for (lx, ly, px, pair), (bx_v, by_v, _, _, _) in zip(lna_xs, bpf_xs):
        add_dist(lx, ly, _u(px), _u(23.5), 12)
        add_dist(bx_v, by_v, lx, ly - _u(8.0), 10)
        jx, jy = _pad_offset("b2b_100_mate", 0, "B", j2_pin_of[f"MX{2 * pair}"])
        add_dist(bx_v, by_v, _u(bx0 + jx), _u(14.5), 6)

    model.minimize(sum(obj))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 15.0
    solver.parameters.random_seed = 42
    solver.parameters.num_search_workers = min(12, os.cpu_count() or 4)
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    for ref, (vcx, vcy, rot, side) in ic_vars.items():
        placed[ref] = (round(solver.value(vcx) / SCALE, 3), round(solver.value(vcy) / SCALE, 3), rot, side)
    return placed


def _solve_passives_subset(fc, keep: dict, placed_so_far: dict, refs: list, side: str,
                           w: float, h: float, y_band: tuple) -> dict:
    model = cp_model.CpModel()
    ix_list, iy_list = [], []
    by0, by1 = y_band

    for idx, (x0, y0, x1, y1) in enumerate(_non_overlapping_rects(keep[side], w, h)):
        if y1 > by0 - 1.0 and y0 < by1 + 1.0:
            _fixed_box(model, ix_list, iy_list, x0, y0, x1, y1, f"ko_{side}_{idx}")
    if side == "F" and by0 <= 3.5:
        _fixed_box(model, ix_list, iy_list, 17.8, 1.3, 29.5, 3.1, "title_f")

    ic_pad = {"b2b_100_mate": (0.5, 1.8), "vssop10": (0.35, 0.35), "pogo": (0.35, 0.35),
              "sot23_3": (0.18, 0.18), "c0402": (0.16, 0.16), "r0402": (0.15, 0.15)}
    for ref, (cx, cy, rot, s) in placed_so_far.items():
        if s != side:
            continue
        kind = fc.parts[ref].kind
        if kind.startswith("pogo") and not ref.startswith("JG"):
            continue
        cw, ch = PARTS[kind]["court"]
        px, py = ic_pad.get(kind, (0.15, 0.15))
        a, b = (ch + 2 * py, cw + 2 * px) if rot in (90, 270) else (cw + 2 * px, ch + 2 * py)
        if cy + b / 2 > by0 - 0.5 and cy - b / 2 < by1 + 0.5:
            _fixed_box(model, ix_list, iy_list, cx - a / 2, cy - b / 2, cx + a / 2, cy + b / 2, f"fix_{ref}")

    net_ic_pts = {}
    for net, pins in fc.nets.items():
        pts = [(placed_so_far[r][0] + _pad_offset(fc.parts[r].kind, placed_so_far[r][2], placed_so_far[r][3], pin)[0],
                placed_so_far[r][1] + _pad_offset(fc.parts[r].kind, placed_so_far[r][2], placed_so_far[r][3], pin)[1],
                placed_so_far[r][3] == side, r) for r, pin in pins if r in placed_so_far]
        if pts:
            net_ic_pts[net] = pts

    p_pad = {"sot23_3": (0.18, 0.18), "c0402": (0.16, 0.16), "r0402": (0.15, 0.15)}
    edge = 0.50
    p_vars, obj = {}, []

    for ref in sorted(refs):
        pt = fc.parts[ref]
        pair = _pair_of_ref(ref)
        owner_ic = f"U{200 + pair}" if side == "F" else f"U{250 + pair}"
        icx, icy, _, _ = placed_so_far[owner_ic]

        cw0, ch0 = PARTS[pt.kind]["court"]
        px, py = p_pad.get(pt.kind, (0.16, 0.16))
        w_h, h_h = _u(cw0 + 2 * px), _u(ch0 + 2 * py)
        w_v, h_v = h_h, w_h

        my_nets = [(pin, net) for net, pins in fc.nets.items() for r, pin in pins if r == ref]
        anchors = []
        for _, net in my_nets:
            if net in ("GND", "CAL"):
                continue
            # Keep 68 R R_tay (R1600..) pinned right at Stage-2 OPA2836 output (MXA*) so op-amp never sees J2 trace C!
            if ref.startswith("R16") and int(ref[1:]) < 1640 and net.startswith("MX") and not net.startswith("MXA"):
                continue
            if net in PLANE_NETS:
                if ref.startswith(("C11", "C12", "C17")):
                    for tx, ty, same_s, iref in net_ic_pts.get(net, ()):
                        if iref == owner_ic:
                            anchors.append((tx, ty, 20))
                continue
            wt = 35 if net.startswith(("MXA", "FB", "SUM", "LIN")) else 16
            for tx, ty, same_s, _ in net_ic_pts.get(net, ()):
                anchors.append((tx, ty, wt if same_s else max(6, wt - 6)))

        if not anchors:
            anchors = [(icx, icy, 15)]

        ax = sum(x * wt for x, _, wt in anchors) / sum(wt for _, _, wt in anchors)
        ay = sum(y * wt for _, y, wt in anchors) / sum(wt for _, _, wt in anchors)
        is_mxa = side == "B" and (
            (ref.startswith("R16") and int(ref[1:]) < 1640) or ref.startswith(("C145", "C146", "C147", "C148",
                                                                               "R154", "R155", "R156", "R157"))
        )
        dx_lim = 7.5 if is_mxa else 11.0
        dy_lim = 9.0 if is_mxa else 36.0
        x_lo, x_hi = max(edge, min(ax, icx) - dx_lim), min(w - edge, max(ax, icx) + dx_lim)
        y_lo, y_hi = max(edge, by0, ay - dy_lim), min(h - edge, by1, ay + dy_lim)

        is_vert = model.new_bool_var(f"{ref}_v")
        iw = model.new_int_var(min(w_h, w_v), max(w_h, w_v), f"{ref}_w")
        ih = model.new_int_var(min(h_h, h_v), max(h_h, h_v), f"{ref}_h")
        model.add(iw == w_v).only_enforce_if(is_vert)
        model.add(ih == h_v).only_enforce_if(is_vert)
        model.add(iw == w_h).only_enforce_if(~is_vert)
        model.add(ih == h_h).only_enforce_if(~is_vert)

        vx0, vy0 = model.new_int_var(_u(x_lo), _u(x_hi), f"{ref}_x0"), model.new_int_var(_u(y_lo), _u(y_hi), f"{ref}_y0")
        vx1, vy1 = model.new_int_var(_u(x_lo), _u(x_hi), f"{ref}_x1"), model.new_int_var(_u(y_lo), _u(y_hi), f"{ref}_y1")
        model.add(vx1 == vx0 + iw)
        model.add(vy1 == vy0 + ih)
        vcx2, vcy2 = model.new_int_var(0, 2 * _u(w), f"{ref}_cx2"), model.new_int_var(0, 2 * _u(h), f"{ref}_cy2")
        model.add(vcx2 == vx0 + vx1)
        model.add(vcy2 == vy0 + vy1)
        ix_list.append(model.new_interval_var(vx0, iw, vx1, f"{ref}_ix"))
        iy_list.append(model.new_interval_var(vy0, ih, vy1, f"{ref}_iy"))
        sym = is_symmetric_2pin(ref, pt.kind)
        is_flip = None
        if sym:
            p1x2, p1y2, p2x2, p2y2, is_flip = add_4orient_passive_vars(
                model, ref, pt.kind, side, vcx2, vcy2, SCALE, 2 * _u(w), 2 * _u(h), is_vert
            )
            sh = shared_parent_targets(fc, placed_so_far, ref, side=side)
            if sh is not None:
                _, t1, t2 = sh
                for pxv, pyv, (tx, ty) in ((p1x2, p1y2, t1), (p2x2, p2y2, t2)):
                    dx, dy = model.new_int_var(0, 4 * _u(w), ""), model.new_int_var(0, 4 * _u(h), "")
                    model.add_abs_equality(dx, pxv - int(round(2 * SCALE * tx)))
                    model.add_abs_equality(dy, pyv - int(round(2 * SCALE * ty)))
                    obj.append(16 * (dx + dy))
        p_vars[ref] = (vcx2, vcy2, is_vert, is_flip, my_nets, owner_ic)

        # Heavily penalize high-Z piezo/summing-node F.Cu passives crossing the steel ribs (y=14.5 / 60.5)
        # while sending VCM/+5VA decaps (C11xx/C12xx) preferentially to the outer strip when inner space fills!
        if side == "F" and (ref.startswith(("C9", "C10", "R10", "R11", "R13", "R14")) or ref.startswith("D")):
            rib_pen = model.new_int_var(0, 2 * _u(h), "")
            if by1 < h / 2:
                model.add(rib_pen >= 2 * _u(15.2) - vcy2)
            else:
                model.add(rib_pen >= vcy2 - 2 * _u(59.8))
            obj.append(120 * rib_pen)
        elif side == "F" and ref.startswith(("C11", "C12")):
            anchors = [(icx, 8.0 if by1 < h / 2 else h - 8.0, 4)] + [(x, y, 6) for x, y, _ in anchors]

        for tx, ty, wt in anchors:
            dx, dy = model.new_int_var(0, 2 * _u(w), ""), model.new_int_var(0, 2 * _u(h), "")
            model.add_abs_equality(dx, vcx2 - int(round(2 * SCALE * tx)))
            model.add_abs_equality(dy, vcy2 - int(round(2 * SCALE * ty)))
            obj.append(wt * (dx + dy))

    # Tie chained 2-passive analog nodes (IAC*, BP1_*, BP2_*) tightly together so MFB & input networks stay compact!
    for net, pins in fc.nets.items():
        if net.startswith(("IAC", "LIN", "FB", "BP1_", "BP2_", "MXA")):
            p_refs = [r for r, _ in pins if r in p_vars]
            for a_r, b_r in zip(p_refs, p_refs[1:]):
                (x1, y1, *_), (x2, y2, *_) = p_vars[a_r], p_vars[b_r]
                dx, dy = model.new_int_var(0, 2 * _u(w), ""), model.new_int_var(0, 2 * _u(h), "")
                model.add_abs_equality(dx, x1 - x2)
                model.add_abs_equality(dy, y1 - y2)
                obj.append(18 * (dx + dy))

    model.add_no_overlap_2d(ix_list, iy_list)
    model.minimize(sum(obj))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 20.0
    solver.parameters.random_seed = 42
    solver.parameters.num_search_workers = min(14, os.cpu_count() or 4)
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None

    out = {}
    for ref, (vcx2, vcy2, is_vert, is_flip, my_nets, _) in p_vars.items():
        cx, cy = solver.value(vcx2) / (2 * SCALE), solver.value(vcy2) / (2 * SCALE)
        if is_flip is not None:
            best_rot = orientation_from_flags(solver.value(is_vert), solver.value(is_flip))
        else:
            cands = (90, 270) if solver.value(is_vert) else (0, 180)
            best_rot, best_sc = cands[0], 1e9
            for rot in cands:
                sc = 0.0
                for pin, net in my_nets:
                    if net not in ("GND", "CAL") and net not in PLANE_NETS and net in net_ic_pts:
                        ox, oy = _pad_offset(fc.parts[ref].kind, rot, side, pin)
                        px, py = cx + ox, cy + oy
                        tx, ty, _, _ = min(net_ic_pts[net], key=lambda q: abs(px - q[0]) + abs(py - q[1]))
                        sc += abs(px - tx) + abs(py - ty)
                if sc < best_sc:
                    best_sc, best_rot = sc, rot
        out[ref] = (round(cx, 3), round(cy, 3), best_rot, side)
    return out


def place_front(fc, keep: dict, w: float, h: float, b2b_xy: tuple) -> tuple:
    placed = _solve_ics(fc, keep, w, h, b2b_xy)
    if placed is None:
        return fc, {}, list(fc.parts)
    by_pair_f, by_pair_b = {k: [] for k in range(16)}, {k: [] for k in range(16)}
    for ref, pt in fc.parts.items():
        if ref in placed:
            continue
        (by_pair_f if pt.side == "F" else by_pair_b)[_pair_of_ref(ref)].append(ref)

    batches = [
        ([r for p in (0, 1, 4, 5) for r in by_pair_f[p]], "F", (0.55, 36.4)),
        ([r for p in (8, 9, 12, 13) for r in by_pair_f[p]], "F", (0.55, 36.4)),
        ([r for p in (10, 11, 14, 15) for r in by_pair_f[p]], "F", (38.6, h - 0.55)),
        ([r for p in (2, 3, 6, 7) for r in by_pair_f[p]], "F", (38.6, h - 0.55)),
        ([r for p in (0, 1, 4, 5) for r in by_pair_b[p]], "B", (0.55, 36.5)),
        ([r for p in (8, 9, 12, 13) for r in by_pair_b[p]], "B", (0.55, 36.5)),
        ([r for p in (10, 11, 14, 15) for r in by_pair_b[p]], "B", (38.5, h - 0.55)),
        ([r for p in (2, 3, 6, 7) for r in by_pair_b[p]], "B", (38.5, h - 0.55)),
    ]
    for refs, side, yb in batches:
        sub = _solve_passives_subset(fc, keep, placed, refs, side, w, h, yb)
        if sub is None:
            return fc, placed, [r for r in fc.parts if r not in placed]
        placed.update(sub)
    uncross_passives(fc, placed, keep=keep, board_wh=(w, h), pad_margin=0.18)
    failed = [r for r in fc.parts if r not in placed]
    return fc, placed, failed
