#!/usr/bin/env python3
"""Does the head still work when it is built the easy way? Uses ceramic_fem.py, simulated only.

python3 sim/head/build_study.py web    saw from behind and leave a thin web of ceramic at the front, so the front silver stays one common ground
python3 sim/head/build_study.py ledge  epoxy fronts resting on a ledge in the case on a soft silicone bed: sender into receivers
"""
import os

os.environ.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
import sys  # noqa: E402
from multiprocessing import Pool  # noqa: E402

from ceramic_fem import Model, Row, np  # noqa: E402
from study import ANGLES, CHOSEN, SECTION, db  # noqa: E402


class Web(Model):
    """Gaps and middle cuts stop `web` short of the front."""
    def __init__(s, r, web): s.web = web; super().__init__(r)

    def material(s, x, z):
        m = super().material(x, z); u = x - s.side; r = s.r
        return "pzt" if s.zc[1] - s.web < z < s.zc[1] and 0 < u < r.n * r.pitch - (r.pitch - r.width) else m

    def build(s):
        if s.web: s.z = np.unique(np.round(np.r_[s.z[np.abs(s.z - (s.zc[1] - s.web)) > 8e-5], s.zc[1] - s.web], 9)); s.z = np.unique(np.r_[s.z, s.zc[1]])
        super().build()


class Ledge(Model):
    """Upright cut, sender left, receivers right. The fronts reach 3 mm past the ceramic and lie on 1 mm of soft filler on the plastic wall; 1 mm of the same round the edge."""
    bed = "silicone"

    def build(s):
        b = s.zc[1] - 1e-3; s.z = np.unique(np.r_[s.z[np.abs(s.z - b) > 2e-4], b]); super().build()

    def material(s, x, z):
        u = x - s.side; r = s.r; m = super().material(x, z)
        if z > s.zf or z < s.zc[0] or not r.width < u < r.pitch: return m
        d = min(u - r.width, r.pitch - u)                      # distance from the nearer ceramic
        if z > s.zc[1]: return "epoxy" if d < 3e-3 else s.bed if d < 4e-3 else "casting"
        if z > s.zc[1] - 1e-3: return s.bed if d < 4e-3 else "casting"
        return "foam" if d < 1e-3 else "casting"


def hear(a):
    (web, f) = a; r = Row(**CHOSEN); m = Web(r, web); d = np.zeros(r.n); d[3] = 1.; V, u = m.solve(f, d)
    return 2 * m.far(f, u, ANGLES)[:, 0] / (2 * np.pi * f), V[:, 0] / V[3, 0]


def leak(f): V, _ = Ledge(SECTION).solve(f, [1., 0]); return V[1, 0] / V[0, 0]


if __name__ == "__main__":
    with Pool() as p:
        if sys.argv[1] == "web":
            f = np.arange(362e3, 447e3, 12e3); W = (0., .3e-3, .6e-3, 1e-3); o = p.map(hear, [(w, x) for w in W for x in f], chunksize=1); print("kHz", (f / 1e3).astype(int))
            for k, w in enumerate(W):
                q = o[k * len(f):(k + 1) * len(f)]; M = np.array([a[0] for a in q]); X = np.array([a[1] for a in q])
                print(f"web {w * 1e3:.1f} mm\n  hearing dB     {db(M[:, 0]).round(1)}\n  next receiver  {db(X[:, 4]).round().astype(int)}\n  at 12 deg      {db(M[:, 2] / M[:, 0]).round(1)}\n  at 18 deg      {db(M[:, 3] / M[:, 0]).round(1)}")
        else:
            f = np.arange(378e3, 434e3, 8e3); print("sender into receivers", db(np.array(p.map(leak, f))).round().astype(int))
