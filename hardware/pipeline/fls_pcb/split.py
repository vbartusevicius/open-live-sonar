"""ADR-0032: the 32-ch module schematic cut after the band-pass into a front board and a per-module ADC board.

The cut is by signal stage (refs from circuit.module32); every net with pins on both boards goes through one 100-pin
B2B (J2) with interleaved grounds. Sides: front F = plate side, front B = faces the ADC board; ADC F = faces the
front board, ADC B = faces the bars / carrier (stacker J1).
"""

import re

from .circuit import Circuit, module32

FRONT = {"pins", "switch", "cal", "lna", "bandpass"}
SIDES = {"pins": "F", "switch": "F", "cal": "F", "lna": "F", "bandpass": "B",
         "tayloe": "F", "antialias": "B", "adc": "B", "support": "B"}
B2B_PINS = 100
PLANES = ("GND", "+5VA")


def stage(ref: str) -> str:
    n = int(re.sub(r"\D", "", ref) or 0)
    kind = ref[0]
    if ref.startswith("J"):
        return "support" if ref == "J1" else "pins"
    if kind in ("U", "D"):
        if kind == "D":
            return "lna"
        return "bandpass" if 250 <= n < 300 else {1: "switch", 2: "lna", 3: "tayloe", 4: "adc"}.get(n // 100, "support")
    ranges = (("C", 900, 950, "switch"), ("C", 950, 1000, "lna"), ("C", 1000, 1100, "cal"), ("R", 1000, 1500, "lna"),
              ("C", 1100, 1300, "lna"), ("C", 1300, 1600, "bandpass"), ("R", 1500, 1700, "bandpass"),
              ("C", 1700, 1800, "bandpass"), ("C", 1600, 1700, "tayloe"), ("C", 2000, 2300, "tayloe"),
              ("R", 2000, 2200, "antialias"), ("C", 3000, 3100, "antialias"), ("C", 4000, 4300, "adc"))
    return next((s for k, a, b, s in ranges if kind == k and a <= n < b), "support")


def _b2b_order(cross: list) -> list:
    """Place J2 signals monotonically left→right matching ch 0..31 & top/bottom ADC halves, with interleaved GND."""
    top_ch = [f"MX{4 * n + i}" for n in (0, 2, 4, 6) for i in range(4)]
    bot_ch = [f"MX{4 * n + i}" for n in (1, 3, 5, 7) for i in range(4)]
    ctrl = [n for n in sorted(cross) if not n.startswith("MX")]
    half = len(ctrl) // 2
    top_q = [n for n in top_ch if n in cross] + [x for n in ctrl[:half] for x in ([n, n] if n.startswith("+") or n == "VCM" else [n])]
    bot_q = [n for n in bot_ch if n in cross] + [x for n in ctrl[half:] for x in ([n, n] if n.startswith("+") or n == "VCM" else [n])]

    def pack_row(sigs):
        if len(sigs) > 25:
            raise ValueError(f"{len(sigs)} signals in J2 row > 25 (cannot interleave GND)")
        row = ["GND"] * 50
        for i, s in enumerate(sigs):
            row[int((i + 0.5) * 50 / len(sigs))] = s
        return row

    # Pins 1..50 run left→right on top row; pins 51..100 run right→left on bottom row (so reverse bot row).
    return pack_row(top_q) + list(reversed(pack_row(bot_q)))


def split(pin_xy: list, gnd_xy: list, b2b_xy: tuple) -> tuple:
    full = module32(pin_xy, gnd_xy)
    st = {r: stage(r) for r in full.parts}
    boards = {"front": Circuit("rx-front-32"), "adc": Circuit("rx-adc-32")}
    home = {r: "front" if s in FRONT else "adc" for r, s in st.items()}
    for r, part in full.parts.items():
        b = boards[home[r]]
        side = "F" if part.fixed else SIDES[st[r]]
        b.add(r, part.kind, side, part.group, part.fixed)
    cross = []
    for net, pins in full.nets.items():
        where = {home[ref] for ref, _ in pins}
        for ref, pin in pins:
            boards[home[ref]].connect(net, (ref, pin))
        if len(where) == 2 and net != "GND":
            cross.append(net)
    order = _b2b_order(cross)
    for name, side, fp_kind in (("front", "B", "b2b_100_mate"), ("adc", "F", "b2b_100")):
        boards[name].add("J2", fp_kind, side, "connector", b2b_xy)
        for i, net in enumerate(order):
            boards[name].connect(net, ("J2", str(i + 1)))
    return boards["front"], boards["adc"], cross
