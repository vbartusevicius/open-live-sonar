#!/usr/bin/env python3
"""Dump the routed mimo-rx-slice template's intra-slice copper to rx_slice_template.json
(coords relative to the cell origin at 1.0,1.0; plane nets excluded — they are re-stubbed
per board by _add_plane_vias).  Runs in the eda image:

    docker compose run --rm -T eda "python3 hardware/pipeline/extract_rx_slice.py \
        build/pcb/mimo-4x64/mimo-rx-slice/mimo-rx-slice-routed.kicad_pcb"
"""

import json
import sys
from pathlib import Path

import pcbnew

ORIGIN = (1.0, 1.0)
def main() -> None:
    src = Path(sys.argv[1])
    board = pcbnew.LoadBoard(str(src))
    ox, oy = ORIGIN
    tracks, vias = [], []
    for t in board.GetTracks():
        net = t.GetNetname()
        if t.GetClass() == "PCB_VIA":
            v = t
            vias.append([net, round(pcbnew.ToMM(v.GetPosition().x) - ox, 4),
                         round(pcbnew.ToMM(v.GetPosition().y) - oy, 4),
                         round(pcbnew.ToMM(v.GetWidth()), 4), round(pcbnew.ToMM(v.GetDrill()), 4)])
        else:
            tracks.append([net, board.GetLayerName(t.GetLayer()),
                           round(pcbnew.ToMM(t.GetStart().x) - ox, 4),
                           round(pcbnew.ToMM(t.GetStart().y) - oy, 4),
                           round(pcbnew.ToMM(t.GetEnd().x) - ox, 4),
                           round(pcbnew.ToMM(t.GetEnd().y) - oy, 4),
                           round(pcbnew.ToMM(t.GetWidth()), 4)])
    out = src.parents[1] / "rx_slice_template.json"
    out.write_text(json.dumps({"origin": list(ORIGIN), "tracks": tracks, "vias": vias}, indent=0))
    print(out, len(tracks), "tracks", len(vias), "vias")


if __name__ == "__main__":
    main()
