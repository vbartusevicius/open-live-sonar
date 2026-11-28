"""Two-stage OR-Tools CP-SAT no-overlap placer for the ECP5 Carrier PCB (ADR-0037)."""

import math
import os
from ortools.sat.python import cp_model

from .carrier import CARRIER_PWR_NETS
from .footprints import PARTS
from .layout import carrier_dims, carrier_keepouts, hv_box, to_carrier
from .orient_passives import (
    add_4orient_passive_vars, is_symmetric_2pin, orientation_from_flags,
    pad_offset as _pad_offset, shared_parent_targets, uncross_passives,
)

SCALE = 10  # 0.1 mm integer grid for fast exact CP-SAT
PLANE_SET = {"GND", *CARRIER_PWR_NETS}


def _u(mm: float) -> int:
    return int(round(mm * SCALE))

def _add_disjoint_fixed(model: cp_model.CpModel, ix: list, iy: list, boxes: list, w: float, h: float, tag: str) -> None:
    clamped = [(max(0, _u(x0)), max(0, _u(y0)), min(_u(w), _u(x1)), min(_u(h), _u(y1))) for x0, y0, x1, y1 in boxes]
    clamped = [(a0, b0, a1, b1) for a0, b0, a1, b1 in clamped if a1 > a0 and b1 > b0]
    if not clamped:
        return
    xs, ys = sorted({b[0] for b in clamped} | {b[2] for b in clamped}), sorted({b[1] for b in clamped} | {b[3] for b in clamped})
    k = 0
    for ya, yb in zip(ys, ys[1:]):
        ym = (ya + yb) / 2.0
        run_x0 = None
        for xa, xb in zip(xs, xs[1:]):
            xm = (xa + xb) / 2.0
            hit = any(bx0 < xm < bx1 and by0 < ym < by1 for bx0, by0, bx1, by1 in clamped)
            if hit and run_x0 is None:
                run_x0 = xa
            elif not hit and run_x0 is not None:
                ix.append(model.new_fixed_size_interval_var(run_x0, xa - run_x0, f"{tag}_{k}_x"))
                iy.append(model.new_fixed_size_interval_var(ya, yb - ya, f"{tag}_{k}_y"))
                k, run_x0 = k + 1, None
        if run_x0 is not None:
            ix.append(model.new_fixed_size_interval_var(run_x0, xs[-1] - run_x0, f"{tag}_{k}_x"))
            iy.append(model.new_fixed_size_interval_var(ya, yb - ya, f"{tag}_{k}_y"))
            k += 1

def _solve_stage1(c, p, keep: dict, w: float, h: float) -> dict:
    """Stage 1: Place all ICs, connectors, magnetics, inductors, HV FETs/caps, and fence bridge parts."""
    model = cp_model.CpModel()
    fx, fy, bx, by, tfx, tfy, tbx, tby, cfx, cfy = [], [], [], [], [], [], [], [], [], []
    hx0, hy0, hx1, hy1 = hv_box(p)
    fence_x = hx1 + 2.1

    raw = {s: [(r.x0, r.y0, r.x1, r.y1) for r in keep[s]] for s in ("F", "B", "tall_F", "tall_B")}
    raw["cf"] = []
    raw["F"].append((w - 30.0, h - 3.2, w - 20.0, h - 1.2))
    raw["B"].append((w - 30.0, 5.0, w - 20.0, 7.0))

    placed_fixed = {}
    for k in range(p.n_modules):
        jref = f"J{k + 1}"
        jx, jy = c.parts[jref].fixed
        placed_fixed[jref] = (jx, jy, 270, "F")
        raw["F"].append((jx - 7.8, jy - 4.0, jx + 7.8, jy + 4.0))
        raw["tall_F"].append((jx - 7.4, jy - 3.6, jx + 7.4, jy + 3.6))
        raw["cf"].append((jx - 7.3, jy - 3.4, jx + 7.3, jy + 3.4))

    sx, sy = c.parts["J5"].fixed
    placed_fixed["J5"] = (sx, sy, 0, "B")
    raw["B"].append((sx - 34.8, sy - 5.2, sx + 34.8, sy + 5.4))
    raw["tall_B"].append((sx - 34.8, sy - 5.2, sx + 34.8, sy + 5.3))
    raw["cf"].append((sx - 34.8, sy - 5.1, sx + 34.8, sy + 5.2))

    for s, (lx, ly) in (("F", (fx, fy)), ("B", (bx, by)), ("tall_F", (tfx, tfy)),
                        ("tall_B", (tbx, tby)), ("cf", (cfx, cfy))):
        _add_disjoint_fixed(model, lx, ly, raw[s], w, h, f"fix_{s}")

    ic_vars = {}

    def add_var(ref, rot, x_lo, x_hi, y_lo, y_hi, pad_xy=(0.5, 0.5), cf=True):
        pt = c.parts[ref]
        cw, ch = PARTS[pt.kind]["court"]
        a0, b0 = (ch, cw) if rot in (90, 270) else (cw, ch)
        iw, ih = _u(a0 + 2 * pad_xy[0]), _u(b0 + 2 * pad_xy[1])
        x_min, x_max = _u(x_lo), _u(x_hi) - iw
        y_min, y_max = _u(y_lo), _u(y_hi) - ih
        assert x_max >= x_min and y_max >= y_min, f"infeasible bounds for {ref}: x={x_lo}..{x_hi}, y={y_lo}..{y_hi}"
        vx0, vy0 = model.new_int_var(x_min, x_max, f"{ref}_x0"), model.new_int_var(y_min, y_max, f"{ref}_y0")
        vcx, vcy = model.new_int_var(0, _u(w), f"{ref}_cx"), model.new_int_var(0, _u(h), f"{ref}_cy")
        model.add(vcx == vx0 + iw // 2); model.add(vcy == vy0 + ih // 2)
        lx, ly = (fx, fy) if pt.side == "F" else (bx, by)
        lx.append(model.new_fixed_size_interval_var(vx0, iw, f"{ref}_sx"))
        ly.append(model.new_fixed_size_interval_var(vy0, ih, f"{ref}_sy"))
        if PARTS[pt.kind].get("drill"):
            ox, oy = (bx, by) if pt.side == "F" else (fx, fy)
            pw, ph = _u(4.0 if ref == "J10" else a0 + 0.6), _u(6.6 if ref == "J10" else b0 + 0.6)
            px0, py0 = model.new_int_var(0, _u(w), f"{ref}_px0"), model.new_int_var(0, _u(h), f"{ref}_py0")
            model.add(px0 == vcx - pw // 2); model.add(py0 == vcy - ph // 2)
            ox.append(model.new_fixed_size_interval_var(px0, pw, f"{ref}_pthx"))
            oy.append(model.new_fixed_size_interval_var(py0, ph, f"{ref}_pthy"))
        h_mm = PARTS[pt.kind]["height"]
        if pt.side == "F" and h_mm > 2.2:
            tfx.append(model.new_fixed_size_interval_var(vx0, iw, f"{ref}_tfx"))
            tfy.append(model.new_fixed_size_interval_var(vy0, ih, f"{ref}_tfy"))
        if pt.side == "B" and (h_mm > 3.2 or ref.startswith("J")):
            tbx.append(model.new_fixed_size_interval_var(vx0, iw, f"{ref}_tbx"))
            tby.append(model.new_fixed_size_interval_var(vy0, ih, f"{ref}_tby"))
        if cf:
            cw_cf, ch_cf = _u(a0 + 0.2), _u(b0 + 0.2)
            cfx0, cfy0 = model.new_int_var(0, _u(w), f"{ref}_cfx0"), model.new_int_var(0, _u(h), f"{ref}_cfy0")
            model.add(cfx0 == vcx - cw_cf // 2); model.add(cfy0 == vcy - ch_cf // 2)
            cfx.append(model.new_fixed_size_interval_var(cfx0, cw_cf, f"{ref}_cfx"))
            cfy.append(model.new_fixed_size_interval_var(cfy0, ch_cf, f"{ref}_cfy"))
        ic_vars[ref] = (vcx, vcy, rot, pt.side)
        return vcx, vcy

    # Clock star on F.Cu below J1 (y = 40..67 mm); VCM & +5V_ANA LDO above J1 (y = 16..31 mm)
    x_slots_mid = sum(c.parts[f"J{k + 1}"].fixed[0] for k in range(p.n_modules)) / p.n_modules
    clk_span = 36.0 if p.n_modules > 1 else 24.0
    x_clk_lo = max(fence_x + 2.0, x_slots_mid - clk_span)
    x_clk_hi = min(w - 1.5, x_slots_mid + clk_span)
    add_var("U30", 0, x_clk_lo, x_clk_hi, 46.5, 67.3, (0.4, 0.4))
    add_var("Y1", 0, x_clk_lo, x_clk_hi, 46.5, 67.3, (0.5, 0.5))
    add_var("U31", 0, x_clk_lo, x_clk_hi, 42.5, 65.8, (0.6, 0.6))
    add_var("U32", 0, x_clk_lo, x_clk_hi, 42.5, 65.8, (0.6, 0.6))
    star_refs = [r for r in ("U33", "U34", "U35", "U36", "U37") if r in c.parts]
    star_xs = []
    for r in star_refs:
        scx_, _ = add_var(r, 0, x_clk_lo, x_clk_hi, 40.5, 59.8, (0.6, 0.6))
        star_xs.append(scx_)
    for a, b_ in zip(star_xs, star_xs[1:]):
        model.add(a + _u(10.5 if p.n_modules > 1 else 6.5) <= b_)
    for r_vcm in ("U38", "U39", *(("U42",) if p.n_modules == 1 else ())):
        add_var(r_vcm, 0, x_clk_lo, x_clk_hi, 16.5, 31.0, (0.4, 0.4))
    if p.n_modules > 1:
        for k in range(p.n_modules):
            jx_k = c.parts[f"J{k + 1}"].fixed[0]
            add_var(f"U{42 + k}", 0, max(fence_x + 1.0, jx_k - 12.0), min(w - 1.5, jx_k + 12.0), 16.5, 31.0, (0.4, 0.4))

    # HyperRAM on B.Cu below SODIMM pins 57..78
    hr_y1 = 38.5 if p.n_modules > 1 else 35.0
    hr_pad = (1.2, 1.1) if p.n_modules > 1 else (1.1, 1.1)
    u20x, _ = add_var("U20", 0, max(fence_x + 0.5, sx - 18.0), min(w - 6.2, sx + 14.0), 20.0, hr_y1, hr_pad)
    u21x, _ = add_var("U21", 0, max(fence_x + 0.5, sx - 8.0), min(w - 6.2, sx + 28.0), 20.0, hr_y1, hr_pad)
    add_var("R203", 0, max(fence_x + 0.2, sx - 16.0), sx + 6.0, 18.8, 28.0, (0.2, 0.2), cf=False)
    model.add(u20x + _u(10.5 if p.n_modules > 1 else 9.0) <= u21x)

    # Ethernet + PoE + Bucks on B.Cu
    rx0, ry0, rx1, _, _ = p.ring_inner
    wx, _ = to_carrier(p, (rx0 + rx1) / 2 - 20.0, ry0 + 14.0)
    eth_x_lo = max(fence_x + 0.3, wx - 36.0)
    eth_x_hi = min(w - 1.0, wx + (58.0 if p.n_modules > 1 else 22.0))
    add_var("J6", 0, eth_x_lo, eth_x_hi, 44.0, 68.4, (0.4, 0.4))
    add_var("T1", 0, eth_x_lo, eth_x_hi, 44.0, 68.4, (0.35, 0.4))
    pwr_x_lo = (sx + 36.0) if p.n_modules > 1 else eth_x_lo
    pwr_x_hi = (w - 4.0) if p.n_modules > 1 else eth_x_hi
    for r_pw in ("D404", "L400", "U40", "L401", "U41", "L403"):
        p_xy = (0.5, 0.5) if r_pw.startswith("U") else (0.4, 0.4)
        add_var(r_pw, 180 if r_pw == "D404" else 0, pwr_x_lo, pwr_x_hi, 24.8, 43.3, p_xy, cf=r_pw.startswith("U"))

    # Sensors: J8 & J7 in open air outside Colorlight i9 & WetLink nut (never under SOM!)
    if p.n_modules == 1:
        sub_x_lo, sub_x_hi, sub_y_lo, sub_y_hi = fence_x + 0.5, w - 0.8, 44.3, 68.4
        sens_x_lo, sens_x_hi = fence_x + 0.5, min(w - 6.5, sx + 22.0)
        mag_x_lo, mag_x_hi = fence_x + 4.0, min(w - 18.0, sens_x_hi)
    else:
        sub_x_lo, sub_x_hi, sub_y_lo, sub_y_hi = sx + 36.5, w - 2.0, 7.0, 23.5
        sens_x_lo, sens_x_hi = 52.0, sx - 36.5
        mag_x_lo, mag_x_hi = 56.0, sx - 37.5
    add_var("J8", 0, sub_x_lo, sub_x_hi, sub_y_lo, sub_y_hi, (0.30, 0.30))
    add_var("U53", 0, sub_x_lo, sub_x_hi, sub_y_lo, sub_y_hi + 6.0, (0.35, 0.35))
    add_var("D50", 0, sub_x_lo, sub_x_hi, sub_y_lo, sub_y_hi + 6.0, (0.3, 0.3), cf=False)
    add_var("J7", 0, (w - 30.0) if p.n_modules > 1 else (fence_x + 0.5), w - 0.8, 44.3, 68.4, (0.35, 0.35))
    add_var("U50", 0, sens_x_lo, sens_x_hi, 18.5, 39.0, (0.5, 0.5))
    u51x, u51y = add_var("U51", 0, mag_x_lo, mag_x_hi, 18.5, 34.0, (0.6, 0.6))
    add_var("U52", 0, sens_x_lo, sens_x_hi, 20.5, 52.0, (0.5, 0.5))
    add_var("U54", 0, sens_x_lo, sens_x_hi, 36.0 if p.n_modules == 1 else 22.0, 54.0, (0.5, 0.5))
    dist_u51 = p.n_modules == 1

    # LV side of TX controller right outside HV fence (x >= fence_x)
    tx_lv_hi = min(w - 14.0, fence_x + 28.0)
    for ref in ("U60", "U61", "U62", "U63", "U64"):
        add_var(ref, 0, fence_x, tx_lv_hi, 19.0, 68.4, (0.5, 0.5))

    # HV zone at x = 0.6..22.8 (bottom-right of carrier-back.svg!): B.Cu strictly at y = 44.5..68.4 (0 HV under Colorlight i9!)
    add_var("T2", 0, hx1 - 11.0, hx1 + 2.5, hy0 + 0.1, hy1 - 0.1, (0.55, 0.55))
    add_var("C620", 0, hx1 - 4.5, hx1 + 4.5, hy0 + 0.1, hy1 - 0.1, (0.55, 0.45), cf=False)
    for fref in ("C621", "R600", "R603"):
        add_var(fref, 180, hx1 - 4.5, hx1 + 4.5, 24.8, hy1 - 0.1, (0.60, 0.50), cf=False)
    add_var("R609", 180, hx1 - 2.5, hx1 + 4.8, 24.8, hy1 - 0.1, (0.60, 0.50), cf=False)
    add_var("J10", 180, hx0, hx0 + 9.5, hy0, hy0 + 11.5, (0.55, 0.55))
    add_var("L602", 180, hx0, hx1 - 1.0, hy0, hy1, (0.60, 0.60), cf=False)
    add_var("Q1", 180, hx0, hx1 - 1.0, hy0, hy1, (0.60, 0.60), cf=False)
    add_var("Q2", 180, 0.6, hx1 - 1.0, 24.3, h - 1.0, (0.75, 0.75), cf=False)
    for i in range(6):
        s_c = c.parts[f"C{630 + i}"].side
        add_var(f"C{630 + i}", 180, (0.6 if s_c == "F" else hx0), hx1 - 1.0,
                (24.3 if s_c == "F" else hy0), (h - 1.0 if s_c == "F" else hy1), (0.75, 0.75), cf=False)

    for lx, ly in ((fx, fy), (bx, by), (tfx, tfy), (tbx, tby), (cfx, cfy)):
        model.add_no_overlap_2d(lx, ly)
    obj = []
    def dist(x1, y1, x2, y2, wt: int):
        dx, dy = model.new_int_var(0, _u(w), ""), model.new_int_var(0, _u(h), "")
        model.add_abs_equality(dx, x1 - x2); model.add_abs_equality(dy, y1 - y2)
        obj.append(wt * (dx + dy))

    j8_tgt = (w - 4.5, 46.8) if p.n_modules == 1 else (sx + 44.0, 12.0)
    t1_tx = (sx - 2.0) if p.n_modules == 1 else (wx - 22.0)
    hr_ty = (sy + 15.0) if p.n_modules > 1 else (sy + 12.5)
    for r_ic, tx_off, ty_val, wt in (("U20", sx - 10.0, hr_ty, 18), ("U21", sx + 1.0, hr_ty, 18),
                                     ("R203", sx - 9.0, sy + 7.2, 20), ("T1", t1_tx, 60.0, 10),
                                     ("J8", j8_tgt[0], j8_tgt[1], 12), ("J7", w - 4.5, 53.0, 10),
                                     ("U62", fence_x + 5.0, 54.0, 8), ("U64", fence_x + 4.5, 48.0, 12),
                                     ("J10", hx0 + 3.5, hy0 + 4.5, 14), ("R609", hx1 + 1.8, 48.0, 20)):
        dist(ic_vars[r_ic][0], ic_vars[r_ic][1], _u(tx_off), _u(ty_val), wt)
    if p.n_modules > 1:
        for k in range(p.n_modules):
            dist(ic_vars[f"U{42 + k}"][0], ic_vars[f"U{42 + k}"][1], _u(c.parts[f"J{k + 1}"].fixed[0]), _u(24.0), 12)
    j6_dx = 32.0 if p.n_modules == 1 else 46.0
    for ra, rb, dx_m, dy_m, wt in (
        ("J6", "T1", j6_dx, 0.0, 12), ("D404", "T1", 0.0, -14.0, 6), ("L400", "D404", 5.0, 0.0, 8),
        ("U40", "L400", 6.0, 0.0, 8), ("L401", "U40", 5.0, 0.0, 10), ("U41", "L401", 5.0, 0.0, 8),
        ("L403", "U41", 4.5, 0.0, 10), *((("U42", "U39", 0.0, 0.0, 10),) if p.n_modules == 1 else ()),
        ("Y1", "U31", 0.0, 0.0, 16), ("U31", "U32", 0.0, 0.0, 12), ("U38", "U39", 0.0, 0.0, 12),
        ("U53", "J8", 0.0, 0.0, 12), ("D50", "U53", 0.0, 0.0, 12), ("U54", "U52", 0.0, 0.0, 10),
        ("U61", "T2", 8.0, 0.0, 12),
        ("U60", "U61", 0.0, 0.0, 8), ("U63", "U64", 0.0, 0.0, 10), ("C620", "U64", -4.5, 2.0, 12),
        ("C621", "U64", -4.5, -2.0, 12), ("Q1", "C620", -7.0, 0.0, 10), ("Q2", "C621", -7.0, 0.0, 10),
        ("L602", "J10", 6.5, 0.0, 12),
    ):
        dist(ic_vars[ra][0], ic_vars[ra][1], ic_vars[rb][0] + _u(dx_m), ic_vars[rb][1] + _u(dy_m), wt)
    if dist_u51:
        dist(u51x, u51y, _u(46.0), _u(21.0), 10)
    for r in ("Y1", "U30", "U31", "U32", *star_refs):
        dist(ic_vars[r][0], ic_vars[r][1], _u(x_slots_mid), _u(49.5), 8)
    model.minimize(sum(obj))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds, solver.parameters.random_seed = 60.0, 42
    solver.parameters.num_search_workers = min(12, os.cpu_count() or 4)
    if solver.solve(model) not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    return {**placed_fixed, **{ref: (round(solver.value(vcx) / SCALE, 3), round(solver.value(vcy) / SCALE, 3), rot, s)
                               for ref, (vcx, vcy, rot, s) in ic_vars.items()}}


def _solve_passives_batch(c, p, keep: dict, placed_so_far: dict, refs: list, side: str, w: float, h: float, hv_only: bool) -> dict:
    if not refs:
        return {}
    model = cp_model.CpModel()
    ix_list, iy_list = [], []
    hx0, hy0, hx1, hy1 = hv_box(p)
    fence_x = hx1 + 2.2
    fixed_boxes = [(r.x0, r.y0, r.x1, r.y1) for r in keep[side]]
    fixed_boxes += [(w - 30.0, h - 3.2, w - 20.0, h - 1.2)] if side == "F" else [(w - 30.0, 5.0, w - 20.0, 7.0)]
    if not hv_only:
        fixed_boxes.append((0.0, (14.5 if p.n_modules > 1 else 22.0) if side == "F" else hy0 - 1.5, hx1 + 2.3, h))
    for ref, (cx, cy, rot, s) in placed_so_far.items():
        kind = c.parts[ref].kind
        if s != side:
            if PARTS[kind].get("drill"):
                hw, hh = (2.0, 3.3) if ref == "J10" else (2.7, 4.7)
                fixed_boxes.append((cx - hw, cy - hh, cx + hw, cy + hh))
            elif p.n_modules > 1 and kind == "bga24_6x8":
                fixed_boxes.append((cx - 3.6, cy - 4.6, cx + 3.6, cy + 4.6))
            elif hv_only and p.n_modules > 1 and ref == "T2":
                fixed_boxes.append((cx - 5.6, cy - 4.8, cx - 3.4, cy + 4.8))
            continue
        cw, ch = PARTS[kind]["court"]
        pad = (0.50 if side == "B" else 0.64) if c.parts[ref].group == "hv" else (
            0.90 if (p.n_modules > 1 and kind == "bga24_6x8") else (
                0.48 if kind.startswith(("b2b_", "sodimm_", "bga", "tssop")) else 0.22))
        a, b = (ch + 2 * pad, cw + 2 * pad) if rot in (90, 270) else (cw + 2 * pad, ch + 2 * pad)
        fixed_boxes.append((cx - a / 2, cy - b / 2, cx + a / 2, cy + b / 2))
    _add_disjoint_fixed(model, ix_list, iy_list, fixed_boxes, w, h, f"pfix_{side}_{int(hv_only)}")

    net_pts = {}
    for net, pins in c.nets.items():
        pts = [(placed_so_far[r][0] + _pad_offset(c.parts[r].kind, placed_so_far[r][2], placed_so_far[r][3], pin)[0],
                placed_so_far[r][1] + _pad_offset(c.parts[r].kind, placed_so_far[r][2], placed_so_far[r][3], pin)[1],
                placed_so_far[r][3] == side, r) for r, pin in pins if r in placed_so_far]
        if pts:
            net_pts[net] = pts
    p_vars, obj = {}, []
    for ref in refs:
        pt = c.parts[ref]
        cw0, ch0 = PARTS[pt.kind]["court"]
        m = (0.50 if side == "B" else 0.64) if hv_only else 0.20
        w_h, h_h = _u(cw0 + 2 * m), _u(ch0 + 2 * m)
        w_v, h_v = h_h, w_h
        my_nets = [(pin, net) for net, pins in c.nets.items() for r, pin in pins if r == ref]
        anchors = []
        for _, net in my_nets:
            if net in ("GND", "TX_RTN") or (ref.startswith(("R31", "R32")) and not net.endswith("_DRV")):
                continue
            wt_base = 3 if net in PLANE_SET else (42 if net in ("HV_OVP_MP", "HV_OVP_MN", "HV_GP", "HV_GN", "HV_SECP", "HV_SECN", "HR_CK", "HR_CK_FPGA")
                                                  else (28 if ref.startswith(("R300", "R31", "R32")) else 12))
            for tx, ty, same_s, iref in net_pts.get(net, ()):
                if net in PLANE_SET and iref == "J5" and pt.group != "sodimm":
                    continue
                if net in PLANE_SET and iref.startswith("J") and iref != "J5" and not pt.group.startswith("slot"):
                    continue
                ax_t = max(3.5, tx - 3.2) if (hv_only and side == "F" and not same_s) else tx
                anchors.append((ax_t, ty, wt_base if same_s else max(3, wt_base - 4)))
        if not anchors:
            anchors = [((hx0 + hx1) / 2 if hv_only else 2 * w / 3, (hy0 + hy1) / 2 if hv_only else h / 2, 2)]
        ax = sum(x * wt for x, _, wt in anchors) / sum(wt for _, _, wt in anchors)
        ay = sum(y * wt for _, y, wt in anchors) / sum(wt for _, _, wt in anchors)

        if hv_only:
            x_lo, x_hi = (0.6 if side == "F" else hx0), hx1 - 0.5
            y_lo, y_hi = ((16.0 if p.n_modules > 1 else 23.3) if side == "F" else hy0), (h - 1.0 if side == "F" else hy1)
        elif ref.startswith(("R300", "R31", "R32")):
            rs = 7.5 if p.n_modules > 1 else 5.5
            x_lo, x_hi = max(fence_x, ax - rs), min(w - 1.0, ax + rs)
            y_lo, y_hi = max(1.0, ay - rs), min(h - 1.0, ay + rs)
        else:
            bx0, bx1 = (0.8, w - 0.8)
            by0, by1 = (0.8, h - 0.8) if side == "F" else (4.4, h - 4.4)
            x_lo, x_hi = max(bx0, ax - 28.0), min(bx1, max(ax + 28.0, bx0 + 12.0))
            y_lo, y_hi = max(by0, ay - 26.0), min(by1, max(ay + 26.0, by0 + 12.0))

        is_vert = model.new_bool_var(f"{ref}_v")
        iw = model.new_int_var(min(w_h, w_v), max(w_h, w_v), f"{ref}_w")
        ih = model.new_int_var(min(h_h, h_v), max(h_h, h_v), f"{ref}_h")
        model.add(iw == w_v).only_enforce_if(is_vert); model.add(ih == h_v).only_enforce_if(is_vert)
        model.add(iw == w_h).only_enforce_if(~is_vert); model.add(ih == h_h).only_enforce_if(~is_vert)
        vx0, vy0 = model.new_int_var(_u(x_lo), _u(x_hi), f"{ref}_x0"), model.new_int_var(_u(y_lo), _u(y_hi), f"{ref}_y0")
        vx1, vy1 = model.new_int_var(_u(x_lo), _u(x_hi), f"{ref}_x1"), model.new_int_var(_u(y_lo), _u(y_hi), f"{ref}_y1")
        model.add(vx1 == vx0 + iw); model.add(vy1 == vy0 + ih)
        vcx2, vcy2 = model.new_int_var(0, 2 * _u(w), f"{ref}_cx2"), model.new_int_var(0, 2 * _u(h), f"{ref}_cy2")
        model.add(vcx2 == vx0 + vx1); model.add(vcy2 == vy0 + vy1)
        ix_list.append(model.new_interval_var(vx0, iw, vx1, f"{ref}_ix"))
        iy_list.append(model.new_interval_var(vy0, ih, vy1, f"{ref}_iy"))
        sym = is_symmetric_2pin(ref, pt.kind)
        if sym:
            p1x2, p1y2, p2x2, p2y2, is_flip = add_4orient_passive_vars(
                model, ref, pt.kind, side, vcx2, vcy2, SCALE, 2 * _u(w), 2 * _u(h), is_vert
            )
            p_vars[ref] = (vcx2, vcy2, is_vert, is_flip, my_nets)
            sh = shared_parent_targets(c, placed_so_far, ref, side=side)
            if sh is not None:
                _, t1, t2 = sh
                for pxv, pyv, (tx, ty) in ((p1x2, p1y2, t1), (p2x2, p2y2, t2)):
                    dx, dy = model.new_int_var(0, 4 * _u(w), ""), model.new_int_var(0, 4 * _u(h), "")
                    model.add_abs_equality(dx, pxv - int(round(2 * SCALE * tx)))
                    model.add_abs_equality(dy, pyv - int(round(2 * SCALE * ty)))
                    obj.append(16 * (dx + dy))
            else:
                for pin, net in my_nets:
                    if net in ("GND", "TX_RTN"):
                        continue
                    pxv, pyv = (p1x2, p1y2) if pin == "1" else (p2x2, p2y2)
                    for tx, ty, same_s, iref in net_pts.get(net, ()):
                        if net in PLANE_SET and iref == "J5" and pt.group != "sodimm":
                            continue
                        dx, dy = model.new_int_var(0, 4 * _u(w), ""), model.new_int_var(0, 4 * _u(h), "")
                        model.add_abs_equality(dx, pxv - int(round(2 * SCALE * tx)))
                        model.add_abs_equality(dy, pyv - int(round(2 * SCALE * ty)))
                        obj.append((10 if same_s else 6) * (dx + dy))
        else:
            p_vars[ref] = (vcx2, vcy2, is_vert, None, my_nets)
            for tx, ty, wt in anchors:
                dx, dy = model.new_int_var(0, 2 * _u(w), ""), model.new_int_var(0, 2 * _u(h), "")
                model.add_abs_equality(dx, vcx2 - int(round(2 * SCALE * tx)))
                model.add_abs_equality(dy, vcy2 - int(round(2 * SCALE * ty)))
                obj.append(wt * (dx + dy))

    for a, b_ in (("R600", "R601"), ("R603", "R604"), ("R640", "R641"), ("R642", "R643"), ("R644", "R645"), ("R652", "R653")):
        if a in p_vars and b_ in p_vars:
            dx, dy = model.new_int_var(0, 2 * _u(w), ""), model.new_int_var(0, 2 * _u(h), "")
            model.add_abs_equality(dx, p_vars[a][0] - p_vars[b_][0]); model.add_abs_equality(dy, p_vars[a][1] - p_vars[b_][1])
            if p.n_modules > 1 and a in ("R640", "R642", "R644", "R652"):
                model.add(dx + dy <= 2 * _u(8.0))
            obj.append(40 * (dx + dy))
    model.add_no_overlap_2d(ix_list, iy_list); model.minimize(sum(obj))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds, solver.parameters.random_seed = 60.0, 42
    solver.parameters.num_search_workers = min(12, os.cpu_count() or 4)
    if solver.solve(model) not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    centers = {ref: (solver.value(vcx2) / (2 * SCALE), solver.value(vcy2) / (2 * SCALE))
               for ref, (vcx2, vcy2, _, _, _) in p_vars.items()}
    for net, pins in c.nets.items():
        pts_b = [(centers[r][0], centers[r][1], True, r) for r, _ in pins if r in centers]
        if pts_b:
            net_pts.setdefault(net, []).extend(pts_b)
    out = {}
    for ref, (_, _, is_vert, is_flip, my_nets) in p_vars.items():
        cx, cy = centers[ref]
        if is_flip is not None:
            best_rot = orientation_from_flags(solver.value(is_vert), solver.value(is_flip))
        else:
            cands = (90, 270) if solver.value(is_vert) else (0, 180)
            best_rot = min(cands, key=lambda rot: sum(
                min(abs(cx + _pad_offset(c.parts[ref].kind, rot, side, pin)[0] - q[0])
                    + abs(cy + _pad_offset(c.parts[ref].kind, rot, side, pin)[1] - q[1]) for q in net_pts[net])
                for pin, net in my_nets if net not in ("GND", "TX_RTN") and net in net_pts))
        out[ref] = (round(cx, 3), round(cy, 3), best_rot, side)
    return out


def place_carrier(c, p) -> tuple:
    keep = carrier_keepouts(p)
    w, h, _ = carrier_dims(p)
    for _ in range(3):
        placed = _solve_stage1(c, p, keep, w, h)
        if placed is None:
            continue
        batches = (
            ([r for r, pt in sorted(c.parts.items()) if r not in placed and pt.side == "F" and pt.group == "hv"], "F", True),
            ([r for r, pt in sorted(c.parts.items()) if r not in placed and pt.side == "F" and pt.group in ("clk", "vcm")], "F", False),
            ([r for r, pt in sorted(c.parts.items()) if r not in placed and pt.side == "F" and pt.group not in ("hv", "clk", "vcm")], "F", False),
            ([r for r, pt in sorted(c.parts.items()) if r not in placed and pt.side == "B" and pt.group == "hv"], "B", True),
            ([r for r, pt in sorted(c.parts.items()) if r not in placed and pt.side == "B" and pt.group in ("eth", "poe", "pwr")], "B", False),
            ([r for r, pt in sorted(c.parts.items()) if r not in placed and pt.side == "B" and pt.group not in ("hv", "eth", "poe", "pwr")], "B", False),
        )
        ok_all = True
        for refs, side, hv_only in batches:
            sub = _solve_passives_batch(c, p, keep, placed, refs, side, w, h, hv_only)
            if sub is None:
                ok_all = False
                break
            placed.update(sub)
        if ok_all:
            uncross_passives(c, placed, keep=keep, board_wh=(w, h), pad_margin=0.22)
            return c, placed, []
    return c, {}, list(c.parts)
