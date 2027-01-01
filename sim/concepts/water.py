"""Moving river water: swirls that shift the sound's travel time, and drifting particles and bubbles that echo.

Swirls are frozen random fields on a horizontal slice, carried downstream by the current. Spectrum: von Karman
(Kolmogorov -5/3 at small scales) with an integral scale of 0.75 depths. A leg of length L takes longer or shorter by
-(temperature part) -/+ (flow part): the flow part changes sign on the way back, the temperature part does not.
"""
from dataclasses import dataclass
import numpy as np
from scipy.ndimage import map_coordinates

C, DC_DT = 1447.0, 3.6     # m/s, and m/s per deg C, fresh water at 10 C
G = .025


@dataclass
class Water:
    flow: float = .7        # mean current, m/s
    swirl: float = .10      # rms of each velocity component, m/s (about 15 % of the current)
    temp: float = .01       # rms temperature difference between swirls, deg C (assumed; a mixed river)
    sv: float = -60.        # echo of particles and bubbles, dB per m3. 20 mg/l silt of 40 um: about -62 at 800 kHz
    patchy: float = 1.0     # rms of ln(echo) between swirls
    dt: float = .5          # seconds between pictures
    points: int = 40000
    edge: float = 0.        # rms temperature difference in the sun-warmed water by the bank, deg C; 0 = same as temp
    edge_m: float = 6.      # how far that water reaches


def field(rng, ny, nx, scale):
    """Unit-variance random slice through 3-D turbulence; 2-D power density (k^2 + k0^2)^(-4/3)."""
    ky, kx = np.meshgrid(2 * np.pi * np.fft.fftfreq(ny, G), 2 * np.pi * np.fft.rfftfreq(nx, G), indexing="ij")
    a = (kx ** 2 + ky ** 2 + (.747 / scale) ** 2) ** (-2 / 3); a[0, 0] = 0
    f = np.fft.irfft2(np.fft.rfft2(rng.normal(size=(ny, nx))) * a, s=(ny, nx))
    return (f / f.std()).astype(np.float32)


class Moving:
    def __init__(s, rng, w, depth, x0=-1., x1=13.5, y0=-8., y1=10.5, box=(.7, 12.8, -7.2, 10.)):
        s.w, s.x0, s.y0, s.t = w, x0, y0, 0.
        ny, nx = int((y1 - y0) / G), int((x1 - x0) / G); L = .75 * depth
        s.T, s.ux, s.uy, s.p = (field(rng, ny, nx, L) for _ in range(4))
        n = w.points; s.pos = np.c_[rng.uniform(*box[:2], n), rng.uniform(*box[2:], n), rng.uniform(.02, depth - .02, n)]
        vol = (box[1] - box[0]) * (box[3] - box[2]) * (depth - .04)
        q = np.exp(w.patchy * s.at(s.p, s.pos[:, 0], s.pos[:, 1]) - w.patchy ** 2 / 2)
        s.amp = (rng.normal(size=n) + 1j * rng.normal(size=n)) / np.sqrt(2) * np.sqrt(10 ** (w.sv / 10) * vol / n * q)
        s.u0 = np.c_[s.at(s.ux, *s.pos[:, :2].T), s.at(s.uy, *s.pos[:, :2].T)] * w.swirl

    def at(s, F, x, y):
        return map_coordinates(F, [(np.asarray(y) + s.w.flow * s.t - s.y0) / G, (np.asarray(x) - s.x0) / G], order=1, mode="nearest")

    def particles(s, o, fwd, half=.62):
        """Points now inside the fan; each rides the current plus its own swirl."""
        p = s.pos.copy(); p[:, 1] -= s.w.flow * s.t; p[:, :2] += s.u0 * s.t
        v = p - o; m = np.abs(np.arctan2(v @ np.array([-fwd[1], fwd[0], 0]), v @ np.array([fwd[0], fwd[1], 0]))) < half
        return p[m], s.amp[m]

    def legs(s, P, o, axis, offs):
        """Extra path length (m) between P and points o + offs*axis, out and back: two arrays (len(offs), n)."""
        lo, hi = min(offs), max(offs); nodes = np.linspace(lo, hi, 5) if hi > lo else np.array([lo]); ds = .03
        out, back = [], []
        for a in nodes:
            q = o + a * axis; d = P[:, :2] - q[:2]; r, b = np.hypot(*d.T), np.arctan2(d[:, 1], d[:, 0])
            bb = np.arange(b.min() - .01, b.max() + .01, min(.006, .15 / r.max())); rr = np.arange(0, r.max() + 3 * ds, ds) + ds / 2
            x, y = q[0] + rr[:, None] * np.cos(bb), q[1] + rr[:, None] * np.sin(bb)
            warm = np.where(rr < s.w.edge_m, max(s.w.edge, s.w.temp), s.w.temp)[:, None]
            tem = np.cumsum(s.at(s.T, x, y) * warm, 0) * ds * DC_DT / C
            vel = np.cumsum(s.at(s.ux, x, y) * np.cos(bb) + s.at(s.uy, x, y) * np.sin(bb), 0) * ds * s.w.swirl / C
            ix = [r / ds - 1, (b - bb[0]) / (bb[1] - bb[0])]; st = np.linalg.norm(P - q, axis=1) / np.maximum(r, .05)   # slant / level length
            tem, vel = (map_coordinates(f, ix, order=1, mode="nearest") * st for f in (tem, vel))
            out.append(-tem - vel); back.append(-tem + vel)
        if len(nodes) == 1: pick = lambda A: np.repeat(A[0][None], len(offs), 0)
        else:
            f = (np.asarray(offs) - lo) / (nodes[1] - nodes[0]); i = np.clip(f.astype(int), 0, 3); g = (f - i)[:, None]
            pick = lambda A: (1 - g) * np.array(A)[i] + g * np.array(A)[i + 1]
        return pick(out), pick(back)
