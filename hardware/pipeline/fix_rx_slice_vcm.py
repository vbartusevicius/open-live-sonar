#!/usr/bin/env python3
"""Post-route repair for the mimo-rx-slice template: bridge the two VCM islands.

FastRoute leaves R100/R101 (B.Cu bias) unjoined from the F.Cu VCM spine at x=7.2.
A through via at board (7.25, 4.6) overlaps the spine (same net) and clears
LIN0 (x6.82 vertical), AIN0 (B y3.87) and the PVDF1 B diagonal. A single B.Cu
jog from the B-track end (7.62, 6.23) reaches it. Deterministic repair run once
on the freshly imported routed template before copper extraction.
"""

import sys
from pathlib import Path

import pcbnew

BOARD = Path(sys.argv[1])
VIA = pcbnew.VECTOR2I_MM(7.25, 5.2)
SEGMENTS = [
    (pcbnew.B_Cu, pcbnew.VECTOR2I_MM(7.62, 6.23), pcbnew.VECTOR2I_MM(7.25, 5.2)),
]


def main() -> None:
    board = pcbnew.LoadBoard(str(BOARD))
    vcm = board.GetNetInfo().GetNetItem("VCM")
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(VIA)
    via.SetNet(vcm)
    via.SetWidth(pcbnew.FromMM(0.45))
    via.SetDrill(pcbnew.FromMM(0.2))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    via.SetViaType(pcbnew.VIATYPE_THROUGH)
    board.Add(via)
    for layer, a, b in SEGMENTS:
        trk = pcbnew.PCB_TRACK(board)
        trk.SetLayer(layer)
        trk.SetStart(a)
        trk.SetEnd(b)
        trk.SetNet(vcm)
        trk.SetWidth(pcbnew.FromMM(0.24))
        board.Add(trk)
    filler = pcbnew.ZONE_FILLER(board)
    zones = [board.GetArea(i) for i in range(board.GetAreaCount())]
    filler.Fill(zones)
    board.Save(str(BOARD))
    print("VCM via at (7.25, 4.6) + B jog")


if __name__ == "__main__":
    main()
