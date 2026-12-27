#!/usr/bin/env python3
"""Rip sensitive-net copper from forbidden layers (B.Cu, In1.Cu, In3.Cu)."""
import sys
import pcbnew

FORBID = {"B.Cu", "In1.Cu", "In3.Cu"}
SENS_PREFIX = ("PVDF", "LIN", "FB", "VCM")

def main(board_in, board_out):
    b = pcbnew.LoadBoard(board_in)
    names = {n: b.GetLayerID(n) for n in FORBID}
    _DETACHED = []
    ripped = 0
    for t in list(b.GetTracks()):
        net = t.GetNetname()
        if not any(net.startswith(p) for p in SENS_PREFIX):
            continue
        if t.GetClass() == "PCB_VIA":
            if t.GetNetname().startswith("PVDF"):
                continue  # keep plated stack; pruning decides
            continue
        if t.GetLayer() in names.values():
            b.Remove(t)
            _DETACHED.append(t)
            ripped += 1
    pcbnew.SaveBoard(board_out, b)
    print("ripped", ripped)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
