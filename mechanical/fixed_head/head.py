#!/usr/bin/env python3
"""Case of the large fixed head: 64 receivers, one curved sender, eight rx8 boards, LED-wall card, tx1. Draft, nothing was printed or wetted.

python3 mechanical/fixed_head/head.py build/head   (needs cadquery) writes one STL per part, head.step and sizes.json
Axes in mm: x along the row, y up, z forwards into the river; z = 0 is the front of the receivers.
"""
import json
import sys
from pathlib import Path

import cadquery as cq
import numpy as np

N, PITCH, STRIP, KERF, TALL, THICK, FRONT, FOAM = 64, 3.8, 3.3, .4, 23., 5., 1.45, 3.       # ceramics, see sim/head
SENDER_Y, SENDER_R, SENDER_N = 33., 34., 8                                                  # ring radius of the curved sender, 50 degrees of arc
IN_X, BOTTOM, TOP, REAR, WALL, FACE = 127., -14.5, 49., -131., 3., 9.45                     # inside of the case
BOARD_Y, BOARD_Z, DECK_Y = -6., -17., 19.                                                   # receiver boards; upper deck
POLE = 20.


def box(x0, x1, y0, y1, z0, z1): return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def screws():
    """Lid screws round the rim."""
    x, z0, z1 = IN_X + 6, REAR - 6, -2.5; return [(a, z) for z in (z0, ) for a in np.linspace(-x + 4, x - 4, 6)] + [(s * x, z) for s in (-1, 1) for z in (-108, -72, -36)] + [(a, z1) for a in np.linspace(-x + 4, x - 4, 6)]


def arc(r0, r1, half, y0, y1):
    """Piece of a ring standing on the sender's axis, front at z = 0 plus the bulge."""
    t = np.radians(np.linspace(-half, half, 25)); p = [(r1 * np.sin(a), r1 * np.cos(a)) for a in t] + [(r0 * np.sin(a), r0 * np.cos(a)) for a in t[::-1]]
    c = SENDER_R * np.cos(np.radians(25)); return cq.Workplane("XZ").polyline([(x, z - c) for x, z in p]).close().extrude(-(y1 - y0)).translate((0, y0, 0))


def parts():
    P = {}; L = N * PITCH / 2; x = IN_X + WALL; rim = 9.
    tub = box(-x, x, BOTTOM - WALL, TOP, REAR - WALL, 0).cut(box(-IN_X, IN_X, BOTTOM, TOP + 1, REAR, -FACE))
    flange = box(-x - rim, x + rim, TOP - 5, TOP, REAR - WALL - rim, 2).cut(box(-IN_X, IN_X, TOP - 6, TOP + 1, REAR, -FACE)); tub = tub.union(flange)
    groove = box(-x - 1.6, x + 1.6, TOP - 2.1, TOP + 1, REAR - WALL - 1.6, -1.4 - 3).cut(box(-x + .9, x - .9, TOP - 3, TOP + 2, REAR - WALL + .9, -6.9)); tub = tub.cut(groove)
    tub = tub.cut(box(-L - 1, L + 1, -TALL / 2 - 1, TALL / 2 + 1, -FACE - 1, 1)).cut(arc(SENDER_R - 12, SENDER_R + 20, 27.2, SENDER_Y - 12.3, SENDER_Y + 12.3))
    for a, z in screws(): tub = tub.cut(cq.Workplane("XZ").center(a, z).circle(1.6).extrude(-30).translate((0, TOP - 6, 0)))
    for s in (-95, 95): tub = tub.cut(cq.Workplane("XY").center(s, 30).circle(8).extrude(20).translate((0, 0, REAR - 12)))
    for a in np.linspace(-110.25, 110.25, 8):                                                  # posts under the two screws of every receiver board
        for e in (-12.3, 12.3): tub = tub.union(box(a + e - 2.6, a + e + 2.6, BOTTOM, BOARD_Y - 1.6, BOARD_Z - 84.6 - 2.6, BOARD_Z - 84.6 + 2.6))
    tub = tub.union(box(-IN_X, IN_X, BOTTOM, BOARD_Y - 1.6, BOARD_Z - 9, BOARD_Z - 6))         # front support rail
    for s in (-1, 1): tub = tub.union(box(*sorted((s * IN_X, s * (IN_X - 2.2))), BOTTOM, DECK_Y - 3, REAR, -FACE))
    tub = tub.union(box(-26, 26, BOTTOM - WALL - 6, BOTTOM - WALL, -95, -45)); P["tub"] = tub.cut(box(-14, 14, BOTTOM - WALL - 7, BOTTOM - WALL - 2.5, -96, -44))
    lid = box(-x - rim, x + rim, TOP, TOP + 4, REAR - WALL - rim, 2)
    for a, z in screws(): lid = lid.cut(cq.Workplane("XZ").center(a, z).circle(1.7).extrude(-10).translate((0, TOP - 2, 0)))
    P["lid"] = lid; P["seal"] = box(-x - 1.2, x + 1.2, TOP - 2, TOP, REAR - WALL - 1.2, -4.8).cut(box(-x + 1.2, x - 1.2, TOP - 3, TOP + 1, REAR - WALL + 1.2, -6.6))
    P["screws"] = cq.Workplane("XY").newObject([cq.Workplane("XZ").center(a, z).circle(2.9).extrude(-2).translate((0, TOP + 4, 0)).val() for a, z in screws()]).combine()
    P["deck"] = box(-IN_X + .3, IN_X - .3, DECK_Y - 3, DECK_Y, -113, -FACE - 5)
    rx, cut = [], []
    for i in range(N):
        c = -L + PITCH * (i + .5); h = (STRIP - KERF) / 2
        for s in (-1, 1): rx.append(box(*sorted((c + s * KERF / 2, c + s * (KERF / 2 + h))), -TALL / 2, TALL / 2, -FRONT - THICK, -FRONT))
    P["receivers"] = cq.Workplane("XY").newObject([cq.Compound.makeCompound([q.val() for q in rx])])
    P["receiver filler"] = box(-L - .9, L + .9, -TALL / 2 - .9, TALL / 2 + .9, -FRONT - THICK + .3, -FRONT - .3).cut(P["receivers"])
    P["receiver front"] = box(-L - 1, L + 1, -TALL / 2 - 1, TALL / 2 + 1, -FRONT, 0); P["receiver back foam"] = box(-L - 1, L + 1, -TALL / 2 - 1, TALL / 2 + 1, -FRONT - THICK - FOAM, -FRONT - THICK)
    a = 25; r = SENDER_R; P["sender front"] = arc(r - FRONT, r, a + 2, SENDER_Y - 12.2, SENDER_Y + 12.2); P["sender back foam"] = arc(r - FRONT - THICK - FOAM, r - FRONT - THICK, a + 1, SENDER_Y - 12.2, SENDER_Y + 12.2)
    step = 2 * a / SENDER_N; tx = []; c0 = r * np.cos(np.radians(25))
    for i in range(SENDER_N):
        for s in (-.25, .25): tx.append(box(-.72, .72, SENDER_Y - 11.5, SENDER_Y + 11.5, r - FRONT - THICK, r - FRONT - .05).rotate((0, 0, 0), (0, 1, 0), -a + step * (i + .5 + s)).translate((0, 0, -c0)))
    P["sender"] = cq.Workplane("XY").newObject([cq.Compound.makeCompound([q.val() for q in tx])])
    gl = lambda s: cq.Workplane("XY").polygon(6, 24).extrude(-6).faces("<Z").workplane().circle(9).extrude(12).translate((s, 30, REAR - WALL))
    P["glands"] = gl(-95).union(gl(95)); cab = lambda s, r: cq.Workplane("XY").center(s, 30).circle(r).extrude(-75).translate((0, 0, REAR - 2))
    P["network cable"], P["battery cable"] = cab(-95, 3), cab(95, 3.5)
    # saddle on the pole: a fork under the case, one hinge bolt, one clamp bolt in a slotted plate sets the tilt
    y = BOTTOM - WALL - 6; T = P["tub"]; fork = box(-13.5, 13.5, y - 20, y + 3.4, -94, -46).cut(box(-10.4, 10.4, y - 21, y - 3, -95, -45)); P["fork"] = fork.cut(cq.Workplane("YZ").center(y - 13, -70).circle(3.1).extrude(60, both=True))
    pole = cq.Workplane("XY").circle(POLE / 2).circle(POLE / 2 - 2).extrude(520, both=True); tilt = lambda w: w.rotate((0, 0, 0), (1, 0, 0), 18.).translate((0, y - 27, -70))
    P["pole"] = tilt(pole); sad = box(-10, 10, -2, 22, -24, 24).union(cq.Workplane("XY").circle(15).extrude(24, both=True)).cut(cq.Workplane("XY").circle(10.1).extrude(60, both=True)).cut(box(-1.2, 1.2, -20, 0, -60, 60)); P["clamp"] = tilt(sad)
    P["tilt bolt"] = cq.Workplane("YZ").center(y - 13, -70).circle(3).extrude(18, both=True).union(cq.Workplane("YZ").center(y - 13, -70).polygon(6, 11.5).extrude(5).translate((14, 0, 0))).union(cq.Workplane("YZ").center(y - 13, -70).polygon(6, 11.5).extrude(5).translate((-19, 0, 0)))
    return P


if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); P = parts(); asm = cq.Assembly(); size = {}
    for n, w in P.items(): cq.exporters.export(w, str(out / f"{n.replace(' ', '-')}.stl"), tolerance=.05, angularTolerance=.2); asm.add(w, name=n.replace(" ", "-")); v = w.val().Volume() if len(w.vals()) == 1 else sum(q.Volume() for q in w.vals()); size[n] = round(v / 1000, 1)
    asm.save(str(out / "head.step")); b = P["tub"].val().BoundingBox(); rho = {"tub": 1.07, "lid": 1.07, "deck": 1.07, "receivers": 7.5, "sender": 7.5, "glands": 1.2, "receiver front": 1.2, "screws": 7.8}
    grams = sum(size[k] * q for k, q in rho.items()) + 8 * 35 + 110 + 45 + 150; x = IN_X + WALL; wet = (2 * x) * (TOP + 4 - BOTTOM + WALL) * (WALL - REAR) / 1e6 + .15
    print(json.dumps(dict(case_mm=[round(b.xlen), round(TOP + 4 - b.ymin), round(b.zlen)], mass_kg=round(grams / 1000, 2), lifts_kg=round(wet, 2)))); (out / "sizes.json").write_text(json.dumps(size))
