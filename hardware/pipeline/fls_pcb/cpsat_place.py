"""Two-stage OR-Tools CP-SAT 2D-no-overlap placement for rx-adc-32."""

import math
import os

from ortools.sat.python import cp_model

from .footprints import PARTS
from .orient_passives import (
    add_4orient_passive_vars, is_symmetric_2pin, orientation_from_flags,
    shared_parent_targets, uncross_passives,
)

SCALE = 10
PLANE_NETS = {"GND", "+5VA", "VCM", "+3V3", "AVDD", "DVDD", "+5V_IN", "+3V3_IN", "VCM_IN"}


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


def _group_passives(ac, placed_ics: dict) -> dict:
    groups = {f"tay{n}": [] for n in range(8)}
    groups.update({f"adc{n}": [] for n in range(8)})
    groups["clk"], groups["power"] = [], []
    for ref, pt in sorted(ac.parts.items()):
        if ref in placed_ics:
            continue
        if pt.side == "F":
            if ref.startswith("C16"):
                n = (int(ref[1:]) - 1600) // 4
            elif ref.startswith(("C20", "C21")):
                n = (int(ref[1:]) - 2000) // 16
            else:
                n = int(ref[1:]) - 2200
            groups[f"tay{n}"].append(ref)
        elif ref.startswith(("R20", "R21")):
            groups[f"adc{(int(ref[1:]) - 2000) // 16}"].append(ref)
        elif ref.startswith("C30"):
            groups[f"adc{(int(ref[1:]) - 3000) // 8}"].append(ref)
        elif ref.startswith(("C40", "C41", "C42")):
            groups[f"adc{int(ref[1:]) % 100}"].append(ref)
        elif ref == "C5110" or (ref.startswith("R510") and ref != "R5100"):
            groups["clk"].append(ref)
        else:
            groups["power"].append(ref)
    return groups


def _solve_ics(ac, keep: dict, w: float, h: float, b2b_xy: tuple) -> dict:
    model = cp_model.CpModel()
    fx, fy, bx, by, cx_int, cy_int = [], [], [], [], [], []
    bx0, yc = b2b_xy

    for idx, r in enumerate(keep["F"]):
        _fixed_box(model, fx, fy, r.x0, r.y0, r.x1, r.y1, f"kof_{idx}")
    for idx, r in enumerate(keep["B"]):
        _fixed_box(model, bx, by, r.x0, r.y0, r.x1, r.y1, f"kob_{idx}")

    _fixed_box(model, fx, fy, 17.8, 0.8, 29.5, 2.8, "title_f")
    _fixed_box(model, bx, by, 17.8, 0.8, 29.5, 2.8, "title_b")
    # Reserve ±3.8 mm around J2 on F so kicad_board._add_plane_vias lands all J2 GND stitching vias at dy=2.3..2.9 mm.
    _fixed_box(model, fx, fy, bx0 - 11.35, yc - 3.8, bx0 + 11.35, yc + 3.8, "J2_f")
    _fixed_box(model, bx, by, bx0 - 7.55, yc - 4.0, bx0 + 7.55, yc + 4.0, "J1_b")
    _fixed_box(model, cx_int, cy_int, bx0 - 10.85, yc - 3.3, bx0 + 10.85, yc + 3.3, "J2_cf")

    edge = 0.6
    ic_vars = {}

    def make_ic(ref, side, rot, w_res, h_res, w_cf, h_cf, x_lo, x_hi, y_lo, y_hi):
        iw, ih, cw, ch = _u(w_res), _u(h_res), _u(w_cf), _u(h_cf)
        vx0 = model.new_int_var(_u(max(edge, x_lo)), _u(min(w - edge, x_hi)) - iw, f"{ref}_x0")
        vy0 = model.new_int_var(_u(max(edge, y_lo)), _u(min(h - edge, y_hi)) - ih, f"{ref}_y0")
        vcx, vcy = model.new_int_var(0, _u(w), f"{ref}_cx"), model.new_int_var(0, _u(h), f"{ref}_cy")
        model.add(vcx == vx0 + iw // 2)
        model.add(vcy == vy0 + ih // 2)
        target_x, target_y = (fx, fy) if side == "F" else (bx, by)
        target_x.append(model.new_fixed_size_interval_var(vx0, iw, f"{ref}_sx"))
        target_y.append(model.new_fixed_size_interval_var(vy0, ih, f"{ref}_sy"))
        cfx0, cfy0 = model.new_int_var(0, _u(w), f"{ref}_cfx0"), model.new_int_var(0, _u(h), f"{ref}_cfy0")
        model.add(cfx0 == vcx - cw // 2)
        model.add(cfy0 == vcy - ch // 2)
        # Cross-face IC non-overlap prevents through-hole escape vias from colliding across F.Cu and B.Cu.
        cx_int.append(model.new_fixed_size_interval_var(cfx0, cw, f"{ref}_cfx"))
        cy_int.append(model.new_fixed_size_interval_var(cfy0, ch, f"{ref}_cfy"))
        ic_vars[ref] = (vcx, vcy, rot, side)
        return vcx, vcy

    def make_mirrored(ref, side, rot, w_res, h_res, w_cf, h_cf, top_cx, top_cy):
        iw, ih, cw, ch = _u(w_res), _u(h_res), _u(w_cf), _u(h_cf)
        vcx = top_cx
        vcy = model.new_int_var(0, _u(h), f"{ref}_cy")
        model.add(vcy == _u(h) - top_cy)
        vx0, vy0 = model.new_int_var(0, _u(w), f"{ref}_x0"), model.new_int_var(0, _u(h), f"{ref}_y0")
        model.add(vx0 == vcx - iw // 2)
        model.add(vy0 == vcy - ih // 2)
        target_x, target_y = (fx, fy) if side == "F" else (bx, by)
        target_x.append(model.new_fixed_size_interval_var(vx0, iw, f"{ref}_sx"))
        target_y.append(model.new_fixed_size_interval_var(vy0, ih, f"{ref}_sy"))
        cfx0, cfy0 = model.new_int_var(0, _u(w), f"{ref}_cfx0"), model.new_int_var(0, _u(h), f"{ref}_cfy0")
        model.add(cfx0 == vcx - cw // 2)
        model.add(cfy0 == vcy - ch // 2)
        cx_int.append(model.new_fixed_size_interval_var(cfx0, cw, f"{ref}_cfx"))
        cy_int.append(model.new_fixed_size_interval_var(cfy0, ch, f"{ref}_cfy"))
        ic_vars[ref] = (vcx, vcy, rot, side)

    top_banks = (0, 2, 4, 6)
    adc_cxs, tay0_cxs, tay1_cxs = [], [], []
    for n in top_banks:
        nb = n + 1
        acx, acy = make_ic(f"U{400 + n}", "B", 270, 10.6, 10.6, 9.2, 9.2, 0.6, w - 0.6, 0.8, yc - 3.5)
        make_mirrored(f"U{400 + nb}", "B", 90, 10.6, 10.6, 9.2, 9.2, acx, acy)
        adc_cxs.append(acx)
        t0x, t0y = make_ic(f"U{300 + 2 * n}", "F", 0, 8.2, 8.8, 7.2, 7.6, 0.6, w - 0.6, 0.8, yc - 3.5)
        t1x, t1y = make_ic(f"U{300 + 2 * n + 1}", "F", 0, 8.2, 8.8, 7.2, 7.6, 0.6, w - 0.6, 0.8, yc - 3.5)
        make_mirrored(f"U{300 + 2 * nb}", "F", 0, 8.2, 8.8, 7.2, 7.6, t0x, t0y)
        make_mirrored(f"U{300 + 2 * nb + 1}", "F", 0, 8.2, 8.8, 7.2, 7.6, t1x, t1y)
        tay0_cxs.append(t0x)
        tay1_cxs.append(t1x)
        for tx in (t0x, t1x):
            model.add(tx - acx <= _u(9.0))
            model.add(acx - tx <= _u(9.0))

    for i in range(3):
        model.add(adc_cxs[i] + _u(8.0) <= adc_cxs[i + 1])
        model.add(tay0_cxs[i] + _u(5.0) <= tay0_cxs[i + 1])
        model.add(tay1_cxs[i] + _u(5.0) <= tay1_cxs[i + 1])

    make_ic("U510", "B", 90, 6.8, 9.4, 6.2, 8.6, 26.0, 38.0, 23.0, 52.0)
    for ref in ("U500", "U501", "U502", "U503", "U511"):
        make_ic(ref, "B", 0, 4.8, 5.5, 4.2, 4.8, 9.2, 26.0, 23.0, 52.0)

    model.add_no_overlap_2d(fx, fy)
    model.add_no_overlap_2d(bx, by)
    model.add_no_overlap_2d(cx_int, cy_int)

    obj = []

    def add_dist(x1, y1, x2, y2, weight: int) -> None:
        dx, dy = model.new_int_var(0, _u(w), ""), model.new_int_var(0, _u(h), "")
        model.add_abs_equality(dx, x1 - x2)
        model.add_abs_equality(dy, y1 - y2)
        obj.append(weight * (dx + dy))

    pin_of_j2 = {net: p for net, pins in ac.nets.items() for r, p in pins if r == "J2"}
    pin_of_j1 = {net: p for net, pins in ac.nets.items() for r, p in pins if r == "J1"}
    for n in top_banks:
        acx, acy, _, _ = ic_vars[f"U{400 + n}"]
        for sub in (0, 1):
            m = 2 * n + sub
            tcx, tcy, _, _ = ic_vars[f"U{300 + m}"]
            jx, jy = _pad_offset("b2b_100", 0, "F", pin_of_j2[f"MX{2 * m}"])
            add_dist(tcx, tcy, _u(bx0 + jx), _u(yc + jy), 3)
            add_dist(tcx, tcy, acx, acy - _u(1.5), 10)
        dx, dy = _pad_offset("b2b_50", 90, "B", pin_of_j1[f"DOUT{n}"])
        add_dist(acx, acy + _u(2.7), _u(bx0 + dx), _u(yc + dy), 5)

    u510x, u510y, _, _ = ic_vars["U510"]
    add_dist(u510x, u510y, _u(32.5), _u(30.0), 14)
    for ref in ("U500", "U501", "U502", "U503", "U511"):
        ux, uy, _, _ = ic_vars[ref]
        add_dist(ux, uy, _u(14.5), _u(42.5), 10)

    model.minimize(sum(obj))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 15.0
    solver.parameters.random_seed = 42
    solver.parameters.num_search_workers = min(12, os.cpu_count() or 4)
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    placed = {"J2": (bx0, yc, 0, "F"), "J1": (bx0, yc, 90, "B")}
    for ref, (vcx, vcy, rot, side) in ic_vars.items():
        placed[ref] = (solver.value(vcx) / SCALE, solver.value(vcy) / SCALE, rot, side)
    return placed


def _solve_passives_subset(ac, keep: dict, placed_so_far: dict, refs: list, side: str,
                           w: float, h: float, y_band: tuple) -> dict:
    model = cp_model.CpModel()
    ix_list, iy_list = [], []
    by0, by1 = y_band

    for idx, r in enumerate(keep[side]):
        if r.y1 > by0 - 1.0 and r.y0 < by1 + 1.0:
            _fixed_box(model, ix_list, iy_list, r.x0, r.y0, r.x1, r.y1, f"ko_{side}_{idx}")
    if by0 <= 3.0:
        _fixed_box(model, ix_list, iy_list, 17.9, 1.0, 29.4, 2.6, f"title_{side}")

    ic_pad = {"b2b_100": (0.5, 1.8), "b2b_50": (0.95, 0.6), "qfn16_35x4": (0.45, 0.45),
              "tqfp32_5x5": (0.50, 0.50), "tssop14": (0.35, 0.35), "sot23_5": (0.20, 0.20),
              "c0402": (0.20, 0.20), "r0402": (0.16, 0.16)}
    for ref, (cx, cy, rot, s) in placed_so_far.items():
        if s != side:
            continue
        kind = ac.parts[ref].kind
        cw, ch = PARTS[kind]["court"]
        px, py = ic_pad.get(kind, (0.2, 0.2))
        a, b = (ch + 2 * py, cw + 2 * px) if rot in (90, 270) else (cw + 2 * px, ch + 2 * py)
        if cy + b / 2 > by0 - 0.5 and cy - b / 2 < by1 + 0.5:
            _fixed_box(model, ix_list, iy_list, cx - a / 2, cy - b / 2, cx + a / 2, cy + b / 2, f"fix_{ref}")

    net_ic_pts = {}
    for net, pins in ac.nets.items():
        pts = [(placed_so_far[r][0] + _pad_offset(ac.parts[r].kind, placed_so_far[r][2], placed_so_far[r][3], pin)[0],
                placed_so_far[r][1] + _pad_offset(ac.parts[r].kind, placed_so_far[r][2], placed_so_far[r][3], pin)[1],
                placed_so_far[r][3] == side, r) for r, pin in pins if r in placed_so_far]
        if pts:
            net_ic_pts[net] = pts

    p_pad = {"c0402": (0.20, 0.20), "r0402": (0.16, 0.16)}
    edge = 0.55
    p_vars, obj = {}, []

    for ref in sorted(refs):
        pt = ac.parts[ref]
        cw0, ch0 = PARTS[pt.kind]["court"]
        px, py = p_pad.get(pt.kind, (0.20, 0.20))
        w_h, h_h = _u(cw0 + 2 * px), _u(ch0 + 2 * py)
        w_v, h_v = h_h, w_h
        my_nets = [(pin, net) for net, pins in ac.nets.items() for r, pin in pins if r == ref]
        anchors = []
        for _, net in my_nets:
            if net == "GND":
                continue
            # TI ADS131M08 §11.1: 27 R source terminations sit at U510 outputs (*_DRV), not pulled toward 16 loads.
            if ref.startswith("R510") and ref != "R5100" and not net.endswith("_DRV"):
                continue
            w_net = 2 if net in PLANE_NETS else (25 if ref.startswith(("C30", "C42", "R510")) else 10)
            for tx, ty, same_s, iref in net_ic_pts.get(net, ()):
                if net in PLANE_NETS:
                    if ref.startswith("C16") and iref != f"U{300 + (int(ref[1:]) - 1600) // 2}":
                        continue
                    if ref.startswith("C22") and iref != f"U{300 + 2 * (int(ref[1:]) - 2200)}":
                        continue
                    if ref.startswith(("C40", "C41")) and iref != f"U{400 + int(ref[1:]) % 100}":
                        continue
                    if ref.startswith("C500") and iref != f"U{500 + (int(ref[1:]) - 5000) // 2}":
                        continue
                    if ref == "C5110" and iref != "U510":
                        continue
                    if ref in ("C5100", "R5100") and iref not in ("U511", "J1"):
                        continue
                    if ref.startswith(("C20", "C21")):
                        continue
                    w_net = 16
                wt_eff = (14 if iref.startswith("U4") else 4) if ref.startswith(("R20", "R21")) else (
                    w_net if same_s else max(4, w_net - 4))
                anchors.append((tx, ty, wt_eff))
        if not anchors:
            anchors = [(w / 2, (by0 + by1) / 2, 1)]
        ax = sum(x * wt for x, _, wt in anchors) / sum(wt for _, _, wt in anchors)
        ay = sum(y * wt for _, y, wt in anchors) / sum(wt for _, _, wt in anchors)
        # TI ADS131M08 layout rule: keep 220 nF internal LDO cap (C4200..4207) within 5 mm of pin 24 (CAP).
        if ref.startswith("C42"):
            x_lo, x_hi = max(edge, ax - 5.0), min(w - edge, ax + 5.0)
            y_lo, y_hi = max(edge, by0, ay - 5.0), min(h - edge, by1, ay + 5.0)
        else:
            x_lo, x_hi = max(edge, ax - 16.0), min(w - edge, ax + 16.0)
            y_lo, y_hi = max(edge, by0), min(h - edge, by1)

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
            sh = shared_parent_targets(ac, placed_so_far, ref, side=side)
            if sh is not None:
                _, t1, t2 = sh
                for pxv, pyv, (tx, ty) in ((p1x2, p1y2, t1), (p2x2, p2y2, t2)):
                    dx, dy = model.new_int_var(0, 4 * _u(w), ""), model.new_int_var(0, 4 * _u(h), "")
                    model.add_abs_equality(dx, pxv - int(round(2 * SCALE * tx)))
                    model.add_abs_equality(dy, pyv - int(round(2 * SCALE * ty)))
                    obj.append(16 * (dx + dy))
        p_vars[ref] = (vcx2, vcy2, is_vert, is_flip, my_nets)

        for tx, ty, wt in anchors:
            dx, dy = model.new_int_var(0, 2 * _u(w), ""), model.new_int_var(0, 2 * _u(h), "")
            model.add_abs_equality(dx, vcx2 - int(round(2 * SCALE * tx)))
            model.add_abs_equality(dy, vcy2 - int(round(2 * SCALE * ty)))
            obj.append(wt * (dx + dy))

    for net, pins in ac.nets.items():
        if net.startswith("A") and "_" in net:
            p_refs = [r for r, _ in pins if r in p_vars]
            if len(p_refs) == 2:
                (x1, y1, *_), (x2, y2, *_) = p_vars[p_refs[0]], p_vars[p_refs[1]]
                dx, dy = model.new_int_var(0, 2 * _u(w), ""), model.new_int_var(0, 2 * _u(h), "")
                model.add_abs_equality(dx, x1 - x2)
                model.add_abs_equality(dy, y1 - y2)
                obj.append(12 * (dx + dy))
    # Keep differential anti-alias resistor pairs (R2000+4*ch+0/2 and +1/3) side-by-side so A{ch} pairs match length!
    for ch in range(32):
        for p_idx, n_idx in ((0, 2), (1, 3)):
            rp, rn = f"R{2000 + 4 * ch + p_idx}", f"R{2000 + 4 * ch + n_idx}"
            if rp in p_vars and rn in p_vars:
                (x1, y1, *_), (x2, y2, *_) = p_vars[rp], p_vars[rn]
                dx, dy = model.new_int_var(0, 2 * _u(w), ""), model.new_int_var(0, 2 * _u(h), "")
                model.add_abs_equality(dx, x1 - x2)
                model.add_abs_equality(dy, y1 - y2)
                obj.append(14 * (dx + dy))

    model.add_no_overlap_2d(ix_list, iy_list)
    model.minimize(sum(obj))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 18.0
    solver.parameters.random_seed = 42
    solver.parameters.num_search_workers = min(14, os.cpu_count() or 4)
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None

    out = {}
    for ref, (vcx2, vcy2, is_vert, is_flip, my_nets) in p_vars.items():
        cx, cy = solver.value(vcx2) / (2 * SCALE), solver.value(vcy2) / (2 * SCALE)
        if is_flip is not None:
            best_rot = orientation_from_flags(solver.value(is_vert), solver.value(is_flip))
        else:
            cands = (90, 270) if solver.value(is_vert) else (0, 180)
            best_rot, best_sc = cands[0], 1e9
            for rot in cands:
                sc = 0.0
                for pin, net in my_nets:
                    if net != "GND" and net in net_ic_pts:
                        ox, oy = _pad_offset(ac.parts[ref].kind, rot, side, pin)
                        px, py = cx + ox, cy + oy
                        tx, ty, _, _ = min(net_ic_pts[net], key=lambda q: abs(px - q[0]) + abs(py - q[1]))
                        sc += abs(px - tx) + abs(py - ty)
                if sc < best_sc:
                    best_sc, best_rot = sc, rot
        out[ref] = (round(cx, 3), round(cy, 3), best_rot, side)
    return out


def place_adc(ac, keep: dict, w: float, h: float, b2b_xy: tuple) -> tuple:
    placed = _solve_ics(ac, keep, w, h, b2b_xy)
    if placed is None:
        return ac, {}, list(ac.parts)
    g_map = _group_passives(ac, placed)
    batches = [
        ([r for n in (0, 2, 4, 6) for r in g_map[f"tay{n}"]], "F", (0.55, h / 2)),
        ([r for n in (1, 3, 5, 7) for r in g_map[f"tay{n}"]], "F", (h / 2, h - 0.55)),
        (g_map["clk"] + g_map["power"], "B", (18.0, h - 18.0)),
        ([r for n in (0, 2) for r in g_map[f"adc{n}"]], "B", (0.55, h / 2 + 0.5)),
        ([r for n in (4, 6) for r in g_map[f"adc{n}"]], "B", (0.55, h / 2 + 0.5)),
        ([r for n in (1, 3) for r in g_map[f"adc{n}"]], "B", (h / 2 - 0.5, h - 0.55)),
        ([r for n in (5, 7) for r in g_map[f"adc{n}"]], "B", (h / 2 - 0.5, h - 0.55)),
    ]
    for refs, side, yb in batches:
        sub = _solve_passives_subset(ac, keep, placed, refs, side, w, h, yb)
        if sub is None:
            return ac, placed, [r for r in ac.parts if r not in placed]
        placed.update(sub)
    uncross_passives(ac, placed, keep=keep, board_wh=(w, h), pad_margin=0.18)
    failed = [r for r in ac.parts if r not in placed]
    return ac, placed, failed
