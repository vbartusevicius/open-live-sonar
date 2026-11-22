#!/usr/bin/env python3
"""128-ch acoustic front seen from the water: RX array + TX strip positions (concept).

    python3 tools/drawings/front_128.py          # -> build/drawings/front-128-layout.svg
"""

from pathlib import Path

import stake_head as d

OUT = Path(__file__).resolve().parents[2] / "build" / "drawings" / "v2-1row-120deg" / "front-128-layout.svg"
C = d.C
Q = d.for_channels(128)                    # one source of truth: mechanical/fls_mech/params.py
S, P, B = 5.0, Q.pitch, Q.border
RXW, RXH = Q.plate_w, Q.plate_h            # RX part 200.72 × 60
TXW, TXH = Q.tx_w, Q.tx_h                  # TX part (1.5 × 50 active in 1 section)
GAP = Q.tx_web                             # shell web between the TX and RX pockets
R = Q.plate_corner_r


def main() -> None:
    W, H = 1700, 760
    d.parts.clear()
    d.parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
                   f'font-family="Helvetica, Arial, sans-serif">')
    d.rect(0, 0, W, H, fill="#ffffff", stroke="none")
    d.text(40, 44, "128-ch acoustic front seen from the WATER: one RX part + one TX part in the 3D-printed FDM ASA shell", 24, weight="bold")
    d.text(40, 68, f"scale {S:g} px/mm · wader river-pole horizontal mode (1 row, 120° fan) · ADR-0033", 13, fill=C["muted"])
    ox, oy = 80, 140
    fw = TXW + GAP + RXW + 2 * 6
    d.rect(ox, oy, fw * S, (RXH + 12) * S, fill="#e7e2f5", stroke="#6a5acd", sw=1.5, rx=8)
    tx0, rx0, y0 = ox + 6 * S, ox + (6 + TXW + GAP) * S, oy + 6 * S
    # TX part
    d.rect(tx0, y0, TXW * S, TXH * S, fill="#d9cba3", stroke="#000", sw=1, rx=R * S)
    for k in range(Q.rows):
        d.rect(tx0 + B * S, y0 + (B + k * Q.row_pitch + 0.12) * S, 1.5 * S, (Q.row_pitch - 0.25) * S, fill=C["hv"], stroke="none")
    # RX part
    d.rect(rx0, y0, RXW * S, RXH * S, fill="#d9cba3", stroke="#000", sw=1, rx=R * S)
    for c in range(128):
        for r in range(Q.rows):
            d.rect(rx0 + (B + c * P + (P - Q.element_w) / 2) * S, y0 + (B + r * Q.row_pitch + 0.12) * S,
                   Q.element_w * S, (Q.row_pitch - 0.25) * S, fill=C["pzt"], stroke="none")
    for k in range(1, 4):
        x = rx0 + (B + k * 32 * P) * S
        d.line(x, y0 - 6, x, y0 + RXH * S + 6, stroke=C["sig"], sw=1, dash="4 3")
    for k in range(4):
        d.text(rx0 + (B + (k + 0.5) * 32 * P) * S, y0 - 10, f"RX module {k + 1} · columns {32 * k + 1}–{32 * k + 32}",
               12, "middle", weight="bold", fill=C["sig"])
    for r, lab in enumerate("ABC"[:Q.rows]):
        d.text(rx0 - 4, y0 + (B + r * Q.row_pitch + Q.row_pitch / 2) * S, lab, 12, "end", weight="bold")
    d.text(tx0 + TXW * S / 2, y0 - 10, "TX", 13, "middle", weight="bold", fill=C["hv"])
    yb = y0 + RXH * S
    d.dim_h(tx0, tx0 + TXW * S, yb + 24, f"{TXW:g}")
    d.dim_h(rx0, rx0 + RXW * S, yb + 24, f"RX part {RXW:.2f} mm (128 × {P:.2f} + 2 × {B:g} border)")
    d.dim_h(ox, ox + fw * S, yb + 60, f"frame face ≈ {fw:.0f} mm")
    d.dim_v(ox - 16, y0, yb, f"{RXH:g}")
    notes = [
        f"RX: 128 columns × {Q.rows} fixed row ({Q.row_pitch:g} mm tall) of PZT elements (dark), all receive only → ~2.8° thin horizontal slab.",
        f"TX: separate 1.5 × {Q.row_pitch - 0.25:.2f} mm strip (red), 1 fixed section matching RX height; sends one wide ±60° ping per frame.",
        "Both sit behind the same soft PU face level; the shell web between them (4 mm) keeps TX vibration out of the RX part.",
        "The 120° image is formed on receive only (beamforming), so the TX needs no steering and only one driver.",
        "No elevation row switching: eliminates 256 spring pins, 64 switches, and 2 TX channels at 128 ch.",
    ]
    for i, t in enumerate(notes):
        d.text(80, yb + 110 + i * 22, t, 13)
    d.parts.append("</svg>")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(d.parts), encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
