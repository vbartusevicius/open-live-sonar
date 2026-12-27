#!/usr/bin/env python3
"""Join R1xx F.Cu pads to orphaned B.Cu stubs: via at pad + B.Cu track stub->pad."""
import re, sys
import pcbnew
from pcbnew import VECTOR2I

def IU(mm):
    return int(round(mm * 1e6))

def mm(v):
    return (v.x / 1e6, v.y / 1e6)

def main(board_in, board_out):
    b = pcbnew.LoadBoard(board_in)
    bcu = b.GetLayerID("B.Cu")
    pads = []
    for fp in b.GetFootprints():
        if not re.fullmatch(r"R1\d\d", fp.GetReference()):
            continue
        for p in fp.Pads():
            pads.append((fp.GetReference(), p))
    prefer = [b.GetLayerID(n) for n in ("F.Cu", "In2.Cu")]
    endpoints = []  # (x,y,net,layer)
    for t in b.GetTracks():
        if t.GetClass() != "PCB_TRACK":
            continue
        for v in (t.GetStart(), t.GetEnd()):
            endpoints.append((v.x, v.y, t.GetNetname(), t.GetLayer()))
    added = 0
    for ref, p in pads:
        net = p.GetNetname()
        if net in ("", "No Net"):
            continue
        pos = p.GetPosition()
        # pad already has same-net copper at its position?
        done = any(abs(x - pos.x) < IU(0.35) and abs(y - pos.y) < IU(0.35)
                   and n == net for x, y, n, _ in endpoints)
        if done:
            continue
        # nearest same-net B.Cu endpoint within 3 mm
        best = None
        for x, y, n, lay in endpoints:
            if n != net or (net.startswith("PVDF") and lay not in prefer):
                continue
            d2 = (x - pos.x) ** 2 + (y - pos.y) ** 2
            if d2 < IU(3.0) ** 2 and (best is None or d2 < best[0]):
                best = (d2, x, y, lay)
        if best is None:
            print(ref, net, "NO endpoint near", mm(pos))
            continue
        tr = pcbnew.PCB_TRACK(b)
        tr.SetStart(VECTOR2I(best[1], best[2]))
        tr.SetEnd(VECTOR2I(pos.x, pos.y))
        tr.SetWidth(IU(0.2))
        tr.SetLayer(best[3])
        tr.SetNet(p.GetNet())
        b.Add(tr)
        if best[3] != prefer[0]:
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(VECTOR2I(pos.x, pos.y))
            v.SetWidth(IU(0.45))
            v.SetDrill(IU(0.2))
            v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetNet(p.GetNet())
            b.Add(v)
        added += 1
        print(ref, net, mm(pos), "<-", (best[1] / 1e6, best[2] / 1e6))
    pcbnew.SaveBoard(board_out, b)
    print("added", added)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
