"""Bend, twist and humming of a thin pole that lies down the bank: foot on the bed, top clamped to a stake on dry ground.

python3 pole.py. Beam elements; the head hangs 0.7 of the wet length up from the foot, which stands in 1 m of water.
Drag factor 1.2 on the tube, 1.0 on the head (13 x 8 cm, seen end-on by the current). Gusts are +/-30 % of the push. Play in clamps and soil is left out.
"""
import numpy as np

TUBES = {"steel 20x2 mm": (200e9, 79e9, 7850, .020, .002), "carbon 20x2 mm": (90e9, 8e9, 1600, .020, .002), "carbon 25x2 mm": (90e9, 8e9, 1600, .025, .002)}


def solve(L, EI, mu, wet, at, mass, force, q, n=60):
    """Sideways shift (m) and slope (rad) at the head, and the lowest natural frequency (Hz). Foot pinned, top clamped."""
    h = L / n; K = np.zeros((2 * n + 2,) * 2); M = K.copy(); F = np.zeros(2 * n + 2)
    k = EI / h ** 3 * np.array([[12, 6 * h, -12, 6 * h], [6 * h, 4 * h * h, -6 * h, 2 * h * h], [-12, -6 * h, 12, -6 * h], [6 * h, 2 * h * h, -6 * h, 4 * h * h]])
    for i in range(n):
        K[2 * i:2 * i + 4, 2 * i:2 * i + 4] += k; M[2 * i, 2 * i] += mu * h / 2; M[2 * i + 2, 2 * i + 2] += mu * h / 2
        if (i + .5) * h < wet: F[2 * i] += q * h / 2; F[2 * i + 2] += q * h / 2
    j = round(at / h); M[2 * j, 2 * j] += mass; F[2 * j] += force; M[range(1, 2 * n + 2, 2), range(1, 2 * n + 2, 2)] += 1e-5
    keep = [i for i in range(2 * n + 2) if i not in (0, 2 * n, 2 * n + 1)]; a = np.ix_(keep, keep); x = np.zeros(2 * n + 2); x[keep] = np.linalg.solve(K[a], F[keep])
    return x[2 * j], x[2 * j + 1], np.sqrt(np.linalg.eigvals(np.linalg.solve(M[a], K[a])).real.min()) / 2 / np.pi


def turn(tube, L, wet, v):
    """(sideways shift m, turn of the head in gusts deg, natural Hz, hum Hz, push N)"""
    E, G, rho, D, t = TUBES[tube]; d = D - 2 * t; I = np.pi * (D ** 4 - d ** 4) / 64; mu = rho * np.pi * (D * D - d * d) / 4 + 1000 * np.pi * D * D / 4
    q, F = 600 * D * v * v, 500 * .0104 * v * v; y, slope, f = solve(L, E * I, mu, wet, .7 * wet, 2., F, q)
    twist = 500 * v * v * .0208 * .4 * .065 * (L - .7 * wet) / (2 * G * I)               # current 10 deg off the head's axis, lift a quarter length from the clamp
    return y, .6 * np.degrees(abs(slope)) * np.sqrt(1 - 1 / wet ** 2) + np.degrees(twist), f, .2 * v / D, q * wet + F


if __name__ == "__main__":
    print("tube | pole m | wet m | turn deg at 0.3 / 0.6 / 1.0 / 1.5 m/s | fastest current for 0.15 and 0.45 deg | own Hz | hum Hz at 0.6 m/s | push N at 0.6, 1.0")
    for tube in TUBES:
        for L, wet in ((2.5, 1.5), (3., 2.), (4., 3.), (5., 4.), (6., 5.)):
            r = {v: turn(tube, L, wet, v) for v in (.3, .6, 1., 1.5)}; c = r[1.][1]
            print(tube, "|", L, "|", wet, "|", " / ".join(f"{r[v][1]:.2f}" for v in r), "|", f"{np.sqrt(.15 / c):.1f}, {np.sqrt(.45 / c):.1f} m/s | {r[.6][2]:.1f} | {r[.6][3]:.0f} | {r[.6][4]:.0f}, {r[1.][4]:.0f}")
