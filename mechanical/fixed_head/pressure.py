#!/usr/bin/env python3
"""Water pressure on the case, by plate and beam formulas (Roark). Calculated only, nothing was tested.

python3 mechanical/fixed_head/pressure.py [metres of water]
Each panel is taken with held edges that may tilt (bends most) and with clamped edges (bends least); the truth lies between.
"""
import sys

G, PETG, ALU, EPOXY = 9810., 1.6e9, 69e9, 2.5e9                 # N/m3; stiffness in Pa, PETG lowered for layers and hours under load (est.)
# side ratio: bending of a tilting and a clamped edge (w = k p b^4 / E t^3), stress factors (s = k p b^2 / t^2)
ROARK = {1.0: (.0444, .0138, .287, .308), 1.4: (.0770, .0226, .453, .436), 1.8: (.1017, .0267, .569, .487), 2.0: (.1110, .0277, .610, .497), 3.0: (.1335, .0285, .713, .500), 9.: (.1421, .0284, .750, .500)}


def plate(name, a, b, t, E, p, limit):
    """Sides and thickness in mm."""
    k = ROARK[min(ROARK, key=lambda q: abs(q - a / b))]; w = [x * p * (b / 1e3) ** 4 / (E * (t / 1e3) ** 3) * 1e3 for x in k[:2]]; s = max(k[2:]) * p * (b / t) ** 2 / 1e6
    print(f"{name}: bends {w[1]:.2f} to {w[0]:.2f} mm, stress {s:.1f} MPa of {limit} allowed"); return w[0], s


if __name__ == "__main__":
    for depth in ([float(sys.argv[1])] if sys.argv[1:] else [1., 3.]):
        p = G * depth; print(f"--- {depth:g} m of water, {p / 1000:.0f} kPa")
        plate("lid, 4 mm aluminium", 257, 124, 4, ALU, p, 80); plate("floor, 5 mm PETG", 254, 121, 5, PETG, p, 15); plate("back wall, 3 mm PETG", 254, 66, 3, PETG, p, 15); plate("side walls, 5 mm PETG", 121, 66, 5, PETG, p, 15)
        # receiver front: 24 mm wide opening, the load lands on the long lips, 3 mm wide
        q = p * 24e-3 / 2; print(f"receiver front: {p * .245 * .024:.0f} N in all, lip bends with {6 * q * 2.5e-3 / 1.45e-3 ** 2 / 1e6:.1f} MPa of 30 allowed, soft bed squeezed by {q / 3e-3 / 1.5e6 * 100:.0f} %")
        print(f"lid: water presses with {p * .28 * .15:.0f} N, it helps the gasket")
    F = 1. * .2 * 6 * 2 * (262 + 130)      # MPa x squeeze x width x length
    print(f"gasket squeezed by 20 %: about {F:.0f} N, {F / 18:.0f} N per screw (est., soft silicone 1 MPa)")
    for hot, cold in ((25, 5), (5, 35)): dp = 101.3 * ((cold + 273) / (hot + 273) - 1); print(f"closed at {hot} C, then {cold} C: {dp:+.1f} kPa inside, {abs(dp) * 1000 * .257 * .124:.0f} N on the lid")
