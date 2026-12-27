"""Rip UNLOCKED tracks/vias near each flagged DRC violation position
(router copper crossing locked prewires), then save for a re-route pass.
Usage: rip_violations.py <board.kicad_pcb> <drc.json>
"""
import json
import math
import sys

import pcbnew

VIOL = {"tracks_crossing", "shorting_items", "clearance"}
R = 0.45  # mm radius around violation pos


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def main() -> None:
    bpath, dpath = sys.argv[1], sys.argv[2]
    board = pcbnew.LoadBoard(bpath)
    pts = set()
    for v in json.load(open(dpath))["violations"]:
        if v["type"] in VIOL:
            for it in v["items"]:
                pts.add((round(it["pos"]["x"], 3), round(it["pos"]["y"], 3)))
    removed = 0
    for t in list(board.Tracks()):
        if t.IsLocked():
            continue
        hit = False
        if isinstance(t, pcbnew.PCB_VIA):
            p = t.GetPosition()
            hit = any(math.hypot(x - pcbnew.ToMM(p.x), y - pcbnew.ToMM(p.y)) < R
                      for x, y in pts)
        else:
            s, e = t.GetStart(), t.GetEnd()
            ax, ay = pcbnew.ToMM(s.x), pcbnew.ToMM(s.y)
            bx, by = pcbnew.ToMM(e.x), pcbnew.ToMM(e.y)
            hit = any(seg_dist(x, y, ax, ay, bx, by) < R for x, y in pts)
        if hit:
            board.Remove(t)
            removed += 1
    pcbnew.SaveBoard(bpath, board)
    print("ripped", removed, "unlocked items at", len(pts), "violation sites")


if __name__ == "__main__":
    main()
