#!/usr/bin/env python3
"""Render realistic layer SVGs (sibling style + standoff/DRC/unrouted markers) and 3D GLBs (pcb container).

    docker compose run --rm -T pcb hardware/pipeline/export_views.py      # → build/pcb/v2-1row-120deg/views/<board>/
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

import pcbnew

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "hardware" / "pipeline"), str(ROOT / "mechanical")]

from fls_mech.params import for_channels  # noqa: E402
from fls_pcb.layout import to_adc, to_board, to_carrier  # noqa: E402

RENDER_CHECK = bool(os.environ.get("FLS_RENDER_CHECK"))
SVG_ZOOM = 2.25
MARGIN, HEADER = 3.0, 4.0
IGNORED = {"lib_footprint_issues", "lib_footprint_mismatch"}

MASK, MASK_COPPER = "#1d5c33", "#2f8a4a"
INNER_BG, INNER_COPPER = "#0f1712", "#b87333"
PAD, HOLE, SILK = "#d9b34a", "#0a0a0a", "#f2f2f2"
STANDOFF, KEEPOUT = "#b5873a", "#999999"
ERROR, OK_TEXT = "#ff2a2a", "#3ddc84"
INNER = {4: [("inner1-gnd", pcbnew.In1_Cu), ("inner2-power", pcbnew.In2_Cu)],
         6: [("inner1-gnd", pcbnew.In1_Cu), ("inner2-signal", pcbnew.In2_Cu),
             ("inner3-signal", pcbnew.In3_Cu), ("inner4-power", pcbnew.In4_Cu)]}

LIB3D = "/usr/share/kicad/3dmodels"
MODELS = {                         # official KiCad models; parts without one render as bare pads
    "r0402": "Resistor_SMD.3dshapes/R_0402_1005Metric.step",
    "c0402": "Capacitor_SMD.3dshapes/C_0402_1005Metric.step",
    "c0603": "Capacitor_SMD.3dshapes/C_0603_1608Metric.step",
    "r0805": "Resistor_SMD.3dshapes/R_0805_2012Metric.step",
    "c0805": "Capacitor_SMD.3dshapes/C_0805_2012Metric.step",
    "qfn10_2x2": "Package_DFN_QFN.3dshapes/QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm.step",
    "vssop10": "Package_SO.3dshapes/VSSOP-10_3x3mm_P0.5mm.step",
    "soic8": "Package_SO.3dshapes/SOIC-8_3.9x4.9mm_P1.27mm.step",
    "soic8_ep": "Package_SO.3dshapes/SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm.step",
    "sot23_3": "Package_TO_SOT_SMD.3dshapes/SOT-23.step",
    "sot23_6": "Package_TO_SOT_SMD.3dshapes/SOT-23-6.step",
    "qfn12_4x4": "Package_DFN_QFN.3dshapes/QFN-12-1EP_4x4mm_P0.8mm_EP2.65x2.65mm.step",
    "x2qfn8_15x15": "Package_DFN_QFN.3dshapes/UQFN-8_1.5x1.5mm_P0.5mm.step",
    "qfn16_2x2": "Package_DFN_QFN.3dshapes/QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm.step",
    "qfn16_35x4": "Package_DFN_QFN.3dshapes/QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm.step",
    "tssop14": "Package_SO.3dshapes/TSSOP-14_4.4x5mm_P0.65mm.step",
    "sot23_5": "Package_TO_SOT_SMD.3dshapes/SOT-23-5.step",
    "qfn32_4x4": "Package_DFN_QFN.3dshapes/QFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm.step",
    "tqfp32_5x5": "Package_QFP.3dshapes/TQFP-32_5x5mm_P0.5mm.step",
    "qfn32_5x5": "Package_DFN_QFN.3dshapes/QFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm.step",
    "b2b_50": "Connector_Molex.3dshapes/Molex_SlimStack_54722-0504_2x25_P0.50mm_Vertical.step",
    "pogo": "Connector_Pin.3dshapes/Pin_D1.0mm_L10.0mm.step",
    "pogo_edge": "Connector_Pin.3dshapes/Pin_D1.0mm_L10.0mm.step",
    "jst_xh_2": "Connector_JST.3dshapes/JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical.step",
    "jst_xh_4": "Connector_JST.3dshapes/JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical.step",
}
SCALE = {"pogo": (1.0, 1.0, 0.33), "pogo_edge": (1.0, 1.0, 0.33)}  # 10 mm pin model shown at the 3.3 mm spring-pin height
POSE = {"jst_xh_2": ((0.0, 1.25, 0.0), (0.0, 0.0, 90.0)),
        "jst_xh_4": ((0.0, 3.75, 0.0), (0.0, 0.0, 90.0))}  # model origin is pin 1, pins along +X


def _mm(v) -> float:
    return pcbnew.ToMM(v)


def _outlines(polyset) -> list:
    out = []
    for i in range(polyset.OutlineCount()):
        rings = [polyset.Outline(i)] + [polyset.Hole(i, h) for h in range(polyset.HoleCount(i))]
        out.append([[(_mm(r.CPoint(k).x), _mm(r.CPoint(k).y)) for k in range(r.PointCount())] for r in rings])
    return out


def _item_shapes(item, layer) -> list:
    ps = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(ps, layer, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
    return _outlines(ps)


class SvgCanvas:
    def __init__(self, bounds, mirror: bool, background: str):
        self.x0, self.y0, self.x1, self.y1 = bounds
        self.mirror, self.bg = mirror, background
        self.w = self.x1 - self.x0 + 2 * MARGIN
        self.h = self.y1 - self.y0 + 2 * MARGIN + HEADER
        self.els = []

    def pt(self, x: float, y: float) -> tuple:
        sx = (self.x1 - x) if self.mirror else (x - self.x0)
        return sx + MARGIN, y - self.y0 + MARGIN + HEADER

    def shape(self, rings, fill: str, opacity: float = 1.0) -> None:
        d = " ".join("M " + " L ".join(f"{self.pt(*p)[0]:.3f} {self.pt(*p)[1]:.3f}" for p in ring) + " Z"
                     for ring in rings if len(ring) > 2)
        if d:
            self.els.append(f'<path d="{d}" fill="{fill}" fill-opacity="{opacity:.2f}" fill-rule="evenodd"/>')

    def circle(self, x: float, y: float, r: float, fill=None, stroke=None, width: float = 0.15,
               dash: str = None, opacity: float = 1.0) -> None:
        cx, cy = self.pt(x, y)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        op = f' fill-opacity="{opacity:.2f}" stroke-opacity="{opacity:.2f}"' if opacity < 1.0 else ""
        self.els.append(f'<circle cx="{cx:.3f}" cy="{cy:.3f}" r="{r:.3f}" fill="{fill or "none"}" '
                        f'stroke="{stroke or "none"}" stroke-width="{width:.3f}"{da}{op}/>')

    def line(self, pts, stroke: str, width: float, closed: bool = False, dash: str = None, opacity: float = 1.0) -> None:
        if len(pts) < 2:
            return
        d = "M " + " L ".join(f"{self.pt(*p)[0]:.3f} {self.pt(*p)[1]:.3f}" for p in pts) + (" Z" if closed else "")
        da = f' stroke-dasharray="{dash}"' if dash else ""
        op = f' stroke-opacity="{opacity:.2f}"' if opacity < 1.0 else ""
        self.els.append(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{width:.3f}" '
                        f'stroke-linecap="round"{da}{op}/>')

    def text(self, x: float, y: float, s: str, fill: str, size: float, absolute: bool = False,
             anchor: str = "start") -> None:
        px, py = (x, y) if absolute else self.pt(x, y)
        self.els.append(f'<text x="{px:.3f}" y="{py:.3f}" font-family="DejaVu Sans, sans-serif" '
                        f'font-size="{size:.2f}" text-anchor="{anchor}" fill="{fill}">{escape(s)}</text>')

    def save(self, path: Path) -> None:
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w * SVG_ZOOM:.1f}mm" '
               f'height="{self.h * SVG_ZOOM:.1f}mm" viewBox="0 0 {self.w:.3f} {self.h:.3f}">'
               f'<rect width="100%" height="100%" fill="{self.bg}"/>{"".join(self.els)}</svg>')
        path.write_text(svg, encoding="utf-8")


def _drc_status(board, pcb_path: Path) -> tuple:
    with tempfile.TemporaryDirectory() as td:
        rep = Path(td) / "drc.json"
        subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-all", "-o", str(rep),
                        str(pcb_path)], capture_output=True, check=False)
        drc = json.loads(rep.read_text(encoding="utf-8"))
    board.BuildConnectivity()
    conn_unrouted = board.GetConnectivity().GetUnconnectedCount(False)
    unrouted = [[(i["pos"]["x"], i["pos"]["y"]) for i in u["items"]] for u in drc.get("unconnected_items", [])]
    viols = [(v, [(i["pos"]["x"], i["pos"]["y"]) for i in v["items"]])
             for v in drc.get("violations", []) if v.get("type") not in IGNORED and v.get("severity") == "error"]
    warns = sum(1 for v in drc.get("violations", []) if v.get("type") not in IGNORED and v.get("severity") == "warning")
    return max(conn_unrouted, len(unrouted)), len(viols), warns, unrouted, viols


def _flagged_pads(board, pts: list) -> set:
    flagged = set()
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            box = pad.GetBoundingBox()
            if any(box.Contains(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))) for x, y in pts):
                flagged.add(pad.m_Uuid.AsString())
    return flagged


def _standoffs_for(name: str, p) -> dict:
    """Return {'F': [(x, y, bore_r)], 'B': [(x, y, bore_r)]} of standoffs landing on this board."""
    if name == "rx-front-32":
        return {"F": [], "B": [(*to_board(p, 0, x, y), 1.1) for x, y in p.standoffs(0)]}
    if name == "rx-adc-32":
        pts = [(*to_adc(p, 0, x, y), 1.2) for x, y in p.adc_standoffs(0)]
        return {"F": pts, "B": pts}
    if name == "tx-board":
        tx_x0 = p.tx_x0 + p.tx_w / 2 - p.tx_pcb_in
        pts = [(x - tx_x0, y + p.mod_ear, 1.1) for x, y in p.tx_standoffs()]
        return {"F": [], "B": pts}
    if name.startswith("carrier"):
        pc = for_channels(128 if "128" in name else 32)
        pts = [(*to_carrier(pc, x, y), 1.35) for x, y in pc.carrier_mounts()]
        return {"F": pts, "B": pts}
    return {"F": [], "B": []}


def _draw_copper(cv: SvgCanvas, board, layer, color: str, opacity: float = 1.0) -> None:
    for z in board.Zones():
        if not z.GetIsRuleArea() and z.IsOnLayer(layer):
            for rings in _outlines(z.GetFilledPolysList(layer)):
                cv.shape(rings, color, opacity)
    for t in board.GetTracks():
        if t.GetClass() != "PCB_VIA" and t.IsOnLayer(layer):
            for rings in _item_shapes(t, layer):
                cv.shape(rings, color, opacity)


def _draw_vias(cv: SvgCanvas, board, layer, color: str) -> None:
    for v in board.GetTracks():
        if v.GetClass() == "PCB_VIA" and v.IsOnLayer(layer):
            pos = v.GetPosition()
            cv.circle(_mm(pos.x), _mm(pos.y), _mm(v.GetWidth(layer)) / 2, fill=color)
            cv.circle(_mm(pos.x), _mm(pos.y), _mm(v.GetDrillValue()) / 2, fill=HOLE)


def _draw_pads(cv: SvgCanvas, board, layer, flagged: set, color: str = PAD) -> None:
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if not pad.IsOnLayer(layer):
                continue
            fill = ERROR if pad.m_Uuid.AsString() in flagged else color
            for rings in _item_shapes(pad, layer):
                cv.shape(rings, fill)
            if pad.GetDrillSize().x > 0:
                pos = pad.GetPosition()
                cv.circle(_mm(pos.x), _mm(pos.y), _mm(pad.GetDrillSize().x) / 2, fill=HOLE)


def _draw_silk(cv: SvgCanvas, board, layer) -> None:
    items = list(board.GetDrawings()) + [g for fp in board.GetFootprints() for g in (*fp.GraphicalItems(), fp.Reference())]
    for item in items:
        if item.GetLayer() != layer or (hasattr(item, "IsVisible") and not item.IsVisible()):
            continue
        if hasattr(item, "TransformTextToPolySet"):
            ps = pcbnew.SHAPE_POLY_SET()
            item.TransformTextToPolySet(ps, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
            rings_list = _outlines(ps)
        else:
            rings_list = _item_shapes(item, layer)
        for rings in rings_list:
            cv.shape(rings, SILK)


def _draw_courtyards(cv: SvgCanvas, board, flipped: bool, color: str) -> None:
    for fp in board.GetFootprints():
        if fp.IsFlipped() != flipped:
            continue
        fp.BuildCourtyardCaches()
        poly = fp.GetCourtyard(pcbnew.B_CrtYd if flipped else pcbnew.F_CrtYd)
        for rings in _outlines(poly):
            cv.line(rings[0], color, 0.05, closed=True)
        pos = fp.GetPosition()
        cv.text(_mm(pos.x) - 0.6, _mm(pos.y) + 0.3, fp.GetReference(), color, 0.9)


def _draw_keepouts_and_standoffs(cv: SvgCanvas, board, layers: list, standoffs: list, p) -> None:
    for z in board.Zones():
        if z.GetIsRuleArea() and any(z.GetLayerSet().Contains(l) for l in layers):
            for rings in _outlines(z.Outline()):
                cv.line(rings[0], KEEPOUT, 0.06, closed=True, dash="0.35 0.25", opacity=0.55)
    for x, y, bore_r in standoffs:
        cv.circle(x, y, (p.standoff_d + 1.0) / 2, stroke=STANDOFF, width=0.08, dash="0.40 0.25", opacity=0.85)
        cv.circle(x, y, p.standoff_d / 2, fill=STANDOFF, stroke="#e0b868", width=0.10, opacity=0.70)
        cv.circle(x, y, bore_r, fill=HOLE)
        cv.text(x, y + p.standoff_d / 2 + 1.1, "SO", "#e0b868", 0.95, anchor="middle")


def _draw_errors(cv: SvgCanvas, unrouted: list, viols: list) -> None:
    for ends in unrouted:
        cv.line(ends, ERROR, 0.25)
        for x, y in ends:
            cv.circle(x, y, 0.9, stroke=ERROR, width=0.25)
    for _, pts in viols:
        for x, y in pts:
            cv.circle(x, y, 1.2, stroke=ERROR, width=0.30)


def _header(cv: SvgCanvas, name: str, view: str, n_unrouted: int, n_err: int, n_warn: int) -> None:
    ok = n_err == 0 and n_unrouted == 0
    txt = f"{name} {view} | DRC errors {n_err}, warnings {n_warn} | unrouted {n_unrouted}"
    size = min(1.45, (cv.w - 1.6) / (0.58 * len(txt)))
    cv.text(0.8, 2.5, txt, OK_TEXT if ok else ERROR, size, absolute=True)


def render_svgs(board, pcb_path: Path, name: str, out: Path, p) -> None:
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    n_unrouted, n_err, n_warn, unrouted, viols = _drc_status(board, pcb_path)
    flagged = _flagged_pads(board, [pt for _, pts in viols for pt in pts] + [pt for ends in unrouted for pt in ends])
    bb = board.GetBoardEdgesBoundingBox()
    box = (_mm(bb.GetLeft()), _mm(bb.GetTop()), _mm(bb.GetRight()), _mm(bb.GetBottom()))
    ps = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(ps, False)
    outline = _outlines(ps)
    so = _standoffs_for(name, p)

    for view, cu, silk, flipped, side_key in (("front", pcbnew.F_Cu, pcbnew.F_SilkS, False, "F"),
                                              ("back", pcbnew.B_Cu, pcbnew.B_SilkS, True, "B")):
        cv = SvgCanvas(box, flipped, "#202020")
        for rings in outline:
            cv.shape(rings, MASK)
        _draw_copper(cv, board, cu, MASK_COPPER)
        _draw_vias(cv, board, cu, MASK_COPPER)
        _draw_pads(cv, board, cu, flagged)
        _draw_silk(cv, board, silk)
        _draw_keepouts_and_standoffs(cv, board, [cu], so[side_key], p)
        _draw_errors(cv, unrouted, viols)
        _header(cv, name, view, n_unrouted, n_err, n_warn)
        cv.save(out / f"{name}-{view}.svg")

    for view, cu in INNER[board.GetCopperLayerCount()]:
        cv = SvgCanvas(box, False, "#202020")
        for rings in outline:
            cv.shape(rings, INNER_BG)
        _draw_copper(cv, board, cu, INNER_COPPER)
        _draw_vias(cv, board, cu, INNER_COPPER)
        _draw_pads(cv, board, cu, flagged, INNER_COPPER)
        _draw_errors(cv, unrouted, viols)
        _header(cv, name, view, n_unrouted, n_err, n_warn)
        cv.save(out / f"{name}-{view}.svg")

    cv = SvgCanvas(box, False, "#101010")
    for rings in outline:
        cv.shape(rings, "#1a1a1a")
    plane_layers = {z.GetLayer() for z in board.Zones() if not z.GetIsRuleArea()}
    ov_layers = [(pcbnew.B_Cu, "#3d7bff"), (pcbnew.In2_Cu, "#e8c547"),
                 *(([(pcbnew.In1_Cu, "#e08a1e")] if pcbnew.In1_Cu not in plane_layers else [])),
                 (pcbnew.F_Cu, "#ff5a3d")]
    for cu, col in ov_layers:
        if board.IsLayerEnabled(cu):
            for t in board.GetTracks():
                if t.GetClass() != "PCB_VIA" and t.IsOnLayer(cu):
                    for rings in _item_shapes(t, cu):
                        cv.shape(rings, col, 0.75)
            _draw_pads(cv, board, cu, flagged, col)
    _draw_vias(cv, board, pcbnew.F_Cu, "#cfcfcf")
    _draw_courtyards(cv, board, True, "#7fa8ff")
    _draw_courtyards(cv, board, False, "#ffb07f")
    seen_so = list({(round(x, 3), round(y, 3)): (x, y, r) for x, y, r in so["F"] + so["B"]}.values())
    _draw_keepouts_and_standoffs(cv, board, [pcbnew.F_Cu, pcbnew.B_Cu], seen_so, p)
    _draw_errors(cv, unrouted, viols)
    _header(cv, name, "overlay (F red, In2 yel, B blu)", n_unrouted, n_err, n_warn)
    cv.save(out / f"{name}-overlay.svg")


def model(kind: str):
    if kind not in MODELS:
        return None
    p = f"{LIB3D}/{MODELS[kind]}"
    return p if Path(p).exists() else None


def cli(*args) -> None:
    subprocess.run(["kicad-cli", *args], check=True, capture_output=True)


def main() -> None:
    variant = sys.argv[1] if len(sys.argv) > 1 else "v2-1row-120deg"
    pcb = ROOT / "build" / "pcb" / variant
    views_root = pcb / "views"
    p = for_channels(32)
    for routed in sorted(pcb.glob("*/*-routed.kicad_pcb")):
        name = routed.stem.replace("-routed", "")
        p_b = for_channels(128 if "128" in name else 32)
        out = views_root / name
        out.mkdir(parents=True, exist_ok=True)
        board = pcbnew.LoadBoard(str(routed))
        for old in out.glob(f"{name}-*.svg"):
            old.unlink()
        render_svgs(board, routed, name, out, p_b)
        for fp in board.GetFootprints():
            fp.Models().clear()
            path = model(str(fp.GetFPID().GetLibItemName()))
            if path:
                m = pcbnew.FP_3DMODEL()
                m.m_Filename = path
                kind = str(fp.GetFPID().GetLibItemName())
                if kind in SCALE:
                    m.m_Scale = pcbnew.VECTOR3D(*SCALE[kind])
                if kind in POSE:
                    m.m_Offset, m.m_Rotation = (pcbnew.VECTOR3D(*v) for v in POSE[kind])
                fp.Models().push_back(m)
        with3d = routed.parent / f"{name}-3d.kicad_pcb"
        board.Save(str(with3d))
        flags = ["--include-tracks", "--include-pads", "--include-zones", "--include-inner-copper",
                 "--include-soldermask", "--include-silkscreen", "--subst-models", "--force"]
        cli("pcb", "export", "glb", *flags, "-o", str(out / f"{name}.glb"), str(with3d))
        if RENDER_CHECK:
            cli("pcb", "render", "--side", "bottom", "--width", "900", "--height", "900", "-o",
                str(out / f"{name}-check.png"), str(with3d))
        with3d.unlink()
        for ext in (".kicad_pro", ".kicad_prl"):
            with3d.with_suffix(ext).unlink(missing_ok=True)
        print(name, "→", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
