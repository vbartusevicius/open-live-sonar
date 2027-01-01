"""Random stony river scenes. World axes: x across the river, y upstream, z up; mean bed z=0, water surface z=depth."""
from dataclasses import dataclass
import numpy as np

G = 0.03  # height-map cell, m


@dataclass
class River:
    depth: float = 1.8
    stones: float = 3.75        # stones per m2 (radius 5-20 cm)
    boulders: float = 0.05      # boulders per m2 (radius 30-60 cm)
    mu_db: float = -14.0        # Lambert backscatter of stony bed (rough rock -13 to -18 dB at 100 kHz, arXiv 1601.06078)
    dune: float = 0.05
    surface: float = 0.35       # amplitude reflection of the rippled surface (random phase)


@dataclass
class Fish:
    pos: tuple                  # centre x, y, and z above the local bed
    length: float = 0.72
    yaw: float = 0.0            # radians off upstream
    kind: str = "salmon"


def heightmap(rng, rv, x0, x1, y0, y1):
    nx, ny = int((x1 - x0) / G), int((y1 - y0) / G)
    X, Y = np.meshgrid(x0 + (np.arange(nx) + .5) * G, y0 + (np.arange(ny) + .5) * G)
    Z = np.zeros_like(X)
    for lam, a in ((3.0, rv.dune), (1.2, rv.dune * .5), (.5, rv.dune * .25)):
        for _ in range(4):
            t, p = rng.uniform(0, 2 * np.pi, 2)
            Z += a / 2 * np.sin(2 * np.pi / lam * (X * np.cos(t) + Y * np.sin(t)) + p)
    area = (x1 - x0) * (y1 - y0)
    R = np.r_[rng.uniform(.05, .20, rng.poisson(rv.stones * area)), rng.uniform(.30, .60, rng.poisson(rv.boulders * area))]
    for r in R:
        cx, cy = rng.uniform(x0, x1), rng.uniform(y0, y1)
        h, e = r * rng.uniform(.5, .9), rng.uniform(.7, 1.3)
        i0, i1 = np.clip([int((cx - 1.4 * r - x0) / G), int((cx + 1.4 * r - x0) / G) + 1], 0, nx)
        j0, j1 = np.clip([int((cy - 1.4 * r - y0) / G), int((cy + 1.4 * r - y0) / G) + 1], 0, ny)
        q = 1 - ((X[j0:j1, i0:i1] - cx) * e / r) ** 2 - ((Y[j0:j1, i0:i1] - cy) / e / r) ** 2
        Z[j0:j1, i0:i1] = np.maximum(Z[j0:j1, i0:i1], np.where(q > 0, h * np.sqrt(np.maximum(q, 0)) - .02, -9))
    return Z + rng.normal(0, .004, Z.shape)


def z_at(Z, x0, y0, x, y):
    return Z[np.clip(((np.asarray(y) - y0) / G).astype(int), 0, Z.shape[0] - 1),
             np.clip(((np.asarray(x) - x0) / G).astype(int), 0, Z.shape[1] - 1)]


def bed_scatterers(rng, Z, x0, y0):
    """Positions, unit normals, and random complex unit-variance weights scaled by sqrt(facet area)."""
    ny, nx = Z.shape
    gy, gx = np.gradient(Z, G)
    X, Y = np.meshgrid(x0 + (np.arange(nx) + .5) * G, y0 + (np.arange(ny) + .5) * G)
    jx, jy = rng.uniform(-G / 2, G / 2, (2, ny, nx))
    P = np.stack([X + jx, Y + jy, Z + gx * jx + gy * jy], -1).reshape(-1, 3)
    N = np.stack([-gx, -gy, np.ones_like(Z)], -1).reshape(-1, 3)
    s = np.linalg.norm(N, axis=1)
    w = (rng.normal(size=len(P)) + 1j * rng.normal(size=len(P))) / np.sqrt(2) * np.sqrt(G * G * s)
    return P, N / s[:, None], w


def bed_amp(P, N, w, o, mu_db):
    d = np.asarray(o) - P
    c = np.einsum("ij,ij->i", d, N) / np.linalg.norm(d, axis=1)
    return w * 10 ** (mu_db / 20) * np.maximum(c, 0)        # Lambert: sigma = mu sin^2(grazing) dA


WEAK_DB = 0.0                       # stress test: fish weaker than published
BODY = np.array([.5, .11, .065])   # half axes / length: along, vertical, width  (0.72 m fish: 16 cm high, 9 cm wide)


def fish_ts(L, cos_long, vertical):
    """Target strength, dB. Side: Lilja 2000, 25.6 log L - 72.6, 17 dB lower head-on. Dorsal: Love 1977 near 500 kHz."""
    side = 25.6 * np.log10(L * 100) - 72.6
    dors = 19.1 * np.log10(L * 100) - 64.4
    full = (1 - vertical) * side + vertical * dors
    a = np.pi / 2 - np.arccos(np.clip(abs(cos_long), 0, 1))         # 0 = broadside
    return full - 8.7 * (1 - np.sign(np.cos(2 * a)) * abs(np.cos(2 * a)) ** 3)


def fish_scatterers(rng, f, centre, o, n=60, bend=0.0):
    h = np.array([np.sin(f.yaw), np.cos(f.yaw), 0.0])
    side = np.array([h[1], -h[0], 0.0])
    u = rng.uniform(-.85, .85, n)
    lat, ver = rng.normal(0, .3, (2, n)) * np.sqrt(1 - u ** 2)
    L = f.length
    P = (centre + np.outer(u * .5 * L, h) + np.outer(lat * BODY[2] * L + bend * np.maximum(-u, 0) ** 2, side)
         + np.outer(ver * BODY[1] * L, [0, 0, 1]))
    los = (centre - np.asarray(o)) / np.linalg.norm(centre - np.asarray(o))
    ts = fish_ts(L, los @ h, los[2] ** 2) - WEAK_DB
    w = (rng.normal(size=n) + 1j * rng.normal(size=n)) / np.sqrt(2 * n)
    return P, w * 10 ** (ts / 20), (centre, h[:2], BODY * 0 + [.5 * L, BODY[2] * L, BODY[1] * L])
