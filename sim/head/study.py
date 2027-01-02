#!/usr/bin/env python3
"""Runs behind the ceramic choices of the fixed head, with ceramic_fem.py. Simulated only.

python3 sim/head/study.py row|fine|sender|leak|ghost   (each about half a minute on 4 cores)
row: gap filler, middle cut and thickness. fine: the chosen row and a finer grid. sender: impedance of eight strips. leak: sender into receivers
through the case. ghost: echoes inside the case after the first arrival.
"""
import os

os.environ.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
import sys  # noqa: E402
from multiprocessing import Pool  # noqa: E402

from ceramic_fem import Model, Row, np, response  # noqa: E402

ANGLES = np.array([0, 6, 12, 18, 24]); db = lambda x: 20 * np.log10(np.abs(x)); CHOSEN = dict(n=7, filler="cork", cut=.4e-3)
ROWS = {"row": {"gaps filled with epoxy": Row(n=7), "silicone": Row(n=7, filler="silicone", slotted=True), "cork": Row(n=7, filler="cork"), "epoxy, middle cut": Row(n=7, cut=.4e-3), "cork, middle cut": Row(**CHOSEN),
                "cork, 4 mm thick": Row(n=7, filler="cork", thick=4e-3), "cork, middle cut, 4 mm": Row(**CHOSEN, thick=4e-3)},
        "fine": {"chosen": Row(**CHOSEN), "finer grid": Row(**CHOSEN, mesh=.38e-3), "front 1.6 mm": Row(**CHOSEN, front=1.6e-3), "front 1.25 mm": Row(**CHOSEN, front=1.25e-3), "cut 80 % deep": Row(**CHOSEN, cutdepth=.8)}}


class Section(Model):
    """Upright cut through sender (left) and receivers (right), 10 mm apart: plastic wall with a 1 mm ring of soft filler round each."""
    filler, through = "cork", False

    def material(s, x, z):
        u = x - s.side; r = s.r; m = super().material(x, z)
        if z > s.zf or z < s.zc[0] or not r.width < u < r.pitch: return m
        ring = min(u - r.width, r.pitch - u) < 1e-3; return s.filler if ring and (z < s.zc[1] or s.through) else "epoxy" if z > s.zc[1] else "casting"


class Through(Section): through = True
class Silicone(Through): filler = "silicone"


SECTION = Row(n=2, width=23e-3, pitch=33e-3, side=5e-3, mesh=.9e-3, water=6e-3, sponge=7e-3)


def hear(a):
    H, Z, X, m = response(a[0], [a[1]], ANGLES); return 2 * H[0] / (2 * np.pi * a[1]), X[0]


def leak(a): V, _ = a[0](SECTION).solve(a[1], [1., 0]); return V[1, 0] / V[0, 0]


def strips(f):
    m = Model(Row(n=8, filler="cork", cut=.4e-3, mesh=.6e-3)); V, u = m.solve(f, np.eye(8)); q = np.linalg.solve(V, np.ones(8)); Z = 1 / (2j * np.pi * f * q.sum() * .023); Z = Z if Z.real > 0 else -Z
    y = m.y @ q; v = 2j * np.pi * f * y[m.uz[m.facenodes]]; return Z, .5 * (y[m.pr[m.facenodes]].conj() * v * m.fw).sum().real * .023 / abs(.5 * (1 / Z).real)


def back(a):
    m = Model(a[0]); d = np.zeros(3); d[1] = 1.; V, u = m.solve(a[1], d); return m.far(a[1], u, [0])[0, 0] / a[1]


if __name__ == "__main__":
    part = sys.argv[1]
    with Pool() as p:
        if part in ROWS:
            f = np.arange(320e3, 561e3, 15e3) if part == "row" else np.arange(350e3, 471e3, 12e3); C = ROWS[part]; o = p.map(hear, [(r, x) for r in C.values() for x in f], chunksize=1); print("kHz", (f / 1e3).astype(int))
            for k, n in enumerate(C):
                q = o[k * len(f):(k + 1) * len(f)]; M = np.array([a[0] for a in q]); X = np.array([a[1] for a in q]); print(f"{n}\n  hearing dB     {db(M[:, 0]).round().astype(int)}\n  next receiver  {db(X[:, 4]).round().astype(int)}\n  at 12 deg      {db(M[:, 2] / M[:, 0]).round(1)}\n  at 18 deg      {db(M[:, 3] / M[:, 0]).round(1)}")
        elif part == "sender":
            f = np.arange(320e3, 506e3, 12e3); [print(int(x / 1e3), "kHz", f"{z.real:.0f} {z.imag:+.0f}j ohm, {e:.2f} of the power reaches the water") for x, (z, e) in zip(f, p.map(strips, f))]
        elif part == "leak":
            f = np.arange(378e3, 434e3, 8e3); [print(n, db(np.array(p.map(leak, [(c, x) for x in f]))).round().astype(int)) for n, c in (("front glued to the wall", Section), ("cork ring through the front", Through), ("silicone ring through the front", Silicone))]
        elif part == "ghost":
            f = np.arange(330e3, 490e3, 4e3); R = dict(n=3, filler="cork", cut=.4e-3, mesh=.65e-3, behind=8e-3)
            for n, r in (("3 mm foam behind", Row(**R)), ("potted in epoxy", Row(**R, back="casting"))):
                w = np.zeros(4096, complex); w[:len(f)] = np.array(p.map(back, [(r, x) for x in f])) * np.hanning(len(f)); h = np.abs(np.fft.ifft(w)); t = np.arange(4096) / 4096 / 4e3; e = db(h / h.max())
                print(n, {f"after {u} us": round(float(e[(t > u * 1e-6) & (t < 2e-4)].max())) for u in (20, 40, 60, 80)})
