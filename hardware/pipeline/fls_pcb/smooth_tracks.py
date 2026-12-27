"""DRC-safe octilinear (0/45/90 deg) track smoother eliminating FastRoute V-jogs and micro-staircases."""

import math
from collections import defaultdict

import pcbnew

from .nets import HV_NETS, QUIET_NETS
from .clean_tracks import _pt_seg_proj, has_same_layer_issue, seg_pair_min_dist
from .mimo_4x64 import MIMO_HV_NETS, MIMO_HVP_NETS, MIMO_HVN_NETS, MIMO_HVX_NETS

# Voltage-difference matrix for the TX HV domains (legal 1.25 mm cross-domain, 0.2 mm same-domain
# at pad termination); 1.30 mm is used as the working margin so post-import KiCad DRC stays clean.
_MIMO_DOM = {n: d for d, grp in (("P", MIMO_HVP_NETS), ("N", MIMO_HVN_NETS), ("X", MIMO_HVX_NETS)) for n in grp}


def _hv_req(moving: str, other: str, base: float) -> float:
    da, db = _MIMO_DOM.get(moving), _MIMO_DOM.get(other)
    if da is not None or db is not None:
        return max(base, 0.25 if da is not None and da == db else 1.30)
    return max(base, 1.06 if other in HV_NETS else 0.145)

QUIET_VICTIMS = {"TCXO_16M", "FPGA_CLK16M", "S1_CLK_IN", "S1_LO_S0", "S1_LO_S1", "VCM_OUT", "VREF_FILT",
                 "CLKIN", "CLK_IN", "CLKIN_DRV", "SCLK", "SCLK_IN", "SCLK_DRV",
                 "LO_S0", "LO_S1", "LO_S0_IN", "LO_S1_IN", "LO_S0_DRV", "LO_S1_DRV", *QUIET_NETS}


def _is_octilinear(a: tuple, b: tuple, tol: float = 0.02) -> bool:
    dx, dy = abs(b[0] - a[0]), abs(b[1] - a[1])
    return dx <= tol or dy <= tol or abs(dx - dy) <= tol


def _oct_doglegs(a: tuple, b: tuple) -> list:
    dx, dy = b[0] - a[0], b[1] - a[1]
    adx, ady = abs(dx), abs(dy)
    if adx < 0.015 or ady < 0.015 or abs(adx - ady) < 0.015:
        return []
    sx, sy = (1.0 if dx > 0 else -1.0), (1.0 if dy > 0 else -1.0)
    d = min(adx, ady)
    return [(a[0] + sx * d, a[1] + sy * d), (b[0] - sx * d, b[1] - sy * d)]


def _seg_box_dist(a: tuple, b: tuple, cx: float, cy: float, hw: float, hh: float) -> float:
    r_bound = math.hypot(hw, hh)
    _, _, dc = _pt_seg_proj((cx, cy), a, b)
    if dc - r_bound > 2.0:
        return dc - r_bound
    best = 1e9
    for k in range(9):
        t = k / 8.0
        px, py = a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])
        best = min(best, math.hypot(max(0.0, abs(px - cx) - hw), max(0.0, abs(py - cy) - hh)))
    for ox in (-hw, hw):
        for oy in (-hh, hh):
            best = min(best, _pt_seg_proj((cx + ox, cy + oy), a, b)[2])
    return best


def _seg_ok(a: tuple, b: tuple, net: str, w: float, clr: float,
            other_segs: list, vias: list, pads: list, board_box: tuple, holes: list,
            rule_areas: list, same_net_other: list) -> bool:
    x0, y0, x1, y1 = board_box
    em = 0.30 + w / 2
    if min(a[0], b[0]) < x0 + em or max(a[0], b[0]) > x1 - em or min(a[1], b[1]) < y0 + em or max(a[1], b[1]) > y1 - em:
        return False
    pad_m = clr + w + 2.0
    min_x, max_x = min(a[0], b[0]) - pad_m, max(a[0], b[0]) + pad_m
    min_y, max_y = min(a[1], b[1]) - pad_m, max(a[1], b[1]) + pad_m
    for rcx, rcy, rhw, rhh in rule_areas:
        if rcx + rhw < min_x or rcx - rhw > max_x or rcy + rhh < min_y or rcy - rhh > max_y:
            continue
        if _seg_box_dist(a, b, rcx, rcy, rhw, rhh) < w / 2 + 0.15:
            return False
    for hx, hy, hr in holes:
        if _pt_seg_proj((hx, hy), a, b)[2] < hr + w / 2 + 0.32:
            return False
    for px, py, hw, hh, is_circ, pnet in pads:
        if pnet == net:
            continue
        if px + hw < min_x or px - hw > max_x or py + hh < min_y or py - hh > max_y:
            continue
        p_req = _hv_req(net, pnet, clr)
        dist = (_pt_seg_proj((px, py), a, b)[2] - hw) if is_circ else _seg_box_dist(a, b, px, py, hw, hh)
        if dist < w / 2 + p_req:
            return False
    for vx, vy, vr, vnet in vias:
        if vnet == net:
            continue
        if vx + vr < min_x or vx - vr > max_x or vy + vr < min_y or vy - vr > max_y:
            continue
        v_req = _hv_req(net, vnet, clr)
        if _pt_seg_proj((vx, vy), a, b)[2] < vr + w / 2 + v_req:
            return False
    for c, d, ow, onet in other_segs:
        if onet == net:
            continue
        if max(c[0], d[0]) < min_x or min(c[0], d[0]) > max_x or max(c[1], d[1]) < min_y or min(c[1], d[1]) > max_y:
            continue
        req = max(_hv_req(net, onet, clr), 0.37 if onet in QUIET_VICTIMS else 0.0)
        if seg_pair_min_dist(a, b, c, d)[0] < (w + ow) / 2 + req:
            return False
    for c, d, sw in same_net_other:
        end_d = min(math.hypot(p[0] - q[0], p[1] - q[1]) for p in (a, b) for q in (c, d))
        if end_d < 0.025:
            continue
        if seg_pair_min_dist(a, b, c, d)[0] < (w + sw) / 2 + 0.05:
            return False
    return True


def _snap_pts(raw_segs: list, tol: float = 0.015) -> tuple:
    nodes = []

    def sid(x: float, y: float) -> int:
        for idx, (ox, oy) in enumerate(nodes):
            if math.hypot(x - ox, y - oy) <= tol:
                return idx
        nodes.append((x, y))
        return len(nodes) - 1

    edges = []
    for a, b, w in raw_segs:
        u, v = sid(a[0], a[1]), sid(b[0], b[1])
        if u != v:
            edges.append((u, v, w))
    return nodes, edges


def smooth_board(board) -> int:
    """Straighten ugly FastRoute V-jogs and staircase micro-segments while strictly preserving 0 DRC."""
    cu_layers = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
    bb = board.GetBoardEdgesBoundingBox()
    board_box = (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()),
                 pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))
    holes = []
    pads_by_lyr = defaultdict(list)
    pad_pts = defaultdict(list)
    for fp in board.GetFootprints():
        for pd in fp.Pads():
            px, py = pcbnew.ToMM(pd.GetPosition().x), pcbnew.ToMM(pd.GetPosition().y)
            pnet = pd.GetNetname()
            if not pnet and pd.GetDrillSize().x > 0:
                holes.append((px, py, pcbnew.ToMM(pd.GetDrillSize().x) / 2))
            bbp = pd.GetBoundingBox()
            is_circ = pd.GetShape() == pcbnew.PAD_SHAPE_CIRCLE
            hw = pcbnew.ToMM(pd.GetSize().x) / 2 if is_circ else pcbnew.ToMM(bbp.GetWidth()) / 2
            hh = pcbnew.ToMM(pd.GetSize().y) / 2 if is_circ else pcbnew.ToMM(bbp.GetHeight()) / 2
            for lyr in cu_layers:
                if pd.IsOnLayer(lyr):
                    pads_by_lyr[lyr].append((px, py, hw, hh, is_circ, pnet))
                    if pnet:
                        pad_pts[(pnet, lyr)].append((px, py))
    for drw in board.GetDrawings():
        if drw.GetLayer() == pcbnew.Edge_Cuts and drw.GetShape() == pcbnew.SHAPE_T_CIRCLE:
            holes.append((pcbnew.ToMM(drw.GetCenter().x), pcbnew.ToMM(drw.GetCenter().y), pcbnew.ToMM(drw.GetRadius())))

    vias = []
    via_pts = defaultdict(list)
    tracks_by_net_lyr = defaultdict(list)
    for item in list(board.GetTracks()):
        n = item.GetNetname()
        if item.GetClass() == "PCB_VIA":
            vx, vy = pcbnew.ToMM(item.GetPosition().x), pcbnew.ToMM(item.GetPosition().y)
            vias.append((vx, vy, pcbnew.ToMM(item.GetWidth(pcbnew.F_Cu)) / 2, n))
            for lyr in cu_layers:
                via_pts[(n, lyr)].append((vx, vy))
        elif n and not item.IsLocked():
            # Locked template/generator copper is never rebuilt by the smoother.
            tracks_by_net_lyr[(n, item.GetLayer())].append(item)

    plane_nets = {z.GetNetname() for z in board.Zones()
                  if isinstance(z, pcbnew.ZONE) and not z.GetIsRuleArea()}
    rule_areas_by_lyr = defaultdict(list)
    for z in board.Zones():
        if z.GetIsRuleArea():
            zbb = z.GetBoundingBox()
            rcx = pcbnew.ToMM(zbb.GetCenter().x)
            rcy = pcbnew.ToMM(zbb.GetCenter().y)
            rhw, rhh = pcbnew.ToMM(zbb.GetWidth()) / 2, pcbnew.ToMM(zbb.GetHeight()) / 2
            for lyr in cu_layers:
                if z.GetLayerSet().Contains(lyr):
                    rule_areas_by_lyr[lyr].append((rcx, rcy, rhw, rhh))
    # Skip tiny boards like tx-board (pure HV straight tracks)
    if sum(len(v) for v in tracks_by_net_lyr.values()) < 20:
        return 0
    segs_by_lyr = defaultdict(list)
    for (n, lyr), trks in tracks_by_net_lyr.items():
        for t in trks:
            a = (pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y))
            b = (pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y))
            segs_by_lyr[lyr].append((a, b, pcbnew.ToMM(t.GetWidth()), n))

    total_removed = 0
    for (net, lyr), trks in list(tracks_by_net_lyr.items()):
        if net in plane_nets or len(trks) < 2 or (net.startswith("A") and "_" in net):
            continue
        # On length-matched diff/HyperRAM nets, only clean tiny micro-jogs (<= 1.2 mm saving) to preserve skew!
        matched_net = net.startswith(("ETH_", "CAT_", "HR_"))
        clr = 1.30 if net in MIMO_HV_NETS else (1.04 if net in HV_NETS else (0.37 if net in QUIET_VICTIMS else 0.112))
        ni = trks[0].GetNet()
        raw = [((pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)),
                (pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)),
                pcbnew.ToMM(t.GetWidth())) for t in trks]
        nodes, edges = _snap_pts(raw, tol=0.015)
        adj = defaultdict(list)
        for eid, (u, v, w) in enumerate(edges):
            adj[u].append((v, eid, w))
            adj[v].append((u, eid, w))

        pinned = {u for u, nbrs in adj.items() if len(nbrs) != 2}
        fix_xy = pad_pts[(net, lyr)] + via_pts[(net, lyr)]
        for u, (ux, uy) in enumerate(nodes):
            if any(math.hypot(ux - fx, uy - fy) <= 0.04 for fx, fy in fix_xy):
                pinned.add(u)

        visited = set()
        chains = []
        for start in list(pinned):
            for nxt, eid, w in adj[start]:
                if eid in visited:
                    continue
                c_nodes, c_eids, c_ws = [start, nxt], [eid], [w]
                visited.add(eid)
                cur = nxt
                while cur not in pinned:
                    cand = [x for x in adj[cur] if x[1] not in visited]
                    if not cand:
                        break
                    nxt2, eid2, w2 = cand[0]
                    visited.add(eid2)
                    c_eids.append(eid2)
                    c_nodes.append(nxt2)
                    c_ws.append(w2)
                    cur = nxt2
                chains.append(([nodes[k] for k in c_nodes], c_eids, min(c_ws)))

        if not any(len(cp) >= 3 for cp, _, _ in chains):
            continue

        new_all = []
        changed = False
        for ch_pts, ch_eids, w in chains:
            if len(ch_pts) < 3:
                new_all.append((ch_pts[0], ch_pts[1], w))
                continue
            eset = set(ch_eids)
            same_other = [(nodes[u], nodes[v], ew) for k, (u, v, ew) in enumerate(edges) if k not in eset]
            pts = list(ch_pts)
            for _ in range(4):
                out = [pts[0]]
                i = 0
                while i < len(pts) - 1:
                    best_j, best_mid = i + 1, None
                    max_j = min(len(pts) - 1, i + 8)
                    for j in range(max_j, i + 1, -1):
                        p_i, p_j = pts[i], pts[j]
                        sub_len = sum(math.hypot(pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1]) for k in range(i, j))
                        dir_len = math.hypot(p_j[0] - p_i[0], p_j[1] - p_i[1])
                        if matched_net and (sub_len - dir_len) > 1.2:
                            continue
                        if _is_octilinear(p_i, p_j) and _seg_ok(
                            p_i, p_j, net, w, clr, segs_by_lyr[lyr], vias, pads_by_lyr[lyr], board_box, holes, rule_areas_by_lyr[lyr], same_other
                        ):
                            best_j, best_mid = j, None
                            break
                        if j >= i + 3:
                            for m in _oct_doglegs(p_i, p_j):
                                dlen = math.hypot(m[0] - p_i[0], m[1] - p_i[1]) + math.hypot(p_j[0] - m[0], p_j[1] - m[1])
                                if matched_net and (sub_len - dlen) > 1.2:
                                    continue
                                if dlen <= sub_len + 0.05 and _seg_ok(
                                    p_i, m, net, w, clr, segs_by_lyr[lyr], vias, pads_by_lyr[lyr], board_box, holes, rule_areas_by_lyr[lyr], same_other
                                ) and _seg_ok(
                                    m, p_j, net, w, clr, segs_by_lyr[lyr], vias, pads_by_lyr[lyr], board_box, holes, rule_areas_by_lyr[lyr], same_other
                                ):
                                    best_j, best_mid = j, m
                                    break
                            if best_mid is not None:
                                break
                    if best_mid is not None:
                        out.append(best_mid)
                    out.append(pts[best_j])
                    i = best_j
                if len(out) == len(pts):
                    break
                pts = out
            if len(pts) < len(ch_pts):
                changed = True
                total_removed += len(ch_pts) - len(pts)
            for p0, p1 in zip(pts, pts[1:]):
                if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 1e-4:
                    new_all.append((p0, p1, w))

        for k, (u, v, ew) in enumerate(edges):
            if k not in visited:
                new_all.append((nodes[u], nodes[v], ew))

        if changed and not has_same_layer_issue([(p0, p1, lyr, w) for p0, p1, w in new_all]):
            for t in trks:
                board.Remove(t)
            segs_by_lyr[lyr] = [s for s in segs_by_lyr[lyr] if s[3] != net]
            new_trks = []
            for p0, p1, w in new_all:
                nt = pcbnew.PCB_TRACK(board)
                nt.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(p0[0]), pcbnew.FromMM(p0[1])))
                nt.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(p1[0]), pcbnew.FromMM(p1[1])))
                nt.SetLayer(lyr); nt.SetWidth(pcbnew.FromMM(w)); nt.SetNet(ni)
                board.Add(nt); new_trks.append(nt)
                segs_by_lyr[lyr].append((p0, p1, w, net))
            tracks_by_net_lyr[(net, lyr)] = new_trks
    return total_removed
