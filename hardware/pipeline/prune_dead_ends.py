#!/usr/bin/env python3
"""Iteratively prune dangling track ends and isolated vias on a .kicad_pcb.

A track segment endpoint is dead when no other same-net object (track end,
via, or pad on a matching layer) shares that point; a via is dead when no
track/pad attaches to it at all. Repeat to fixpoint so stub chains and
dead via trees are removed. args: in_pcb out_pcb
"""
import sys
import pcbnew

mm = pcbnew.ToMM


def _q(v):
    if not hasattr(v, 'x'):
        return None
    return (round(mm(v.x), 3), round(mm(v.y), 3))


def _ends(t):
    for m in ("GetStart", "GetEnd"):
        v = getattr(t, m)()
        if hasattr(v, "x"):
            yield _q(v)


def main() -> int:
    b = pcbnew.LoadBoard(sys.argv[1])
    # collect pad attachment points: (xy, layer-side) — pads anchor anything
    # that ends inside their copper
    pad_pts = []
    for fp in b.GetFootprints():
        for p in fp.Pads():
            pad_pts.append((_q(p.GetPosition()),
                            'F' if p.IsOnLayer(pcbnew.F_Cu) else 'B',
                            p.GetNetname()))
    removed = 0
    while True:
        tracks = list(b.GetTracks())
        deg = {}
        via_pts = set()
        pad_xy = {(x, y): n for (x, y), _, n in pad_pts}
        for t in tracks:
            if t.GetClass() == 'PCB_VIA':
                via_pts.add((_q(t.GetStart()), t.GetNetname()))
                continue
            for v in _ends(t):
                deg[(v, t.GetNetname())] = deg.get((v, t.GetNetname()), 0) + 1
        # vias and pads anchor their net's endpoint
        for pt in via_pts:
            deg[pt] = deg.get(pt, 0) + 2
        for (x, y), n in pad_xy.items():
            deg[((x, y), n)] = deg.get(((x, y), n), 0) + 2
        dead_track = None
        for t in tracks:
            if t.GetClass() == 'PCB_VIA':
                continue
            for v in _ends(t):
                if deg.get((v, t.GetNetname()), 0) == 1:
                    dead_track = t
                    break
            if dead_track:
                break
        if dead_track is None:
            # isolated via: no track endpoint shares its point
            dead_via = None
            for t in tracks:
                if t.GetClass() != 'PCB_VIA':
                    continue
                key = (_q(t.GetStart()), t.GetNetname())
                attached = False
                for u in tracks:
                    if u is t or u.GetClass() == 'PCB_VIA':
                        continue
                    if u.GetNetname() != t.GetNetname():
                        continue
                    if key[0] in _ends(u):
                        attached = True
                        break
                if not attached and deg.get(key, 0) == 2:  # only its own +2
                    # still anchored if a pad sits at the point
                    if pad_xy.get(key[0]) != key[1]:
                        dead_via = t
                        break
            if dead_via is None:
                break
            b.Remove(dead_via)
            removed += 1
            continue
        b.Remove(dead_track)
        removed += 1
    b.Save(sys.argv[2])
    print('removed', removed)
    return 0


if __name__ == '__main__':
    sys.exit(main())
