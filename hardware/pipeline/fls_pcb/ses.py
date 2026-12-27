"""Import a Freerouting Specctra session (.ses) into a pcbnew board: wires → tracks, vias → vias.

KiCad 8's ImportSpecctraSES returns False on these files without a reason, so this does it directly.
"""

import re

import pcbnew


def _tokens(text):
    return re.findall(r'\(|\)|"[^"]*"|[^\s()]+', text)


def _tree(tokens):
    stack, cur = [], []
    for t in tokens:
        if t == "(":
            stack.append(cur)
            cur = []
        elif t == ")":
            done, cur = cur, stack.pop()
            cur.append(done)
        else:
            cur.append(t.strip('"'))
    return cur


def _find(node, name):
    if isinstance(node, list):
        if node and node[0] == name:
            yield node
        for ch in node:
            yield from _find(ch, name)


def load(board, path) -> dict:
    tree = _tree(_tokens(open(path, encoding="utf-8").read()))
    res = next(_find(tree, "resolution"))
    scale = {"um": 1e-3, "mm": 1.0, "mil": 0.0254}[res[1]] / float(res[2])           # → mm per unit
    to = lambda v: pcbnew.FromMM(float(v) * scale)                                    # noqa: E731
    layers = {board.GetLayerName(i): i for i in range(pcbnew.PCB_LAYER_ID_COUNT)}
    nets = board.GetNetsByName()
    seen_t = [(t.GetLayer(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)
              for t in board.GetTracks() if t.GetClass() != "PCB_VIA"]
    seen_v = [(v.GetPosition().x, v.GetPosition().y)
              for v in board.GetTracks() if v.GetClass() == "PCB_VIA"]
    count = {"tracks": 0, "vias": 0}
    for net in _find(tree, "net"):
        ni = nets[net[1]] if nets.has_key(net[1]) else None
        for wire in (n for n in net if isinstance(n, list) and n[0] == "wire"):
            path_ = next(_find(wire, "path"))
            layer, width, pts = path_[1], to(path_[2]), path_[3:]
            xy = [(to(pts[i]), -to(pts[i + 1])) for i in range(0, len(pts) - 1, 2)]
            for (x0, y0), (x1, y1) in zip(xy, xy[1:]):
                if (x0, y0) == (x1, y1):
                    continue
                lid = layers[layer]
                if any(sl == lid and ((abs(ax - x0) < 2000 and abs(ay - y0) < 2000 and abs(bx - x1) < 2000 and abs(by - y1) < 2000)
                                      or (abs(ax - x1) < 2000 and abs(ay - y1) < 2000 and abs(bx - x0) < 2000 and abs(by - y0) < 2000))
                       for sl, ax, ay, bx, by in seen_t):
                    continue
                seen_t.append((lid, x0, y0, x1, y1))
                t = pcbnew.PCB_TRACK(board)
                t.SetStart(pcbnew.VECTOR2I(x0, y0))
                t.SetEnd(pcbnew.VECTOR2I(x1, y1))
                t.SetWidth(width)
                t.SetLayer(lid)
                if ni:
                    t.SetNet(ni)
                board.Add(t)
                count["tracks"] += 1
        for via in (n for n in net if isinstance(n, list) and n[0] == "via"):
            size, drill = (float(v) / 1000 for v in re.search(r"(\d+):(\d+)_um", via[1]).groups())
            vx, vy = to(via[2]), -to(via[3])
            if any(abs(vx - ox) < 2000 and abs(vy - oy) < 2000 for ox, oy in seen_v):
                continue
            seen_v.append((vx, vy))
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(pcbnew.VECTOR2I(vx, vy))
            v.SetWidth(pcbnew.FromMM(size))
            v.SetDrill(pcbnew.FromMM(drill))
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            if ni:
                v.SetNet(ni)
            board.Add(v)
            count["vias"] += 1
    from .clean_tracks import clean_board
    from .smooth_tracks import smooth_board
    count["cleaned_nets"] = clean_board(board)
    count["smoothed_jogs"] = smooth_board(board)
    # Strip redundant plane-net tracks routed on their own filled inner copper zone when the zone already connects them
    # KiCad 10: Zones() can yield untyped SwigPyObject proxies after track edits; keep real ZONEs only.
    plane_lyrs = {z.GetLayer(): z.GetNetname() for z in board.Zones()
                  if isinstance(z, pcbnew.ZONE) and not z.GetIsRuleArea()}
    cand_trks = [t for t in list(board.GetTracks())
                 if t.GetClass() != "PCB_VIA" and plane_lyrs.get(t.GetLayer()) == t.GetNetname()]
    if cand_trks:
        filler = pcbnew.ZONE_FILLER(board)
        filler.Fill(board.Zones())
        for t in cand_trks:
            board.Remove(t)
        board.BuildConnectivity()
        if board.GetConnectivity().GetUnconnectedCount(False) != 0:
            for t in cand_trks:
                board.Add(t)
    return count
