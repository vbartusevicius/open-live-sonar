"""Place a circuit on its board: fixed spring pins, then groups around their anchors (channels near their pins)."""

import math

from .carrier import carrier_circuit
from .circuit import module32, tx_board
from .cpsat_carrier import place_carrier
from .cpsat_front import place_front
from .cpsat_place import place_adc
from .split import split
from .footprints import PARTS
from .layout import Placer, Rect, adc_keepouts, keepouts, to_board, tx_keepouts

ORDER = ("pins", "connector", "clk", "power", "sw", "in", "lna", "ch", "adc", "tay", "bp")
PLANE_NETS = {"GND", "+5VA", "VCM", "+3V3", "AVDD", "DVDD"}


def _pad_xy(kind, x, y, rot, side, pin):
    px, py = next((p[1], p[2]) for p in PARTS[kind]["pads"] if p[0] == pin)
    th = math.radians(rot)
    rx, ry = px * math.cos(th) + py * math.sin(th), -px * math.sin(th) + py * math.cos(th)
    return (x - rx if side == "B" else x + rx), y + ry


def _rx_inputs(p, k=0):
    pins = [to_board(p, k, x, y) for x, y in p.pin_xy(k)]
    gnd = [to_board(p, k, x, y) for x, y in p.ground_xy(k)]
    return pins, gnd


def rx_split(p, k=0):
    """ADR-0032/0033: (front, adc) placements; J2 sits at plate_h / 2 in physical Y on both boards."""
    pins, gnd = _rx_inputs(p, k)
    yc = p.plate_h / 2 + p.mod_ear
    yc_adc = yc - p.adc_trim
    b2b = (p.slot_centre(k) - p.mod_x0(k), yc)
    front, adc, _ = split(pins, gnd, b2b)
    adc.parts["J2"].fixed = (b2b[0], yc_adc)
    return (place_front(front, keepouts(p, k), p.mod_w, p.mod_h, b2b),
            place_adc(adc, adc_keepouts(p, k), p.mod_w, p.adc_h, (b2b[0], yc_adc)))


def tx(p):
    cx = p.tx_pcb_in
    pins = [(cx, p.border + (s + 0.5) * p.row_pitch + p.mod_ear) for s in range(p.rows)]
    gnd = [(cx, y + p.mod_ear) for _, y in p.tx_tabs()]
    c = tx_board(pins, gnd)
    pl = Placer(p.tx_pcb_w, p.mod_h, tx_keepouts(p), max_under_bar=p.standoff_h - 0.3)
    return _run(c, pl, {"connector": (cx + p.tx_bar_w / 2 + 4.25, p.mod_h / 2)})


def carrier(p):
    return place_carrier(carrier_circuit(p), p)


def _run(c, pl, anchors, fixed_rot=None, ics_first=False):
    placed, failed, fixed_rot = {}, [], fixed_rot or {}
    links = {}
    for net, pins in c.nets.items():
        if net in PLANE_NETS or len(pins) < 2:
            continue
        for ref, pin in pins:
            for oref, opin in pins:
                if oref != ref:
                    links.setdefault(ref, []).append((pin, oref, opin))
    # Place ICs/connectors before surrounding passives so 0402s never crowd ICs out of their anchors.
    if ics_first:
        key = lambda part: (0 if part.fixed else (1 if part.ref[0] in "JU" else (2 if part.ref[0] == "D" else 3)),
                            next(i for i, g in enumerate(ORDER) if part.group.startswith(g)),
                            part.group, part.ref)
    else:
        key = lambda part: (next(i for i, g in enumerate(ORDER) if part.group.startswith(g)),
                            part.group, 0 if part.ref[0] in "JU" else 1, part.ref)
    for part in sorted(c.parts.values(), key=key):
        if part.fixed:
            x, y = part.fixed
            cw, ch = pl.court(part.kind)
            rot = fixed_rot.get(part.ref, 0)
            a, b = (ch, cw) if rot in (90, 270) else (cw, ch)
            pl.take(part.side, Rect(x - a / 2, y - b / 2, x + a / 2, y + b / 2))
            placed[part.ref] = (x, y, rot, part.side)
            continue
        if part.ref in fixed_rot:
            ax, ay = anchors.get(part.group, (pl.w / 2, pl.h / 2))
            res = pl.place(part.side, part.kind, ax, ay, rots=(fixed_rot[part.ref],))
            if res:
                placed[part.ref] = (*res, part.side)
            else:
                failed.append(part.ref)
            continue
        g_ax, g_ay = anchors.get(part.group, (pl.w / 2, pl.h / 2))
        same_side = [(pin, *_pad_xy(c.parts[oref].kind, *placed[oref], opin))
                     for pin, oref, opin in links.get(part.ref, [])
                     if oref in placed and c.parts[oref].side == part.side]
        targets = [(pin, *_pad_xy(c.parts[oref].kind, *placed[oref], opin))
                   for pin, oref, opin in links.get(part.ref, []) if oref in placed]
        if same_side and part.ref[0] not in "JUD":
            tx = sum(x for _, x, _ in same_side) / len(same_side)
            ty = sum(y for _, _, y in same_side) / len(same_side)
            w_ss = 0.35 if part.group.startswith("in") else (0.50 if part.group.startswith("bp") else 0.75)
            ax, ay = w_ss * tx + (1 - w_ss) * g_ax, w_ss * ty + (1 - w_ss) * g_ay
        elif targets and part.ref[0] not in "JUD":
            ax = 0.5 * sum(tx for _, tx, _ in targets) / len(targets) + 0.5 * g_ax
            ay = 0.5 * sum(ty for _, _, ty in targets) / len(targets) + 0.5 * g_ay
        else:
            ax, ay = g_ax, g_ay
        # Score rotation against placed targets OR neighbor stage anchors (so ICs orient toward their signal flow).
        rot_targets = targets or [(pin, *anchors[c.parts[oref].group])
                                  for pin, oref, _ in links.get(part.ref, [])
                                  if c.parts[oref].group in anchors]
        score_fn = (lambda x, y, rot: sum(
            abs(_pad_xy(part.kind, x, y, rot, part.side, pin)[0] - tx)
            + abs(_pad_xy(part.kind, x, y, rot, part.side, pin)[1] - ty)
            for pin, tx, ty in rot_targets)) if rot_targets else None
        res = pl.place(part.side, part.kind, ax, ay, score_fn=score_fn)
        if res:
            placed[part.ref] = (*res, part.side)
        else:
            failed.append(part.ref)
    return c, placed, failed
