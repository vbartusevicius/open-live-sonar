"""Write a placed circuit as a 4-layer KiCad board (pcbnew API, runs in the fls-pcb container)."""

import json
import math
from pathlib import Path

import pcbnew

from .footprints import PARTS
from .silk import add_board_silk, add_fp_silk, place_silk_refs

MM = pcbnew.FromMM


def _v(x, y):
    return pcbnew.VECTOR2I(MM(x), MM(y))


def _poly(pts):
    chain = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in pts:
        chain.Append(MM(x), MM(y))
    chain.SetClosed(True)
    return chain


def _rect_poly(r):
    return _poly(((r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1)))


def _outline(board, w, h, corner_r=0.0):
    if corner_r <= 0:
        pts = [(0, 0), (w, 0), (w, h), (0, h)]
    else:
        pts = []
        r = corner_r
        for cx, cy, a0, a1 in ((w - r, r, -90, 0), (w - r, h - r, 0, 90), (r, h - r, 90, 180), (r, r, 180, 270)):
            for k in range(17):
                th = math.radians(a0 + (a1 - a0) * k / 16)
                pts.append((cx + r * math.cos(th), cy + r * math.sin(th)))
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(_v(x0, y0)); s.SetEnd(_v(x1, y1))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
        board.Add(s)


def add_board_cutouts(board, cutouts: list) -> None:
    for x0, y0, x1, y1 in cutouts:
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
            s = pcbnew.PCB_SHAPE(board)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(_v(ax, ay)); s.SetEnd(_v(bx, by))
            s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
            board.Add(s)


def _footprint(board, ref, kind, x, y, rot, side, nets_of, show_all_refs=False):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPID(pcbnew.LIB_ID("fls", kind))
    fp.SetReference(ref)
    drill = PARTS[kind].get("drill")
    fp.SetAttributes(pcbnew.FP_THROUGH_HOLE if drill else pcbnew.FP_SMD)
    for pd in PARTS[kind]["pads"]:
        name, px, py, w, h = pd[:5]
        pdrill = pd[5] if len(pd) > 5 else drill              # per-pad drill for mixed SMD+PTH kinds
        pad = pcbnew.PAD(fp)
        pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE if kind.startswith(("pogo", "bga")) or pdrill else pcbnew.PAD_SHAPE_ROUNDRECT)
        pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH if pdrill else pcbnew.PAD_ATTRIB_SMD)
        if not pdrill and PARTS[kind].get("bare_cu"):
            ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu if side == "F" else pcbnew.B_Cu)
            ls.AddLayer(pcbnew.F_Mask if side == "F" else pcbnew.B_Mask)   # mask opening -> bare ENIG electrode
            pad.SetLayerSet(ls)
        else:
            pad.SetLayerSet(pad.PTHMask() if pdrill else pad.SMDMask())
        if pdrill:
            pad.SetDrillSize(_v(pdrill, pdrill))
        pad.SetSize(_v(w, h)); pad.SetNumber(name); pad.SetPosition(_v(px, py))
        if (ref, name) in nets_of:
            pad.SetNet(nets_of[(ref, name)])
        fp.Add(pad)
    add_fp_silk(fp, ref, kind, show_all_refs=show_all_refs)
    cw, ch = PARTS[kind]["court"]
    cy = pcbnew.PCB_SHAPE(fp)
    cy.SetShape(pcbnew.SHAPE_T_RECT); cy.SetStart(_v(-cw / 2, -ch / 2)); cy.SetEnd(_v(cw / 2, ch / 2))
    cy.SetLayer(pcbnew.F_CrtYd); cy.SetWidth(MM(0.05)); fp.Add(cy)
    board.Add(fp); fp.SetPosition(_v(x, y))
    if rot:
        fp.SetOrientationDegrees(rot)
    if side == "B":
        fp.Flip(_v(x, y), False)
    return fp


def _rule_area(board, r, layers, no_copper=False):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True); z.SetDoNotAllowFootprints(True)
    z.SetDoNotAllowTracks(no_copper); z.SetDoNotAllowVias(no_copper); z.SetDoNotAllowPads(no_copper)
    (z.SetDoNotAllowZoneFills if hasattr(z, "SetDoNotAllowZoneFills") else z.SetDoNotAllowCopperPour)(no_copper)
    ls = pcbnew.LSET()
    for layer in layers:
        ls.AddLayer(layer)
    z.SetLayerSet(ls); z.Outline().AddOutline(_rect_poly(r)); board.Add(z)


def _named_area(board, x, y, w, h, name):
    """Named marker area (no keepout): gives custom DRC rules a scoped region via insideArea."""
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowFootprints(False); z.SetDoNotAllowTracks(False)
    z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False)
    (z.SetDoNotAllowZoneFills if hasattr(z, "SetDoNotAllowZoneFills") else z.SetDoNotAllowCopperPour)(False)
    z.SetZoneName(name)
    ls = pcbnew.LSET()
    for layer in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        ls.AddLayer(layer)
    z.SetLayerSet(ls)
    from types import SimpleNamespace
    z.Outline().AddOutline(_rect_poly(SimpleNamespace(x0=x - w / 2, y0=y - h / 2, x1=x + w / 2, y1=y + h / 2)))
    board.Add(z)


def _in_poly(x: float, y: float, poly: list) -> bool:
    inside = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            inside = not inside
    return inside


def _plane(board, net, layer, w, h, box=None):
    pts = box if isinstance(box, list) else None
    if pts is None:
        x0, y0, x1, y1 = box or (0.3, 0.3, w - 0.3, h - 0.3)
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(net); z.SetLocalClearance(MM(0.12)); z.SetMinThickness(MM(0.15))
    z.Outline().AddOutline(_poly(pts))
    board.Add(z)


def _plane_track(board, x0, y0, x1, y1, width, layer, net):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(_v(x0, y0)); t.SetEnd(_v(x1, y1))
    t.SetWidth(MM(width)); t.SetLayer(layer); t.SetNet(net); board.Add(t)


def _plane_via(board, pos, net, via_dia, via_drill):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pos); v.SetWidth(MM(via_dia)); v.SetDrill(MM(via_drill))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(net); board.Add(v)


_PRE_LAYERS = {"F.Cu": pcbnew.F_Cu, "B.Cu": pcbnew.B_Cu}


def _add_plane_vias(board, net, box, w, h, hard_keep, clearance, track_width, via_dia, via_drill, placed_vias,
                    corner_r=0.0, skip_refs=frozenset(), obs_segs=(), obs_vias=()):
    """Place collision-free adjacent vias + stub tracks from SMD pads into an internal plane (avoids via-in-pad)."""
    poly = box if isinstance(box, list) else None
    x0, y0, x1, y1 = (0.4, 0.4, w - 0.4, h - 0.4) if poly else (box or (0.3, 0.3, w - 0.3, h - 0.3))
    margin = max(0.37, clearance + (via_dia - via_drill) / 2 + 0.03)
    r_via = via_dia / 2 + clearance + 0.02
    pads, b2b_boxes, ep_of = [], [], {}
    for fp in board.GetFootprints():
        kind = str(fp.GetFPID().GetLibItemName())
        is_b2b = kind.startswith("b2b_")
        if is_b2b:
            fx, fy = pcbnew.ToMM(fp.GetPosition().x), pcbnew.ToMM(fp.GetPosition().y)
            cw, ch = PARTS[kind]["court"]
            a, bdim = (ch, cw) if round(fp.GetOrientationDegrees()) % 180 == 90 else (cw, ch)
            b2b_boxes.append((fx - a / 2, fy - bdim / 2, fx + a / 2, fy + bdim / 2))
        side = pcbnew.B_Cu if fp.IsFlipped() else pcbnew.F_Cu
        for pad in fp.Pads():
            p, bb = pad.GetPosition(), pad.GetBoundingBox()
            px, py = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
            hw, hh = pcbnew.ToMM(bb.GetWidth()) / 2, pcbnew.ToMM(bb.GetHeight()) / 2
            if pad.GetNumber() == "EP":
                ep_of[fp.GetReference()] = (px, py)
            is_pth = pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
            pads.append((px, py, hw, hh, pad.GetNetname(), side, is_b2b, pad.GetNumber() == "EP", is_b2b,
                         fp.GetReference(), pad.GetNumber(), is_pth))

    placed_stubs = []

    def _seg_hits(ax, ay, bx, by, cx, cy, dx, dy, min_d):
        # Reject stub segments that cross or approach an already-placed plane stub on the same layer
        from .clean_tracks import seg_pair_min_dist
        return seg_pair_min_dist((ax, ay), (bx, by), (cx, cy), (dx, dy))[0] < min_d

    def ok(vx, vy, px, py, side, is_ep=False):
        if not (max(x0, 0.4 + via_dia / 2) <= vx <= min(x1, w - 0.4 - via_dia / 2)
                and max(y0, 0.4 + via_dia / 2) <= vy <= min(y1, h - 0.4 - via_dia / 2)):
            return False
        if corner_r > 0:
            cdx = max(0.0, max(corner_r - vx, vx - (w - corner_r)))
            cdy = max(0.0, max(corner_r - vy, vy - (h - corner_r)))
            if cdx * cdx + cdy * cdy > (corner_r - 0.6 - via_dia / 2) ** 2:
                return False
        if poly and not all(_in_poly(vx + dx, vy + dy, poly) for dx in (-0.35, 0.35) for dy in (-0.35, 0.35)):
            return False
        if any(bx0 < vx < bx1 and by0 < vy < by1 for bx0, by0, bx1, by1 in b2b_boxes):
            return False
        if any(r.x0 - r_via < vx < r.x1 + r_via and r.y0 - r_via < vy < r.y1 + r_via for r in hard_keep):
            return False
        if any((vx - ovx) ** 2 + (vy - ovy) ** 2 < (via_dia + clearance + 0.05) ** 2 for ovx, ovy in placed_vias):
            return False
        if any((vx - ovx) ** 2 + (vy - ovy) ** 2 < (via_dia + clearance + 0.05) ** 2 for ovx, ovy in obs_vias):
            return False
        if obs_segs:
            from .clean_tracks import seg_pair_min_dist
            for ol, sx0, sy0, sx1, sy1 in obs_segs:
                if seg_pair_min_dist((vx, vy), (vx, vy), (sx0, sy0), (sx1, sy1))[0] < via_dia / 2 + clearance + 0.03:
                    return False
                if not is_ep and _PRE_LAYERS.get(ol) == side and _seg_hits(
                        px, py, vx, vy, sx0, sy0, sx1, sy1, track_width + clearance + 0.05):
                    return False
        if not is_ep and any(os == side and _seg_hits(px, py, vx, vy, sx0, sy0, sx1, sy1, track_width + clearance + 0.05)
                             for os, sx0, sy0, sx1, sy1 in placed_stubs):
            return False
        for ox, oy, ohw, ohh, onet, oside, _, _, _, _, _, opth in pads:
            dx, dy = max(0.0, abs(vx - ox) - ohw), max(0.0, abs(vy - oy) - ohh)
            if abs(ox - px) < 1e-4 and abs(oy - py) < 1e-4:
                if not is_ep and dx * dx + dy * dy < (via_dia / 2 + clearance + 0.03) ** 2:
                    return False
                continue
            if dx * dx + dy * dy < margin * margin:
                return False
            if not is_ep and (oside == side or opth) and onet != net.GetNetname():
                sx0, sx1 = min(px, vx) - track_width / 2 - clearance - 0.02, max(px, vx) + track_width / 2 + clearance + 0.02
                sy0, sy1 = min(py, vy) - track_width / 2 - clearance - 0.02, max(py, vy) + track_width / 2 + clearance + 0.02
                if ox + ohw > sx0 and ox - ohw < sx1 and oy + ohh > sy0 and oy - ohh < sy1:
                    return False
        return True

    j2_gnd = [(px, py, side) for px, py, _, _, pnet, side, _, _, is_j2, _, _, _ in pads if is_j2 and pnet == net.GetNetname()]
    j2_skip = set()
    for (x0_, y0_, s0), (x1_, y1_, s1) in zip(sorted(j2_gnd, key=lambda q: (q[2], round(q[1], 2), q[0])),
                                               sorted(j2_gnd, key=lambda q: (q[2], round(q[1], 2), q[0]))[1:]):
        if s0 == s1 and abs(y0_ - y1_) < 0.05 and abs(x1_ - x0_) <= 0.55:
            _plane_track(board, x0_, y0_, x1_, y1_, 0.20, s0, net)
            if (round(x0_, 3), round(y0_, 3), s0) not in j2_skip:
                j2_skip.add((round(x1_, 3), round(y1_, 3), s1))
    for (x0_, y0_, s0), (x1_, y1_, s1) in zip(sorted(j2_gnd, key=lambda q: (q[2], round(q[0], 2), q[1])),
                                               sorted(j2_gnd, key=lambda q: (q[2], round(q[0], 2), q[1]))[1:]):
        if s0 == s1 and abs(x0_ - x1_) < 0.05 and abs(y1_ - y0_) < 0.60:
            _plane_track(board, x0_, y0_, x1_, y1_, 0.20, s0, net)
            if (round(x0_, 3), round(y0_, 3), s0) not in j2_skip:
                j2_skip.add((round(x1_, 3), round(y1_, 3), s1))
    for px, py, hw, hh, pnet, side, is_b2b, is_ep, is_j2, ref, pnum, is_pth in sorted(pads, key=lambda item: not item[8]):
        if pnet != net.GetNetname() or is_pth or (is_b2b and not is_j2) or ref in skip_refs:
            continue
        if ref.startswith("U3") and pnum in ("1", "15") and ref in ep_of and len(ref) == 4:
            ex, ey = ep_of[ref]
            mx, my = (ex, py) if abs(px - ex) > 1.0 else (px, ey)
            _plane_track(board, px, py, mx, my, 0.15, side, net)
            if (mx, my) != (ex, ey):
                _plane_track(board, mx, my, ex, ey, 0.15, side, net)
            continue
        if is_j2 and (round(px, 3), round(py, 3), side) in j2_skip:
            continue
        if is_ep and not ref.startswith(("U4", "U6")):
            g_pin = next(((ox, oy) for ox, oy, _, _, onet, oside, _, o_ep, _, _, op, _ in pads
                          if oside == side and onet == net.GetNetname() and not o_ep and op not in ("1", "15")
                          and abs(ox - px) < 3.0 and abs(oy - py) < 3.0), None)
            if g_pin:
                _plane_track(board, px, py, g_pin[0], g_pin[1], 0.25, side, net)
                continue
        if is_ep:
            cands = [(px, py)]
        elif is_j2:
            cands = [(px + dx, py + dy) for d in (2.1, 2.5, 2.9, 3.3, 3.7)
                     for dx, dy in ((0.0, -d), (0.0, d), (-d, 0.0), (d, 0.0), (-0.25, -d), (0.25, -d), (-0.25, d), (0.25, d))]
        else:
            cands = [(px + dx, py + dy) for d in (max(hw, hh) + via_dia / 2 + 0.28, 0.80, 1.00, 1.25, 1.55, 1.90)
                     for dx, dy in ((0, -d), (0, d), (-d, 0), (d, 0), (-0.75 * d, -0.75 * d), (0.75 * d, -0.75 * d),
                                    (-0.75 * d, 0.75 * d), (0.75 * d, 0.75 * d))]
        placed_ok = False
        for vx, vy in cands:
            if ok(vx, vy, px, py, side, is_ep):
                if not is_ep:
                    _plane_track(board, px, py, vx, vy, track_width, side, net)
                    placed_stubs.append((side, px, py, vx, vy))
                _plane_via(board, _v(vx, vy), net, via_dia, via_drill)
                placed_vias.append((vx, vy))
                placed_ok = True
                break
        if not placed_ok and not is_ep and ref in ep_of:
            ex, ey = ep_of[ref]
            mx, my = (ex, py) if abs(px - ex) > abs(py - ey) else (px, ey)
            _plane_track(board, px, py, mx, my, 0.16, side, net)
            placed_stubs.append((side, px, py, mx, my))
            if (mx, my) != (ex, ey):
                _plane_track(board, mx, my, ex, ey, 0.16, side, net)
                placed_stubs.append((side, mx, my, ex, ey))


def add_board_holes(board, holes: list) -> None:
    for hx, hy, d in holes:
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_CIRCLE); s.SetCenter(_v(hx, hy)); s.SetEnd(_v(hx + d / 2, hy))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); board.Add(s)


def add_hole_keepouts(board, holes: list, margin: float = 0.45) -> None:
    """No-copper rule areas around Edge.Cuts holes so the router keeps copper off the
    annulus (Edge.Cuts alone was not respected -> copper_edge_clearance hits)."""
    from types import SimpleNamespace
    for hx, hy, d in holes:
        r = d / 2 + margin
        _rule_area(board, SimpleNamespace(x0=hx - r, y0=hy - r, x1=hx + r, y1=hy + r),
                   [pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu,
                    pcbnew.In3_Cu, pcbnew.In4_Cu], no_copper=True)


def write(path, circuit, placed, keep, w, h, planes=("GND", "+5VA"), clearance=0.2, layers=4,
          track_width=0.12, via_dia=0.40, via_drill=0.20, holes=(), corner_r=0.0, cutouts=(), extra_classes=None,
          prewires=(), previas=(), plane_skip_refs=frozenset()):
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(layers)
    ds = board.GetDesignSettings()
    hole_clr = round((via_dia - via_drill) / 2 + min(0.10, clearance), 4)
    ds.m_TrackMinWidth = MM(min(0.10, track_width))
    ds.m_MinClearance = MM(min(0.10, clearance))
    ds.m_HoleClearance = MM(hole_clr)
    ds.m_ViasMinSize = MM(via_dia)
    ds.m_MinThroughDrill = MM(via_drill)
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetTrackWidth(MM(track_width)); nc.SetClearance(MM(clearance))
    nc.SetViaDiameter(MM(via_dia)); nc.SetViaDrill(MM(via_drill))
    ds.m_CopperEdgeClearance = MM(0.2)
    nets = {}
    for name in circuit.nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n); nets[name] = n
    nets_of = {pin: nets[name] for name, pins in circuit.nets.items() for pin in pins}
    _outline(board, w, h, corner_r)
    add_board_holes(board, holes)
    add_hole_keepouts(board, holes)
    add_board_cutouts(board, cutouts)
    show_all = circuit.name.startswith("carrier")
    for ref, (x, y, rot, side) in placed.items():
        kind = circuit.parts[ref].kind
        _footprint(board, ref, kind, x, y, rot, side, nets_of, show_all_refs=show_all)
        if kind == "soic8_hv":
            # Component-pin-field relief (TC6320): pad local clearance 0.2 mm. The 0.67 mm pin
            # gaps are inside the rated 200 V component (DS20005697A); the staggered dog-bone
            # escape toes in the footprint mean tracks only attach at toe tips >= 1.25 mm from
            # every cross-domain pad edge, so NO pre-routed stub tracks are needed any more.
            for _p in board.FindFootprintByReference(ref).Pads():
                _p.SetLocalClearance(MM(0.2))
    add_board_silk(board, circuit, placed, w, h, cutouts=cutouts)
    inner_layers = (pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu)
    all_cu = [pcbnew.F_Cu, *inner_layers[:layers - 2], pcbnew.B_Cu]
    hard = ("post", "standoff", "cutout")
    f_hard = [r for r in keep["F"] if r.why in hard]
    b_hard = [r for r in keep["B"] if r.why in hard]
    key = lambda r: (round(r.x0, 3), round(r.y0, 3), round(r.x1, 3), round(r.y1, 3), r.why)
    b_keys, f_keys = {key(r) for r in b_hard}, {key(r) for r in f_hard}
    hard_keep = []
    for r in f_hard:
        _rule_area(board, r, all_cu if key(r) in b_keys else [pcbnew.F_Cu], no_copper=True)
        hard_keep.append(r)
    for r in b_hard:
        if key(r) not in f_keys:
            _rule_area(board, r, [pcbnew.B_Cu], no_copper=True)
            hard_keep.append(r)
    place_silk_refs(board, w, h, hard_keep, corner_r, circuit_name=circuit.name, cutouts=cutouts)
    default_slots = (1, 2 if layers == 4 else 4)
    placed_vias = []
    # Locked replayed copper must be an obstacle for plane stub-via placement.
    obs_segs = [(lname, x0, y0, x1, y1) for _, lname, x0, y0, x1, y1, _ in prewires]
    obs_vias = [(vx, vy) for _, vx, vy, *_ in previas]
    for i, item in enumerate(planes):
        name, idx, box = (*item, None)[:3] if isinstance(item, tuple) else (item, default_slots[i], None)
        if name in nets and 1 <= idx <= layers - 2:
            _plane(board, nets[name], inner_layers[idx - 1], w, h, box)
            _add_plane_vias(board, nets[name], box, w, h, hard_keep, clearance, track_width, via_dia, via_drill,
                            placed_vias, corner_r, skip_refs=plane_skip_refs,
                            obs_segs=obs_segs, obs_vias=obs_vias)
    # Pre-routed copper (tiled slice replay / locked escapes): added AFTER plane vias so stub
    # placement matches the template board's conditions; locked so cleanup keeps them.
    layer_ids = {"F.Cu": pcbnew.F_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu,
                 "In3.Cu": pcbnew.In3_Cu, "In4.Cu": pcbnew.In4_Cu, "B.Cu": pcbnew.B_Cu}
    for net_name, lname, x0, y0, x1, y1, tw in prewires:
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(_v(x0, y0)); t.SetEnd(_v(x1, y1))
        t.SetWidth(MM(tw)); t.SetLayer(layer_ids[lname])
        t.SetNet(nets[net_name]); t.SetLocked(True); board.Add(t)
    for net_name, vx, vy, vd, vdr in previas:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(_v(vx, vy)); v.SetWidth(MM(vd)); v.SetDrill(MM(vdr))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(nets[net_name]); v.SetLocked(True); board.Add(v)
    pro_path = Path(path).with_suffix(".kicad_pro")
    Path(path).with_suffix(".kicad_prl").unlink(missing_ok=True)
    rules = {"min_clearance": min(0.10, clearance), "min_copper_edge_clearance": 0.2,
             "min_hole_clearance": hole_clr,
             "min_hole_to_hole": 0.25, "min_through_hole_diameter": via_drill,
             "min_track_width": min(0.10, track_width),
             "min_via_annular_width": round((via_dia - via_drill) / 2, 4), "min_via_diameter": via_dia}
    classes = [{"clearance": clearance, "name": "Default", "priority": 2147483647,
                "track_width": track_width, "via_diameter": via_dia, "via_drill": via_drill}]
    assign = {}
    for prio, (cname, cspec) in enumerate((extra_classes or {}).items()):
        classes.append({"clearance": cspec["clearance"], "name": cname, "priority": prio,
                        "track_width": cspec["track_width"], "via_diameter": via_dia, "via_drill": via_drill})
        for nname in cspec["nets"]:
            if nname in nets:
                assign[nname] = [cname]
    net_set = {"classes": classes, "meta": {"version": 4}}
    if assign:
        net_set["netclass_assignments"] = assign
    pro = {"board": {"design_settings": {"rules": rules}}, "meta": {"filename": pro_path.name, "version": 3},
           "net_settings": net_set}
    pro_path.write_text(json.dumps(pro, indent=2), encoding="utf-8")
    # Custom DRC rules (override netclass constraints; KiCad applies the LAST matching rule, so
    # hv_board also governs same-domain and HV-vs-LV tracks/vias/zones at 1.25 mm).
    # Voltage-DIFFERENCE matrix (IPC-2221B Table 6-1, worst-case rail to rail ~190 V):
    #   same-domain pairs (G_Px|HV_POS, G_Nx|HV_NEG): |dV| <= ~25 V (TC6320 VZGS 13.2-25 V)
    #       -> 0.2 mm (component land / escape domain).
    #   pad<->pad where EITHER pad carries an HV-domain net: component termination zone
    #       -> 0.45 mm (IPC-2221B B4, conformal coat mandatory); foreign pads are kept >= ~1.3 mm away by the 1.35 mm
    #       HV courtyard halo, so the exemption can never mask a real foreign pair. Series
    #       HV passives (sense resistors, snubber R/C) land one pad on a non-HV net by
    #       definition — the package pair itself is still the legal termination zone.
    #   HV-domain vs every non-HV net (GND/logic/12 V): <= ~95 V -> 1.0 mm (>= B2 0.6 mm).
    #   HV-domain vs HV-domain (HV_POS vs HV_NEG ~190 V, MIMO_TX* +-82 V vs all):
    #       -> 1.25 mm outer AND inner (IPC-2221B B2 151-250 V = 1.25 mm; B1 = 0.2 mm exceeded).
    if extra_classes and ("HVP" in extra_classes or "HVN" in extra_classes or "HVX" in extra_classes):
        _hv = "(A.NetClass == 'HVP' || A.NetClass == 'HVN' || A.NetClass == 'HVX')"
        _hv_b = _hv.replace("A.", "B.")
        dru = Path(path).with_suffix(".kicad_dru")
        dru.write_text(
            "(version 1)\n"
            "(rule hv_dom_p\n"
            "  (constraint clearance (min 0.2mm))\n"
            "  (condition \"A.NetClass == 'HVP' && B.NetClass == 'HVP'\"))\n"
            "(rule hv_dom_n\n"
            "  (constraint clearance (min 0.2mm))\n"
            "  (condition \"A.NetClass == 'HVN' && B.NetClass == 'HVN'\"))\n"
            "(rule hv_term\n"
            "  (constraint clearance (min 0.45mm))\n"
            f"  (condition \"A.Type == 'pad' && B.Type == 'pad' && ({_hv} || {_hv_b})\"))\n"
            "(rule hv_lv\n"
            "  (constraint clearance (min 1.0mm))\n"
            f"  (condition \"!(A.Type == 'pad' && B.Type == 'pad') && (({_hv} && !({_hv_b})) || ({_hv_b} && !({_hv})))\"))\n"
            "(rule hv_board\n"
            "  (constraint clearance (min 1.25mm))\n"
            f"  (condition \"!(A.Type == 'pad' && B.Type == 'pad') && ({_hv} || {_hv_b})\"))\n",
            encoding="utf-8")
    board.Save(path)
    return board
