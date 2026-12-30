#!/usr/bin/env python3
"""Place and write the clean-sheet 4x64 FDM-MIMO 4-layer zero-BGA boards (ADR-0039).

    docker compose run --rm -T eda "python3 hardware/pipeline/build_mimo_boards.py"
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "hardware" / "pipeline")]

from fls_pcb import kicad_board  # noqa: E402
from fls_pcb.mimo_4x64 import (  # noqa: E402
    CAR_H, CAR_HOLES, CAR_W, MIMO_HVN_NETS, MIMO_HVP_NETS, MIMO_HVX_NETS,
    PVDF_H, PVDF_HOLES, PVDF_W, RX_CHMAP, SLICE_PX, SLICE_PY, SLICE_W, SLICE_H,
    SLICE_X0, SLICE_Y0,
    RX_H, RX_HOLES, RX_W, TX_H, TX_HOLES, TX_W,
    hole_keepouts, place_mimo_carrier, place_mimo_pvdf_array, place_mimo_rx_32, place_mimo_rx_slice,
    place_mimo_tx_4ch,
)

# 6-layer stack for mimo-rx-32 / mimo-rx-slice: F=analog parts+short stubs, In1=GND,
# In2=analog signals ONLY (PVDF/LIN/FB/AO/RG/VCM/+5VA/+3V3A), In3=GND (moved from In4:
# the 1M-ohm-biased 25-74 pF PVDF nodes couple capacitively; SDO/SCLK bursts measured
# up to ~28 mV injected into a PVDF node when sharing In2/In3 with no plane between —
# see hardware/pipeline/tests/test_rx_crosstalk.py), In4=digital+power ONLY
# (SDO*/SCLK*/CS*/GAIN_SEL/CAL/+5V_IN/+3V3_IN), B=digital pads+parts.
# In2 is a stripline sandwiched between the In1 and In3 GND pours; In4 is referenced
# to the same In3 pour. Enforcement post-route: hardware/pipeline/enforce_rx_layers.py
# (fastroute 0.1.14 ignores Specctra (circuit (use_layer ...))).
RX_PLANES = (("GND", 1), ("GND", 3))


# Straight buses across the slices (METHOD stage 1): every shared net gets one
# In3 horizontal bus per row in the widened row channel (PY-15.3 = 3.3 mm), an
# F.Cu drop + via from each cell's bottom tap stub end (rel (tx,14.5)), and an
# In2 trunk in a column channel / margin joining the four row buses. Buses and
# trunks are on different layers, so bus extensions reach their trunk junction
# vias without crossing anything. Trunk -> driver hookup is left to the router.
LANE_REL = {"+5VA": 15.70, "VCM": 16.15, "+3V3A": 16.60,
            "GAIN_SEL": 17.05, "CS": 17.50, "SCLK": 17.95}
# Layer split (see RX_PLANES): quiet analog buses live on In2 (shielded by In1+In3
# GND), digital buses on In4 (referenced to In3 GND). F.Cu drops stay <= 2.6 mm.
_QUIET = ("+5VA", "VCM", "+3V3A")
_BUS_LY = lambda net: "In2.Cu" if net in _QUIET else "In4.Cu"  # noqa: E731
BUS_NETS = (  # (net, tap rel-x, columns, lane key, trunk x)
    ("+5VA",     1.6, (0, 1, 2, 3), "+5VA",     0.65),
    ("VCM",      7.2, (0, 1, 2, 3), "VCM",      1.15),
    ("+3V3A",   11.4, (0, 1, 2, 3), "+3V3A",   56.15),
    ("GAIN_SEL", 8.6, (0, 1, 2, 3), "GAIN_SEL", 1.65),
    ("CS_L",     4.4, (0, 1),       "CS",      15.40),
    ("CS_R",     4.4, (2, 3),       "CS",      42.60),
    ("SCLK_L",   5.8, (0, 1),       "SCLK",    29.00),
    ("SCLK_R",   5.8, (2, 3),       "SCLK",    56.60),
)
TAP_Y = 14.0
SDO_TAP_XS = (3.0, 10.0)


def rx_bus_prewires():
    wires, vias = [], []
    for net, tx, cols, lkey, txk in BUS_NETS:
        ly = LANE_REL[lkey]
        tap_xs = [SLICE_X0 + c * SLICE_PX + tx for c in cols]
        xs = sorted(set(tap_xs + [txk]))
        # Trunk + every row bus are split at each junction point: Specctra/fastroute
        # only merges wires at endpoints, so T-junctions must be graph nodes.
        row_ys = [SLICE_Y0 + r * SLICE_PY + ly for r in range(4)]
        for ya, yb in zip(row_ys, row_ys[1:]):
            wires.append((net, _BUS_LY(net), txk, ya, txk, yb, 0.24))
        for r in range(4):
            cy = SLICE_Y0 + r * SLICE_PY
            by = cy + ly
            for xa, xb in zip(xs, xs[1:]):
                wires.append((net, _BUS_LY(net), xa, by, xb, by, 0.24))
            vias.append((net, txk, by, 0.45, 0.2))
            for txa in tap_xs:
                wires.append((net, "F.Cu", txa, cy + TAP_Y, txa, by, 0.1))
                vias.append((net, txa, by, 0.45, 0.2))
    return wires, vias


def rx_sdo_drops():
    """Extend each SDO tap stub end 1.0 mm into the row channel for the router."""
    wires = []
    for pair in range(16):
        col, row = pair % 4, pair // 4
        ox, oy = SLICE_X0 + col * SLICE_PX, SLICE_Y0 + row * SLICE_PY
        cha, chb = RX_CHMAP[pair]
        for net, tx in ((f"SDO{cha}", SDO_TAP_XS[0]), (f"SDO{chb}", SDO_TAP_XS[1])):
            wires.append((net, "F.Cu", ox + tx, oy + TAP_Y, ox + tx, oy + TAP_Y + 1.0, 0.1))
    return wires


def rx_j1_fanout() -> tuple:
    """Staggered stub+via fanout for J1's edge-side inner row (pins 1-25).

    The 2x25 0.5 mm B2B inner row cannot be escaped between the outer row's 0.2 mm
    pad gaps at 0.1 mm rules; each inner pad instead drops a short B.Cu stub into the
    2.6 mm row corridor to a via (two staggered y's avoid via-via clearance), so the
    router continues those nets on the inner layers under the connector.
    """
    from fls_pcb.orient_passives import pad_xy
    from fls_pcb.mimo_4x64 import mimo_rx_32_circuit
    c = mimo_rx_32_circuit()
    pin_net = {}
    for name, pins in c.nets.items():
        for ref, pin in pins:
            if ref == "J1":
                pin_net[pin] = name
    wires, vias = [], []
    for p in range(1, 26):
        x, y = pad_xy("b2b_50_mate", RX_W / 2.0, RX_H - 5.0, 90, "B", str(p))
        vy = y - (1.6 if p % 2 else 2.4)
        wires.append((pin_net[str(p)], "B.Cu", x, y - 0.45, x, vy, 0.1))
        vias.append((pin_net[str(p)], x, vy, 0.45, 0.2))
    return wires, vias


def _clip_seg(x0, y0, x1, y1, xa, ya, xb, yb):
    """Liang-Barsky clip of a segment to the rect; None if fully outside."""
    t0, t1 = 0.0, 1.0
    dx, dy = x1 - x0, y1 - y0
    for p, q in ((-dx, x0 - xa), (dx, xb - x0), (-dy, y0 - ya), (dy, yb - y0)):
        if abs(p) < 1e-12:
            if q < 0:
                return None
        else:
            t = q / p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return None
    return (x0 + t0 * dx, y0 + t0 * dy, x0 + t1 * dx, y0 + t1 * dy)


def rx_jpvdf_fanout() -> tuple:
    """Same staggered stub+via fanout for J_PVDF's edge-side row (pins 26-50, y < centre):
    stub upward on F.Cu into the inter-row corridor, via into inner layers."""
    from fls_pcb.orient_passives import pad_xy
    from fls_pcb.mimo_4x64 import mimo_rx_32_circuit
    c = mimo_rx_32_circuit()
    pin_net = {}
    for name, pins in c.nets.items():
        for ref, pin in pins:
            if ref == "J_PVDF":
                pin_net[pin] = name
    wires, vias = [], []
    for p in range(26, 51):
        x, y = pad_xy("b2b_50", RX_W / 2.0, 8.5, 90, "F", str(p))
        vy = y + (1.6 if p % 2 else 2.4)
        wires.append((pin_net[str(p)], "F.Cu", x, y + 0.45, x, vy, 0.1))
        vias.append((pin_net[str(p)], x, vy, 0.45, 0.2))
    return wires, vias


def rx_slice_prewires(out: Path):
    """Replay the routed slice template copper 16x by translation + per-slice net rename."""
    tpl = json.loads((out / "rx_slice_template.json").read_text())
    wires, vias = [], []
    for pair in range(16):
        col, row = pair % 4, pair // 4
        ox, oy = SLICE_X0 + col * SLICE_PX, SLICE_Y0 + row * SLICE_PY
        cha, chb = RX_CHMAP[pair]

        def nm(n):
            if n in ("CS_L", "SCLK_L") and col >= 2:
                return n[:-1] + "R"
            if n.endswith("0"):
                return n[:-1] + str(cha)
            if n.endswith("1"):
                return n[:-1] + str(chb)
            return n

        kept, clipped_pts = [], set()
        for net, lname, x0, y0, x1, y1, tw in tpl["tracks"]:
            # Clip template copper to the cell rect instead of dropping whole segments:
            # tracks that dip into the standalone slice's margin still carry in-cell
            # connectivity — truncating them at the boundary preserves it, while the
            # margin excursions (which would collide with neighbours) are removed.
            seg = _clip_seg(x0, y0, x1, y1, -0.15, -0.15, SLICE_W + 0.15, SLICE_H + 0.15)
            if seg is None:
                continue
            cx0, cy0, cx1, cy1 = seg
            for old, new in (((x0, y0), (cx0, cy0)), ((x1, y1), (cx1, cy1))):
                if old != new:
                    clipped_pts.add((round(new[0], 3), round(new[1], 3)))
            kept.append((net, lname, cx0, cy0, cx1, cy1, tw))
        cell_vias = []
        for net, vx, vy, vd, vdr in tpl["vias"]:
            if vx < -0.15 or vx > SLICE_W + 0.15 or vy < -0.15 or vy > SLICE_H + 0.15:
                continue
            cell_vias.append((net, vx, vy, vd, vdr))
        via_pts = {(round(vx, 3), round(vy, 3)) for _, vx, vy, _, _ in cell_vias}
        # Prune dangling clipped spurs: a boundary-clipped endpoint feeding a wire
        # chain that no longer reaches a pad/via is a dead stub (e.g. the +5VA
        # left-edge feed climb) which in the tiled board lands inside J_PVDF's pad
        # band. Walk each clipped dead end back to its junction, pad or via.
        changed = True
        while changed:
            changed = False
            deg = {}
            for _, _, ax, ay, bx, by, _ in kept:
                for p in ((round(ax, 3), round(ay, 3)), (round(bx, 3), round(by, 3))):
                    deg[p] = deg.get(p, 0) + 1
            for p in via_pts:
                deg[p] = deg.get(p, 0) + 2            # vias anchor (never dead)
            for i, w in enumerate(kept):
                a = (round(w[2], 3), round(w[3], 3))
                b = (round(w[4], 3), round(w[5], 3))
                dead = None
                for e, o in ((a, b), (b, a)):
                    if e in clipped_pts and deg.get(e, 0) == 1:
                        dead = o
                if dead is not None:
                    kept.pop(i)
                    clipped_pts.add(dead)              # propagate along the chain
                    changed = True
                    break
        wires += [(nm(n), l, x0 + ox, y0 + oy, x1 + ox, y1 + oy, tw)
                  for n, l, x0, y0, x1, y1, tw in kept]
        vias += [(nm(n), vx + ox, vy + oy, vd, vdr) for n, vx, vy, vd, vdr in cell_vias]

        # No repair needed: the margin-ringed template keeps all bus feeds inside the
        # cell, so every net is contiguous within the cell rect after replay.
    return wires, vias


def rx_slice_refs() -> frozenset:
    """All refs inside the 16 replayed cells: plane stub vias already exist in the template."""
    from fls_pcb.mimo_4x64 import _slice_ref_map
    return frozenset(r for pair in range(16) for r in _slice_ref_map(pair, *RX_CHMAP[pair]).values())


def main() -> None:
    only = set(sys.argv[1:])
    out = ROOT / "build" / "pcb" / "mimo-4x64"
    # Voltage-difference HV classes (see .kicad_dru emitted by kicad_board.write):
    #   HVP = HV_POS domain (rail + P-gates), HVN = HV_NEG domain, HVX = true cross-domain HV.
    # Netclass clearance 1.25 mm is only the no-rule fallback; hv_dom_* / hv_term relax
    # same-domain and component-termination pairs to 0.2 mm, hv_lv enforces 1.0 mm to LV nets.
    hv_cls = {"HVP": {"clearance": 1.25, "track_width": 0.20, "nets": list(MIMO_HVP_NETS)},
              "HVN": {"clearance": 1.25, "track_width": 0.20, "nets": list(MIMO_HVN_NETS)},
              "HVX": {"clearance": 1.25, "track_width": 0.20, "nets": list(MIMO_HVX_NETS)}}

    specs = [
        ("mimo-rx-32", place_mimo_rx_32, RX_W, RX_H, 0.10, 6, 0.10, RX_PLANES, RX_HOLES, None),
        # Template: cell + 1.0 mm margin on every side (slice origin at 1.0,1.0)
        ("mimo-rx-slice", place_mimo_rx_slice, SLICE_W + 2.0, SLICE_H + 2.0, 0.10, 6, 0.10,
         RX_PLANES, (), None),
        ("mimo-tx-4ch", place_mimo_tx_4ch, TX_W, TX_H, 0.10, 4, 0.20, (), TX_HOLES, hv_cls),
        ("mimo-carrier", place_mimo_carrier, CAR_W, CAR_H, 0.10, 4, 0.12, ("GND",), CAR_HOLES, None),
        # PVDF array: In1 = GND barrier plane between strips (F) and backside routing; EL strips
        # are thin-film electrodes -> 0.10 mm default clearance class, no HV class needed here.
        ("mimo-pvdf-array", place_mimo_pvdf_array, PVDF_W, PVDF_H, 0.10, 4, 0.15, ("GND",), PVDF_HOLES, None),
    ]
    for name, placer, w, h, clr, layers, trk, pls, holes, xcls in specs:
        if only and name not in only:
            continue
        c, placed, failed = placer()
        assert not failed, f"{name} unplaced: {failed}"
        prewires, previas = ((), ())
        if name == "mimo-rx-slice":
            # Two in-cell joins fastroute cannot close (congested F/B.Cu). Stitch them
            # deterministically: +5VA tap -> {U100.8, C100.1} island on free In2.Cu,
            # and the VCM divider F<->B junction on R101.2.
            previas = (("+5VA", 2.6, 15.0, 0.45, 0.2), ("+5VA", 11.0, 6.0, 0.45, 0.2),
                       ("VCM", 8.1, 5.75, 0.4, 0.2))
            prewires = (("+5VA", "In2.Cu", 2.6, 15.0, 2.6, 15.3, 0.15),
                        ("+5VA", "In2.Cu", 2.6, 15.3, 12.1, 15.3, 0.15),
                        ("+5VA", "In2.Cu", 12.1, 15.3, 12.1, 5.6, 0.15),
                        ("+5VA", "In2.Cu", 12.1, 5.6, 11.0, 6.0, 0.15))
        if name == "mimo-rx-32":
            stored = out / "rx32_stored_copper.json"
            if stored.exists():
                # Frozen routed copper (layer-enforced + crosstalk-clean board, see
                # RX_PLANES). Replay the full routed layout so a regeneration
                # reproduces the same board without re-running the router.
                # NOTE: an artifact frozen as source, deliberately — same exception
                # as rx_slice_template.json (ADR-0006 says sources only; record the
                # exception here and in docs/decisions/0040).
                sd = json.loads(stored.read_text())
                prewires = [tuple(t) for t in sd["tracks"]]
                previas = [tuple(v) for v in sd["vias"]]
            else:
                prewires, previas = rx_slice_prewires(out)
                bw, bv = rx_bus_prewires()
                prewires += bw + rx_sdo_drops()
                previas += bv
                jw, jv = rx_j1_fanout()
                prewires += jw
                previas += jv
                pw, pv = rx_jpvdf_fanout()
                prewires += pw
                previas += pv
        bdir = out / name
        bdir.mkdir(parents=True, exist_ok=True)
        pcb_path = bdir / f"{name}.kicad_pcb"
        keep = hole_keepouts(holes)
        if name == "mimo-rx-slice":
            # Fence the 1 mm margin ring: all slice copper must terminate at the
            # deterministic taps INSIDE the cell rect, so the 16x replay needs no
            # inter-cell margin copper (which collides when tiled).
            from fls_pcb.layout import Rect
            ring = [Rect(0, 0, 1.0, h, "cutout"), Rect(w - 1.0, 0, w, h, "cutout"),
                    Rect(1.0, 0, w - 1.0, 1.0, "cutout"), Rect(1.0, h - 1.0, w - 1.0, h, "cutout")]
            # Drop channel: in the tiled board every tap (rel y=14.5) drops straight to
            # the shared bus lanes (rel y 15.7-17.95) on F.Cu. Ban template F.Cu copper
            # below the tap pads (rel y > 14.9, abs y > 15.9) so replayed cells leave
            # the channel free (the template VCM run previously crossed all drops).
            keep["F"].append(Rect(1.0, 15.5, 13.4, 16.3, "cutout"))
            keep = {"F": keep["F"] + ring, "B": keep["B"] + ring}
        kicad_board.write(str(pcb_path), c, placed, keep, w, h, planes=pls, clearance=clr,
                          layers=layers, track_width=trk, holes=holes, extra_classes=xcls,
                          prewires=prewires, previas=previas,
                          plane_skip_refs=rx_slice_refs() if name == "mimo-rx-32" else frozenset())
        print(pcb_path.relative_to(ROOT), "layers", layers, "parts", len(c.parts), "placed", len(placed))


if __name__ == "__main__":
    main()
