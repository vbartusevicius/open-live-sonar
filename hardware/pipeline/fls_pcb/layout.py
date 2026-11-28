"""Mechanical keep-outs from fls_mech/params.py and a greedy placer (pure Python, no KiCad needed).

Board coordinates (mm): X = plate X − module X0, Y = plate Y + ear, so the board spans 0..mod_w × 0..mod_h.
"""

from dataclasses import dataclass
import math

from .footprints import PARTS


@dataclass
class Rect:
    x0: float
    y0: float
    x1: float
    y1: float
    why: str = ""

    def hits(self, o) -> bool:
        return self.x0 < o.x1 and o.x0 < self.x1 and self.y0 < o.y1 and o.y0 < self.y1


def to_board(p, k, x, y):
    return x - p.mod_x0(k), y + p.mod_ear


def to_adc(p, k, x, y):
    return x - p.mod_x0(k), y + p.mod_ear - p.adc_trim


def keepouts(p, k=0) -> dict:
    """Per side: list of Rect where no part may sit; 'tall' = strips where parts above the bar clearance may not sit."""
    out = {"F": [], "B": [], "tall": []}
    w = p.mod_w
    for y in p.rib_lines():
        _, yb = to_board(p, k, 0, y)
        h = p.rib_w / 2 + 0.5
        out["F"].append(Rect(-1, yb - h, w + 1, yb + h, "rib"))
    for x, y in p.posts(k):
        xb, yb = to_board(p, k, x, y)
        for s in ("F", "B"):
            out[s].append(Rect(xb - 4, yb - 4, xb + 4, yb + 4, "post"))
    r = (p.standoff_d + 1.0) / 2
    for x, y in p.standoffs(k):
        xb, yb = to_board(p, k, x, y)
        out["B"].append(Rect(xb - r, yb - r, xb + r, yb + r, "standoff"))
    c = p.slot_centre(k) - p.mod_x0(k)
    for s in (-1, 1):
        x = c + s * p.post_dx
        out["tall"].append(Rect(x - p.stiff_w / 2 - 0.5, -1, x + p.stiff_w / 2 + 0.5, p.mod_h + 1, "under bar"))
    return out


def adc_keepouts(p, k=0) -> dict:
    """ADC board: inner rib-line standoff landings + post clearance holes (when full height) on both faces; 'tall' = under bars."""
    out = {"F": [], "B": [], "tall": []}
    r = (p.standoff_d + 1.0) / 2
    for x, y in p.adc_standoffs(k):
        xb, yb = to_adc(p, k, x, y)
        for s in ("F", "B"):
            out[s].append(Rect(xb - r, yb - r, xb + r, yb + r, "standoff"))
    if p.adc_trim < p.mod_ear - p.post_y + (p.standoff_d + 0.8) / 2:
        rp = (p.standoff_d + 0.8) / 2 + 0.8
        for x, y in p.posts(k):
            xb, yb = to_adc(p, k, x, y)
            for s in ("F", "B"):
                out[s].append(Rect(xb - rp, yb - rp, xb + rp, yb + rp, "post"))
    c = p.slot_centre(k) - p.mod_x0(k)
    for s in (-1, 1):
        x = c + s * p.post_dx
        out["tall"].append(Rect(x - p.stiff_w / 2 - 0.5, -1, x + p.stiff_w / 2 + 0.5, p.adc_h + 1, "under bar"))
    return out


def tx_keepouts(p) -> dict:
    out = {"F": [], "B": [], "tall": []}
    cx = p.tx_pcb_in
    tx_x0 = p.tx_x0 + p.tx_w / 2 - p.tx_pcb_in
    for _, y in ((0, -p.post_y), (0, p.plate_h + p.post_y)):
        yb = y + p.mod_ear
        for s in ("F", "B"):
            out[s].append(Rect(cx - 4, yb - 4, cx + 4, yb + 4, "post"))
    r = (p.standoff_d + 1.0) / 2
    for x, y in p.tx_standoffs():
        xb, yb = x - tx_x0, y + p.mod_ear
        out["B"].append(Rect(xb - r, yb - r, xb + r, yb + r, "standoff"))
    for s in (-1, 1):                                    # vertical ribs on the front
        out["F"].append(Rect(cx + s * 3.5 - p.rib_w / 2 - 0.5, 0, cx + s * 3.5 + p.rib_w / 2 + 0.5, p.mod_h, "rib"))
    out["tall"].append(Rect(cx - p.tx_bar_w / 2 - 0.5, -1, cx + p.tx_bar_w / 2 + 0.5, p.mod_h + 1, "under bar"))
    return out


def to_carrier(p, x: float, y: float) -> tuple:
    """Map CAD (X right, Y up, Z lid) to KiCad (X right on F.Cu, Y down): +Y_cad sits at top (y=0), +X_cad on right of B.Cu."""
    _, _, cx1, cy1, _ = p.carrier_rect
    return round(cx1 - x, 4), round(cy1 - y, 4)


def from_carrier(p, xb: float, yb: float) -> tuple:
    _, _, cx1, cy1, _ = p.carrier_rect
    return cx1 - xb, cy1 - yb


def carrier_dims(p) -> tuple:
    cx0, cy0, cx1, cy1, cr = p.carrier_rect
    return round(cx1 - cx0, 4), round(cy1 - cy0, 4), round(cr, 4)


def hv_box(p) -> tuple:
    _, h, _ = carrier_dims(p)
    return (0.6, round(h - 28.3, 4), 22.8, round(h - 4.4, 4))


def gnd_plane_poly(p) -> list:
    """Solid In1.Cu GND L-polygon staying 0.35 mm inside rectangular edges and >= 1.35 mm outside HV zone."""
    w, h, _ = carrier_dims(p)
    _, _, hx1, _ = hv_box(p)
    fx, fy, m = round(hx1 + 1.35, 3), round(h - (57.5 if p.n_modules > 1 else 49.6), 3), 0.35
    return [(m, m), (round(w - m, 3), m), (round(w - m, 3), round(h - m, 3)),
            (fx, round(h - m, 3)), (fx, fy), (m, fy)]


def carrier_cutouts(p) -> list:
    return []


def carrier_keepouts(p) -> dict:
    w, h, _ = carrier_dims(p)
    out = {"F": [], "B": [], "tall_F": [], "tall_B": []}
    for x, y in p.carrier_mounts():
        xb, yb = to_carrier(p, x, y)
        for s in ("F", "B"):
            out[s].append(Rect(xb - 3.1, yb - 3.1, xb + 3.1, yb + 3.1, "standoff"))
    rx0, ry0, rx1, ry1, rr = p.ring_inner
    ix0, iy0 = to_carrier(p, rx1 - 0.1, ry1 - 0.2)
    ix1, iy1 = to_carrier(p, rx0 + 0.1, ry0 + 0.2)
    out["B"].extend([Rect(-1.0, -1.0, ix0, h + 1.0, "spigot"), Rect(ix1, -1.0, w + 1.0, h + 1.0, "spigot"),
                     Rect(-1.0, -1.0, w + 1.0, iy0, "spigot"), Rect(-1.0, iy1, w + 1.0, h + 1.0, "spigot")])
    rc = max(0.5, rr - 0.3)
    for i in range(6):
        ya, yb_ = i * 1.0, (i + 1) * 1.0
        dx = rc - math.sqrt(max(0.0, rc * rc - (rc - ya) ** 2))
        if dx > 0.1:
            out["B"].extend([Rect(ix0, iy0 + ya, ix0 + dx, iy0 + yb_, "spigot"),
                             Rect(ix1 - dx, iy0 + ya, ix1, iy0 + yb_, "spigot"),
                             Rect(ix0, iy1 - yb_, ix0 + dx, iy1 - ya, "spigot"),
                             Rect(ix1 - dx, iy1 - yb_, ix1, iy1 - ya, "spigot")])
    for k in range(p.n_modules):
        for sgn in (-1, 1):
            bx, _ = to_carrier(p, p.slot_centre(k) + sgn * p.post_dx, 0.0)
            out["tall_F"].append(Rect(bx - p.stiff_w / 2 - 0.5, -1.0, bx + p.stiff_w / 2 + 0.5, h + 1.0, "under bar"))
    wx, wy = to_carrier(p, (rx0 + rx1) / 2 - 20.0, ry0 + 14.0)
    rn = p.wetlink_nut_clr / 2 + 0.3
    out["tall_B"].append(Rect(wx - rn, wy - rn, wx + rn, wy + rn, "wetlink_nut"))
    sx0, sy0, _, sx1, sy1, _ = p.strain_relief_box()
    sbx0, sby0 = to_carrier(p, sx1, sy1)
    sbx1, sby1 = to_carrier(p, sx0, sy0)
    out["tall_B"].append(Rect(sbx0 - 0.3, sby0 - 0.3, sbx1 + 0.3, sby1 + 0.3, "cat6_strain_relief"))
    scx, scy, sy_sock = p.sodimm_xy
    sbx, sby = to_carrier(p, scx, scy)
    _, sby_sock = to_carrier(p, scx, sy_sock)
    for sgn in (-1, 1):
        ax0 = sbx + sgn * 32.3 - 2.6
        out["B"].append(Rect(ax0, sby_sock - 5.2, ax0 + 5.2, sby_sock + 25.4, "sodimm_latch"))
    out["tall_B"].append(Rect(sbx - p.i5_w / 2 - 0.5, sby_sock + 5.2,
                              sbx + p.i5_w / 2 + 0.5, sby + p.i5_h / 2 + 0.5, "under_sodimm"))
    return out


def board_holes(name: str, p, k: int = 0) -> list:
    """Exact (x, y, dia_mm) through-board cutouts matching dummies.py (SMT standoffs on B.Cu of front/tx are not drilled)."""
    if name == "rx-front-32":
        return [(*to_board(p, k, x, y), p.screw_hole_d) for x, y in p.posts(k)]
    if name == "rx-adc-32":
        return ([(*to_adc(p, k, x, y), p.standoff_d + 0.8) for x, y in p.posts(k)]
                + [(*to_adc(p, k, x, y), 2.4) for x, y in p.adc_standoffs(k)])
    if name == "tx-board":
        cx = p.tx_pcb_in
        return [(cx, -p.post_y + p.mod_ear, p.screw_hole_d), (cx, p.plate_h + p.post_y + p.mod_ear, p.screw_hole_d)]
    if name.startswith("carrier"):
        return [(*to_carrier(p, x, y), 2.7) for x, y in p.carrier_mounts()]
    if name == "pocket-poe":
        return [(3.5, 3.5, 2.7), (66.5, 3.5, 2.7), (3.5, 44.5, 2.7), (66.5, 44.5, 2.7)]
    return []


class Placer:
    def __init__(self, w, h, keep, max_under_bar, edge=0.5, cell=2.0, court_pad=None):
        self.w, self.h, self.keep, self.hmax, self.edge, self.cell = w, h, keep, max_under_bar, edge, cell
        self.court_pad = court_pad or {}
        self.grid = {"F": {}, "B": {}}

    def court(self, kind: str) -> tuple:
        cw, ch = PARTS[kind]["court"]
        px, py = self.court_pad.get(kind, (0.0, 0.0))
        return cw + 2 * px, ch + 2 * py

    def _cells(self, r):
        for i in range(int(r.x0 // self.cell), int(r.x1 // self.cell) + 1):
            for j in range(int(r.y0 // self.cell), int(r.y1 // self.cell) + 1):
                yield i, j

    def free(self, side, r, height) -> bool:
        if r.x0 < self.edge or r.y0 < self.edge or r.x1 > self.w - self.edge or r.y1 > self.h - self.edge:
            return False
        if any(r.hits(k) for k in self.keep[side]):
            return False
        if side == "B" and height > self.hmax and any(r.hits(k) for k in self.keep["tall"]):
            return False
        return not any(r.hits(o) for c in self._cells(r) for o in self.grid[side].get(c, ()))

    def take(self, side, r):
        for c in self._cells(r):
            self.grid[side].setdefault(c, []).append(r)

    def place(self, side, kind, ax, ay, step=0.4, reach=60.0, score_fn=None, rots=(0, 90, 180, 270)):
        cw, ch = self.court(kind)
        height = PARTS[kind]["height"]
        n = 0
        while n * step <= reach:                          # square rings around the anchor
            d = n * step
            ring = [(ax + dx, ay + dy) for dx in (-d, d) for dy in frange(-d, d, step)] + \
                   [(ax + dx, ay + dy) for dy in (-d, d) for dx in frange(-d + step, d - step, step)] if d else [(ax, ay)]
            best = None
            for x, y in ring:
                for rot in rots:
                    a, b = (ch, cw) if rot in (90, 270) else (cw, ch)
                    r = Rect(x - a / 2, y - b / 2, x + a / 2, y + b / 2)
                    if self.free(side, r, height):
                        if score_fn is None:
                            self.take(side, r)
                            return x, y, rot
                        sc = score_fn(x, y, rot)
                        if best is None or sc < best[0]:
                            best = (sc, x, y, rot, r)
            if best is not None:
                _, x, y, rot, r = best
                self.take(side, r)
                return x, y, rot
            n += 1
        return None


def frange(a, b, s):
    out, v = [], a
    while v <= b + 1e-9:
        out.append(v)
        v += s
    return out
