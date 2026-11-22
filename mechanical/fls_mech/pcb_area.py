"""32-ch module PCB area budget: free area after the mechanical keep-outs vs. the parts' courtyards (est.).

Parts follow docs/architecture.md and tools/drawings/stake_head.py view F (signal chain: row switch → LNA → band-pass →
Tayloe mixer → ADS131M08). Courtyards are package + 0.3 mm margin, from the smallest catalogue package (est.); the
routing factor covers vias and fan-out on a 4-layer board (est.). Replace with the real BOM when the schematic exists.
"""

import math

from .params import Params

ROUTING = 1.8
LIMIT = 0.70                                     # gate: above this the automated placement/routing is unlikely

FRONT = {                                        # name: (count, courtyard mm²)
    "OPA2836 LNA, WQFN-10 2 × 2": (16, 2.6 * 2.6),
    "SN74CBT3253 Tayloe mux, VQFN-16 3.5 × 4": (16, 4.1 * 4.6),
    "row switches, outer rows A/C, QFN 2 × 2": (16, 2.6 * 2.6),
    "C0G 0402: Tayloe 4 + band-pass 4 + CAL 1 per channel": (32 * 9, 1.5),
    "decoupling 0402": (48, 1.5),
}
BACK = {
    "ADS131M08, 32-pin WQFN 5 × 5 (est.)": (8, 5.6 * 5.6),
    "anti-alias R + C 0402, I/Q": (256, 1.5),
    "decoupling 0402": (48, 1.5),
    "LDO SOT-23-5 + 4 caps": (4, 12.0 + 4 * 1.5),
    "clock buffer + ID EEPROM": (2, 12.0),
}


def _disk(d: float) -> float:
    return math.pi * d * d / 4


def free_area(p: Params) -> dict:
    board = p.mod_w * p.mod_h
    posts = 4 * _disk(8.0)                       # screw + head/shim keep-out
    front = board - len(p.rib_lines()) * (p.rib_w + 1.0) * p.mod_w - p.rows * 2.0 * p.mod_w - posts \
        - len(p.tabs()) / p.n_modules * 4.0
    on_board = p.stiff_material == "asa"         # printed ladder sits on the board; metal bars stand on standoffs
    bars = 2 * (p.stiff_w + 1.0) * p.mod_h if on_board else 0.0
    pads = 0.0 if on_board else len(p.standoffs(0)) * _disk(p.standoff_d + 1.0)
    back = board - bars - pads - 24.0 * 6.0 - posts
    return {"front": front, "back": back}


def utilisation(p: Params) -> dict:
    free = free_area(p)
    front_parts = {k: v for k, v in FRONT.items() if p.rows > 1 or "row switches" not in k}
    need = {"front": sum(n * a for n, a in front_parts.values()), "back": sum(n * a for n, a in BACK.values())}
    return {side: {"free": free[side], "parts": need[side], "util": ROUTING * need[side] / free[side]}
            for side in ("front", "back")}
