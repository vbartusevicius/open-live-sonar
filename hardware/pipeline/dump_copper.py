"""Copper of a board as JSON for crosstalk.py: python3 dump_copper.py BOARD.kicad_pcb OUT.json (inside the eda image)."""
import json
import sys

import pcbnew as k

b = k.LoadBoard(sys.argv[1]); mm = lambda p: [round(k.ToMM(p.x) - 100, 3), round(k.ToMM(p.y) - 50, 3)]; name = lambda q: q.GetNetname().split("/")[-1] if "Receivers" not in q.GetNetname() else q.GetNetname()
out = {"tracks": [], "vias": [], "pads": []}
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA": out["vias"].append([name(t), *mm(t.GetPosition())])
    else: out["tracks"].append([name(t), b.GetLayerName(t.GetLayer()), *mm(t.GetStart()), *mm(t.GetEnd()), round(k.ToMM(t.GetWidth()), 3)])
for f in b.GetFootprints():
    for q in f.Pads(): r = q.GetBoundingBox(); out["pads"].append([name(q), f.GetReference(), q.GetNumber(), "both" if q.GetAttribute() == k.PAD_ATTRIB_PTH else "F.Cu", *mm(q.GetPosition()), round(k.ToMM(r.GetWidth()), 2), round(k.ToMM(r.GetHeight()), 2)])
json.dump(out, open(sys.argv[2], "w"))
