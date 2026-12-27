"""Eliminate same-net track self-crossings, waffle loops, and non-local copper self-overlaps on routed boards."""

import heapq
import math
from collections import defaultdict

import pcbnew


def _seg_inter_or_collinear(a: tuple, b: tuple, c: tuple, d: tuple):
    x1, y1 = a; x2, y2 = b; x3, y3 = c; x4, y4 = d
    den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(den) > 1e-8:
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
        u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / den
        if 1e-4 < t < 1.0 - 1e-4 and 1e-4 < u < 1.0 - 1e-4:
            return t, u, (x1 + t * (x2 - x1), y1 + t * (y2 - y1))
        return None
    # Check collinear overlap
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-9:
        return None
    cross = abs((x3 - x1) * dy - (y3 - y1) * dx) / math.sqrt(l2)
    if cross > 1e-3:
        return None
    tc = ((x3 - x1) * dx + (y3 - y1) * dy) / l2
    td = ((x4 - x1) * dx + (y4 - y1) * dy) / l2
    lo, hi = max(0.0, min(tc, td)), min(1.0, max(tc, td))
    if hi - lo > 0.02:
        tm = (lo + hi) / 2
        pm = (x1 + tm * dx, y1 + tm * dy)
        l_cd2 = (x4 - x3) ** 2 + (y4 - y3) ** 2
        um = ((pm[0] - x3) * (x4 - x3) + (pm[1] - y3) * (y4 - y3)) / max(l_cd2, 1e-9)
        return tm, max(0.01, min(0.99, um)), pm
    return None


def _pt_seg_proj(p: tuple, a: tuple, b: tuple) -> tuple:
    dx, dy = b[0] - a[0], b[1] - a[1]
    l2 = dx * dx + dy * dy
    if l2 < 1e-12:
        return 0.0, a, math.hypot(p[0] - a[0], p[1] - a[1])
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
    q = (a[0] + t * dx, a[1] + t * dy)
    return t, q, math.hypot(p[0] - q[0], p[1] - q[1])


def seg_pair_min_dist(a: tuple, b: tuple, c: tuple, d: tuple) -> tuple:
    hit = _seg_inter_or_collinear(a, b, c, d)
    if hit:
        return 0.0, hit[2], hit[2]
    cands = [
        (_pt_seg_proj(a, c, d)[2], a, _pt_seg_proj(a, c, d)[1]),
        (_pt_seg_proj(b, c, d)[2], b, _pt_seg_proj(b, c, d)[1]),
        (_pt_seg_proj(c, a, b)[2], _pt_seg_proj(c, a, b)[1], c),
        (_pt_seg_proj(d, a, b)[2], _pt_seg_proj(d, a, b)[1], d),
    ]
    return min(cands, key=lambda x: x[0])


def has_same_layer_issue(segs: list) -> list:
    """Detect any same-layer centerline crossing/collinear overlap or non-local copper self-overlap."""
    issues = []
    for i, (a, b, l1, w1) in enumerate(segs):
        for c, d, l2, w2 in segs[i + 1:]:
            if l1 != l2:
                continue
            end_d = min(math.hypot(p[0] - q[0], p[1] - q[1]) for p in (a, b) for q in (c, d))
            if end_d < 0.025:
                continue
            hit = _seg_inter_or_collinear(a, b, c, d)
            if hit:
                issues.append((0.0, l1, a, b, c, d, hit[2], hit[2], min(w1, w2)))
                continue
            if end_d > 0.38:
                dist, p1, p2 = seg_pair_min_dist(a, b, c, d)
                if dist < (w1 + w2) / 2 - 0.005:
                    issues.append((dist, l1, a, b, c, d, p1, p2, min(w1, w2)))
    return issues


def _snap_factory(tol: float = 0.015):
    pts = []

    def snap(x: float, y: float, lyr: int) -> int:
        for idx, (ox, oy, ol) in enumerate(pts):
            if ol == lyr and math.hypot(x - ox, y - oy) <= tol:
                return idx
        pts.append((x, y, lyr))
        return len(pts) - 1

    return pts, snap


def _partner_net(net: str):
    pair_map = {"0": "2", "2": "0", "1": "3", "3": "1"}
    if net.startswith("A") and "_" in net:
        stem, q = net.rsplit("_", 1)
        if q in pair_map:
            return f"{stem}_{pair_map[q]}"
    if net.endswith("_P"):
        return net[:-2] + "_N"
    if net.endswith("_N"):
        return net[:-2] + "_P"
    return None


def _best_partner_tree(n_nodes: int, graph_edges: list, seg_meta: list, terminals: set, target_len: float) -> set:
    import random
    rng = random.Random(42)
    tlen = lambda ks: sum(graph_edges[e][2] for e in ks if seg_meta[e][0] == "track")
    cands = [
        _spanning_tree_pruned(n_nodes, graph_edges, terminals, maximize=False),
        _spanning_tree_pruned(n_nodes, [(u, v, 100.0 if seg_meta[i][0] != "track" else w)
                                        for i, (u, v, w) in enumerate(graph_edges)], terminals, maximize=True),
    ]
    for _ in range(80):
        noisy = [(u, v, 100.0 if seg_meta[i][0] != "track" else w * rng.uniform(0.05, 4.0))
                 for i, (u, v, w) in enumerate(graph_edges)]
        cands.append(_spanning_tree_pruned(n_nodes, noisy, terminals, maximize=True))
    return min(cands, key=lambda ks: abs(tlen(ks) - target_len))


def _spanning_tree_pruned(n_nodes: int, edges: list, terminals: set, maximize: bool = False) -> set:
    """Build min (or max, for preserving tuned meanders) spanning forest and prune non-terminal degree-1 leaves."""
    parent = list(range(n_nodes))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    order = sorted(range(len(edges)), key=lambda eid: -edges[eid][2] if maximize else edges[eid][2])
    kept = set()
    adj = defaultdict(set)
    for eid in order:
        u, v, _ = edges[eid]
        ru, rv = find(u), find(v)
        if ru != rv:
            parent[ru] = rv
            kept.add(eid)
            adj[u].add((v, eid))
            adj[v].add((u, eid))

    # Iteratively prune non-terminal leaf stubs
    changed = True
    while changed:
        changed = False
        for node in list(adj):
            if len(adj[node]) == 1 and node not in terminals:
                nbr, eid = next(iter(adj[node]))
                kept.discard(eid)
                adj[node].clear()
                adj[nbr].discard((node, eid))
                changed = True
    return kept


def clean_board(board) -> int:
    cu_layers = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
    pads_by_net = defaultdict(list)
    for fp in board.GetFootprints():
        for pd in fp.Pads():
            n = pd.GetNetname()
            if n:
                px, py = pcbnew.ToMM(pd.GetPosition().x), pcbnew.ToMM(pd.GetPosition().y)
                pads_by_net[n].append((px, py, [l for l in cu_layers if pd.IsOnLayer(l)]))

    tracks_by_net = defaultdict(list)
    vias_by_net = defaultdict(list)
    for item in list(board.GetTracks()):
        n = item.GetNetname()
        if item.GetClass() == "PCB_VIA":
            vias_by_net[n].append(item)
        elif not item.IsLocked():
            # Locked tracks are generator/template copper: never rebuilt by the cleaner.
            tracks_by_net[n].append(item)

    plane_nets = {z.GetNetname() for z in board.Zones()
                  if isinstance(z, pcbnew.ZONE) and not z.GetIsRuleArea()}
    cleaned_nets = 0
    for net, trks in tracks_by_net.items():
        if not net or net in plane_nets or len(trks) < 2:
            continue
        keep_meander = net.startswith("A") and "_" in net
        for _pass in range(4):
            raw_segs = []
            for t in trks:
                a = (pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y))
                b = (pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y))
                if math.hypot(b[0] - a[0], b[1] - a[1]) > 1e-4:
                    raw_segs.append((a, b, t.GetLayer(), pcbnew.ToMM(t.GetWidth())))
            if not has_same_layer_issue(raw_segs):
                break
            cleaned_nets += (_pass == 0)
            splits = defaultdict(lambda: [0.0, 1.0])
            bridges = []
            for i, (a, b, l1, w1) in enumerate(raw_segs):
                for j in range(i + 1, len(raw_segs)):
                    c, d, l2, w2 = raw_segs[j]
                    if l1 != l2:
                        continue
                    end_d = min(math.hypot(p[0] - q[0], p[1] - q[1]) for p in (a, b) for q in (c, d))
                    hit = _seg_inter_or_collinear(a, b, c, d)
                    if hit:
                        splits[i].append(hit[0])
                        splits[j].append(hit[1])
                        for px, py in (c, d):
                            tp, _, dp = _pt_seg_proj((px, py), a, b)
                            if dp <= 0.015 and 1e-4 < tp < 1.0 - 1e-4:
                                splits[i].append(tp)
                        for px, py in (a, b):
                            tp, _, dp = _pt_seg_proj((px, py), c, d)
                            if dp <= 0.015 and 1e-4 < tp < 1.0 - 1e-4:
                                splits[j].append(tp)
                    elif end_d > 0.38:
                        dist, p1, p2 = seg_pair_min_dist(a, b, c, d)
                        if dist < (w1 + w2) / 2 - 0.005:
                            splits[i].append(_pt_seg_proj(p1, a, b)[0])
                            splits[j].append(_pt_seg_proj(p2, c, d)[0])
                            bridges.append((p1, p2, l1, min(w1, w2)))
                for v_item in vias_by_net[net]:
                    vp = (pcbnew.ToMM(v_item.GetPosition().x), pcbnew.ToMM(v_item.GetPosition().y))
                    tv, _, dv = _pt_seg_proj(vp, a, b)
                    if dv <= 0.02 and 1e-4 < tv < 1.0 - 1e-4:
                        splits[i].append(tv)
                for px, py, plyrs in pads_by_net[net]:
                    if l1 in plyrs:
                        tp, _, dp = _pt_seg_proj((px, py), a, b)
                        if dp <= 0.02 and 1e-4 < tp < 1.0 - 1e-4:
                            splits[i].append(tp)

            pts, snap = _snap_factory(0.016)
            graph_edges, seg_meta = [], []
            seen_seg = set()
            for i, (a, b, lyr, w) in enumerate(raw_segs):
                ts = sorted(set(round(v, 5) for v in splits[i]))
                for t0, t1 in zip(ts, ts[1:]):
                    if t1 - t0 < 1e-4:
                        continue
                    p0 = (a[0] + t0 * (b[0] - a[0]), a[1] + t0 * (b[1] - a[1]))
                    p1 = (a[0] + t1 * (b[0] - a[0]), a[1] + t1 * (b[1] - a[1]))
                    u, v = snap(p0[0], p0[1], lyr), snap(p1[0], p1[1], lyr)
                    if u != v and (min(u, v), max(u, v)) not in seen_seg:
                        seen_seg.add((min(u, v), max(u, v)))
                        graph_edges.append((u, v, math.hypot(p1[0] - p0[0], p1[1] - p0[1])))
                        seg_meta.append(("track", pts[u][:2], pts[v][:2], lyr, w, None))
            for p1, p2, lyr, w in bridges:
                u, v = snap(p1[0], p1[1], lyr), snap(p2[0], p2[1], lyr)
                if u != v and (min(u, v), max(u, v)) not in seen_seg:
                    seen_seg.add((min(u, v), max(u, v)))
                    graph_edges.append((u, v, 0.01))
                    seg_meta.append(("track", pts[u][:2], pts[v][:2], lyr, w, None))
            for v_idx, v_item in enumerate(vias_by_net[net]):
                vx, vy = pcbnew.ToMM(v_item.GetPosition().x), pcbnew.ToMM(v_item.GetPosition().y)
                v_nodes = [snap(vx, vy, l) for l in cu_layers]
                for a_n, b_n in zip(v_nodes, v_nodes[1:]):
                    graph_edges.append((a_n, b_n, 0.05))
                    seg_meta.append(("via", None, None, None, None, v_idx))
            terminals = set()
            for px, py, plyrs in pads_by_net[net]:
                p_nodes = [snap(px, py, l) for l in plyrs]
                terminals.add(p_nodes[0])
                for a_n, b_n in zip(p_nodes, p_nodes[1:]):
                    graph_edges.append((a_n, b_n, 0.0))
                    seg_meta.append(("pad_pth", None, None, None, None, None))

            pnet = _partner_net(net)
            if pnet and pnet in tracks_by_net:
                plen = sum(math.hypot(pcbnew.ToMM(t.GetEnd().x - t.GetStart().x),
                                      pcbnew.ToMM(t.GetEnd().y - t.GetStart().y)) for t in tracks_by_net[pnet])
                kept = _best_partner_tree(len(pts), graph_edges, seg_meta, terminals, plen)
            else:
                kept = _spanning_tree_pruned(len(pts), graph_edges, terminals, maximize=False)
            ni = trks[0].GetNet()
            for t in trks:
                board.Remove(t)
            kept_vias = {seg_meta[eid][5] for eid in kept if seg_meta[eid][0] == "via"}
            rem_vias = []
            for v_idx, v_item in enumerate(vias_by_net[net]):
                if v_idx not in kept_vias:
                    board.Remove(v_item)
                else:
                    rem_vias.append(v_item)
            vias_by_net[net] = rem_vias
            new_trks = []
            for eid in sorted(kept):
                kind, p0, p1, lyr, w, _ = seg_meta[eid]
                if kind == "track":
                    nt = pcbnew.PCB_TRACK(board)
                    nt.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(p0[0]), pcbnew.FromMM(p0[1])))
                    nt.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(p1[0]), pcbnew.FromMM(p1[1])))
                    nt.SetLayer(lyr); nt.SetWidth(pcbnew.FromMM(w)); nt.SetNet(ni)
                    board.Add(nt); new_trks.append(nt)
            trks = new_trks
            tracks_by_net[net] = new_trks
    return cleaned_nets
