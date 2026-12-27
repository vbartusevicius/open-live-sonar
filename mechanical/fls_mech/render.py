"""Previews as SVG only: exploded hidden-line view coloured by maker.

The legacy filled 2D section renderer (`section_svg` / `cut_faces` / `render_all`) lived here before ADR-0041
archived the stake head; the surviving 4x64 MIMO and pocket-pod CAD use only the HLR exploded view below.
"""

import math
from pathlib import Path

import cadquery as cq
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt                         # noqa: E402
from OCP.HLRAlgo import HLRAlgo_Projector                         # noqa: E402
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape          # noqa: E402

from .makers import MAKERS                                        # noqa: E402

EXPLODE_VIEW = (-1.0, 0.55, -0.9)                  # model axes (Y up): from the side, above, behind


def exploded(parts: list) -> list:
    return [(pt, pt.shape.translate(cq.Vector(0, 0, pt.explode))) for pt in parts]


def _frame(view: tuple) -> tuple:
    n = [v / math.sqrt(sum(c * c for c in view)) for v in view]
    up = (0.0, 1.0, 0.0)
    vx = (up[1] * n[2] - up[2] * n[1], up[2] * n[0] - up[0] * n[2], up[0] * n[1] - up[1] * n[0])
    m = math.sqrt(sum(c * c for c in vx))
    return n, [c / m for c in vx]


def _polyline(edge) -> list:
    e = cq.Edge(edge)
    if e.geomType() == "LINE":
        pts = [e.startPoint(), e.endPoint()]
    else:
        pts = e.positions([i / 24 for i in range(25)])
    return [(p.x, p.y) for p in pts]


def hlr_svg(items: list, path: Path, view: tuple, title: str) -> None:
    n, vx = _frame(view)
    algo = HLRBRep_Algo()
    for _, s in items:
        algo.Add(s.wrapped)
    algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*n), gp_Dir(*vx))))
    algo.Update()
    algo.Hide()
    groups, xs, ys = [], [], []
    for i, (pt, _) in enumerate(items, 1):
        algo.Select(i)
        h = HLRBRep_HLRToShape(algo)
        lines = []
        for comp in (h.VCompound(), h.OutLineVCompound(), h.Rg1LineVCompound()):
            if not comp.IsNull():
                lines += [_polyline(e.wrapped) for e in cq.Shape.cast(comp).Edges()]
        for ln in lines:
            xs += [p[0] for p in ln]
            ys += [-p[1] for p in ln]
        groups.append((pt, lines))
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    pad = 0.04 * max(x1 - x0, y1 - y0)
    vb = (x0 - pad, y0 - pad - 0.12 * (y1 - y0), x1 - x0 + 2 * pad, (y1 - y0) * 1.12 + 2 * pad)
    fs = vb[3] / 45
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb[0]:.2f} {vb[1]:.2f} {vb[2]:.2f} {vb[3]:.2f}" '
           f'width="1600" height="{1600 * vb[3] / vb[2]:.0f}" font-family="Helvetica, Arial, sans-serif">',
           f'<rect x="{vb[0]:.2f}" y="{vb[1]:.2f}" width="{vb[2]:.2f}" height="{vb[3]:.2f}" fill="#ffffff"/>',
           f'<text x="{vb[0] + pad:.2f}" y="{vb[1] + 1.4 * fs:.2f}" font-size="{1.2 * fs:.2f}">{title}</text>']
    for k, (col, lab) in enumerate(MAKERS.values()):
        y = vb[1] + (2.6 + 1.2 * k) * fs
        out.append(f'<rect x="{vb[0] + pad:.2f}" y="{y - 0.8 * fs:.2f}" width="{fs:.2f}" height="{0.8 * fs:.2f}" '
                   f'fill="{col}"/><text x="{vb[0] + pad + 1.4 * fs:.2f}" y="{y:.2f}" font-size="{0.8 * fs:.2f}">'
                   f'{lab}</text>')
    for pt, lines in groups:
        d = " ".join("M" + " L".join(f"{x:.2f},{-y:.2f}" for x, y in ln) for ln in lines)
        out.append(f'<path d="{d}" fill="none" stroke="{MAKERS[pt.maker][0]}" stroke-width="1.1" '
                   f'vector-effect="non-scaling-stroke" stroke-linejoin="round"><title>{pt.name}</title></path>')
    path.write_text("\n".join(out + ["</svg>"]), encoding="utf-8")
