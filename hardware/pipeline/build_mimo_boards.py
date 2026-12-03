#!/usr/bin/env python3
"""Place and write the clean-sheet 4x64 FDM-MIMO 4-layer zero-BGA boards (ADR-0039).

    docker compose run --rm -T pcb hardware/pipeline/build_mimo_boards.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "hardware" / "pipeline")]

from fls_pcb import kicad_board  # noqa: E402
from fls_pcb.mimo_4x64 import (  # noqa: E402
    CAR_H, CAR_HOLES, CAR_W, MIMO_HV_NETS, RX_H, RX_HOLES, RX_W, TX_H, TX_HOLES, TX_W,
    hole_keepouts, place_mimo_carrier, place_mimo_rx_32, place_mimo_tx_4ch,
)


def main() -> None:
    only = set(sys.argv[1:])
    out = ROOT / "build" / "pcb" / "mimo-4x64"
    # IPC-2221B B4 conformal-coated +-100 V clearance = 0.45 mm (clears SOIC-8 TC6320 0.67 mm inter-pad gap)
    hv_cls = {"HV": {"clearance": 0.45, "track_width": 0.20, "nets": list(MIMO_HV_NETS)}}

    specs = [
        ("mimo-rx-32", place_mimo_rx_32, RX_W, RX_H, 0.10, 4, 0.10, ("GND",), RX_HOLES, None),
        ("mimo-tx-4ch", place_mimo_tx_4ch, TX_W, TX_H, 0.10, 4, 0.20, (), TX_HOLES, hv_cls),
        ("mimo-carrier", place_mimo_carrier, CAR_W, CAR_H, 0.10, 4, 0.12, ("GND",), CAR_HOLES, None),
    ]
    for name, placer, w, h, clr, layers, trk, pls, holes, xcls in specs:
        if only and name not in only:
            continue
        c, placed, failed = placer()
        assert not failed, f"{name} unplaced: {failed}"
        bdir = out / name
        bdir.mkdir(parents=True, exist_ok=True)
        pcb_path = bdir / f"{name}.kicad_pcb"
        kicad_board.write(str(pcb_path), c, placed, hole_keepouts(holes), w, h, planes=pls, clearance=clr,
                          layers=layers, track_width=trk, holes=holes, extra_classes=xcls)
        print(pcb_path.relative_to(ROOT), "layers", layers, "parts", len(c.parts), "placed", len(placed))


if __name__ == "__main__":
    main()
