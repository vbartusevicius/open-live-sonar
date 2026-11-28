#!/usr/bin/env python3
"""Place and write the 2x4 32-ch RX split boards, TX board, and ECP5 carrier boards (run in fls-pcb container).

    docker compose run --rm -T pcb hardware/pipeline/build_boards.py                 # all boards
    docker compose run --rm -T pcb hardware/pipeline/build_boards.py carrier-32      # subset by name
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "hardware" / "pipeline"), str(ROOT / "mechanical")]

from fls_mech.params import for_channels  # noqa: E402
from fls_pcb import kicad_board, place  # noqa: E402
from fls_pcb.carrier import HV_NETS  # noqa: E402
from fls_pcb.layout import (  # noqa: E402
    adc_keepouts, board_holes, carrier_cutouts, carrier_dims, carrier_keepouts, gnd_plane_poly, keepouts, tx_keepouts,
)
from fls_pcb.pocket_poe import (  # noqa: E402
    POCKET_CR, POCKET_H, POCKET_W, place_pocket_poe, pocket_poe_circuit, pocket_poe_keepouts,
)


def main() -> None:
    only = set(sys.argv[1:])
    out = ROOT / "build" / "pcb" / "v2-1row-120deg"
    p = for_channels(32)
    rx_planes = ("GND",)
    specs = []
    if not only or {"rx-front-32", "rx-adc-32"} & only:
        (fc, fp, ff), (ac, ap, af) = place.rx_split(p)
        specs.extend([
            ("rx-front-32", (fc, fp, ff), keepouts(p), p.mod_w, p.mod_h, 0.10, 4, 0.12, rx_planes, p, 0.0, (), None),
            ("rx-adc-32", (ac, ap, af), adc_keepouts(p), p.mod_w, p.adc_h, 0.10, 4, 0.12, rx_planes, p, 0.0, (), None),
        ])
    if not only or "tx-board" in only:
        specs.append(("tx-board", place.tx(p), tx_keepouts(p), p.tx_pcb_w, p.mod_h, 1.0, 4, 0.25, (), p, 0.0, (), None))
    hv_cls = {"HV": {"clearance": 1.00, "track_width": 0.25, "nets": list(HV_NETS)}}
    if not only or "carrier" in only:
        cw, ch_h, cr = carrier_dims(p)
        c_pls = (("GND", 1, gnd_plane_poly(p)),)
        specs.append(("carrier", place.carrier(p), carrier_keepouts(p), cw, ch_h, 0.10, 4, 0.12, c_pls,
                      p, cr, carrier_cutouts(p), hv_cls))
    if not only or "carrier-128" in only:
        p128 = for_channels(128)
        cw4, ch4, cr4 = carrier_dims(p128)
        c_pls4 = (("GND", 1, gnd_plane_poly(p128)),)
        specs.append(("carrier-128", place.carrier(p128), carrier_keepouts(p128), cw4, ch4, 0.10, 4, 0.12, c_pls4,
                      p128, cr4, carrier_cutouts(p128), hv_cls))
    if not only or "pocket-poe" in only:
        specs.append(("pocket-poe", place_pocket_poe(pocket_poe_circuit()), pocket_poe_keepouts(),
                      POCKET_W, POCKET_H, 0.10, 4, 0.12, ("GND",), p, POCKET_CR, (), None))
    for name, (c, placed, failed), keep, w, h, clr, n, trk, pls, pm, cr, cuts, xcls in specs:
        if only and name not in only:
            continue
        assert not failed, f"{name} unplaced parts: {failed[:10]}"
        bdir = out / name
        bdir.mkdir(parents=True, exist_ok=True)
        f = bdir / f"{name}.kicad_pcb"
        kicad_board.write(str(f), c, placed, keep, w, h, planes=pls, clearance=clr, layers=n, track_width=trk,
                          holes=board_holes(name, pm), corner_r=cr, cutouts=cuts, extra_classes=xcls)
        print(f.relative_to(ROOT), "layers", n, "parts", len(c.parts), "placed", len(placed), "unplaced", failed)


if __name__ == "__main__":
    main()
