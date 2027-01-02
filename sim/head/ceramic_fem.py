"""Finite element model (2-D, frequency domain) of the row of cut ceramics: resonance, leak from element to element, view angle.

Piezo-electric ceramic, filler, epoxy front and water in one grid of 9-node cells; the long side of the strips (23 mm) is taken as endless.
Material data: PZT-4 textbook constants, the fillers are typical values (est.). Simulated only.
"""
from dataclasses import dataclass

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sla

E0 = 8.854e-12
# name: density, long. speed, shear speed, loss (fraction of the modulus: long., shear)
SOLID = {"epoxy": (1180, 2550, 1150, .03, .06), "silicone": (1100, 1020, 120, .05, .3), "cork": (250, 500, 250, .2, .2), "foam": (60, 700, 350, .1, .1), "alumina epoxy": (1900, 2750, 1400, .03, .06), "casting": (1180, 2550, 1150, .03, .06)}
PZT = dict(rho=7500., c11=139e9, c13=74.3e9, c33=115e9, c44=25.6e9, e31=-5.2, e33=15.1, e15=12.7, k11=730 * E0, k33=635 * E0, loss=1 / 300)
RHO, CW = 1000., 1447.          # water at 10 degrees


@dataclass
class Row:
    n: int = 9                  # elements
    pitch: float = 3.8e-3
    width: float = 3.3e-3       # ceramic; the rest is filler
    thick: float = 5e-3
    cut: float = 0.             # width of a second saw cut down the middle of each strip (0 = none)
    cutdepth: float = 1.
    filler: str = "epoxy"
    front: float = 1.45e-3      # epoxy front layer
    slotted: bool = False       # front layer cut between the elements too
    back: str = "foam"
    backthick: float = 3e-3
    behind: float = 0.          # casting between that and the electronics, free at its far side
    water: float = 7e-3
    sponge: float = 8e-3
    side: float = 6e-3          # casting beside the row
    mesh: float = .55e-3


def lines(*parts):
    """Grid lines through all the given break points, cells no larger than given: (end, size), ..."""
    x = [0.]
    for end, h in parts:
        k = max(1, int(np.ceil((end - x[-1]) / h - 1e-9))); x += list(np.linspace(x[-1], end, k + 1)[1:])
    return np.array(x)


def shape(g):
    """1-D quadratic shape functions and slopes at g."""
    return np.array([g * (g - 1) / 2, 1 - g * g, g * (g + 1) / 2]), np.array([g - .5, -2 * g, g + .5])


class Model:
    def __init__(s, r: Row):
        s.r = r; side = r.side; half = (r.width - r.cut) / 2; gap = r.pitch - r.width; parts, x0 = [(side, r.mesh)], side
        for i in range(r.n):
            parts += [(x0 + half, r.mesh), (x0 + half + r.cut, r.mesh / 2), (x0 + r.width, r.mesh)] if r.cut else [(x0 + r.width, r.mesh)]
            x0 += r.width
            if i < r.n - 1: parts.append((x0 + gap, r.mesh / 2)); x0 += gap
        s.x = lines(*parts, (x0 + side, r.mesh)); zb = r.behind + r.backthick; zc = zb + r.thick; s.zc = (zb, zc); zf = zc + r.front; s.zf = zf
        zs = ([(r.behind, r.mesh * 1.5)] if r.behind else []) + [(zb, r.mesh * 1.3)] + ([(zc - r.thick * r.cutdepth, r.mesh)] if r.cut and r.cutdepth < 1 and zc - r.thick * r.cutdepth > zb else []) + [(zc, r.mesh)] + ([(zf, r.mesh)] if r.front else []) + [(zf + r.water + r.sponge, .7e-3)]
        s.z = lines(*zs); s.side = side; s.build()

    def material(s, x, z):
        r = s.r; zb, zc = s.zc
        if z > s.zf: return "water"
        u = (x - s.side); i = int(np.floor(u / r.pitch)); inrow = 0 <= i < r.n and u - i * r.pitch < r.width; between = 0 <= u < r.n * r.pitch - (r.pitch - r.width) and not inrow
        if z > zc: return r.filler if between and r.slotted else "epoxy"
        if z < r.behind: return "casting"
        if z < zb: return r.back if -1e-9 < u < r.n * r.pitch - (r.pitch - r.width) else "casting"
        if inrow:
            v = u - i * r.pitch; h = (r.width - r.cut) / 2
            if r.cut and h < v < h + r.cut and z > zc - r.thick * r.cutdepth: return r.filler
            return "pzt"
        return r.filler if between else "casting"

    def build(s):
        x, z = s.x, s.z; nx, nz = len(x) - 1, len(z) - 1; X = np.sort(np.r_[x, (x[1:] + x[:-1]) / 2]); Z = np.sort(np.r_[z, (z[1:] + z[:-1]) / 2]); s.X, s.Z = X, Z; NX, NZ = len(X), len(Z); s.NX = NX
        node = lambda i, j: j * NX + i; mats = {}; con = {}
        for j in range(nz):
            for i in range(nx):
                m = s.material((x[i] + x[i + 1]) / 2, (z[j] + z[j + 1]) / 2); mats.setdefault(m, []).append((i, j)); con[i, j] = m
        g, w = np.polynomial.legendre.leggauss(3); s.K = {}; s.blocks = []; used = {"u": set(), "f": set(), "p": set()}
        for m, cells in mats.items():
            c = np.array(cells); hx = x[c[:, 0] + 1] - x[c[:, 0]]; hz = z[c[:, 1] + 1] - z[c[:, 1]]; idx = np.array([node(2 * c[:, 0] + a, 2 * c[:, 1] + b) for b in range(3) for a in range(3)]).T
            N = np.zeros((9, 9)); Dx = np.zeros((9, 9)); Dz = np.zeros((9, 9)); ww = np.zeros(9)
            for q in range(9):
                a, b = g[q % 3], g[q // 3]; na, da = shape(a); nb, db = shape(b); N[q] = np.outer(nb, na).ravel(); Dx[q] = np.outer(nb, da).ravel(); Dz[q] = np.outer(db, na).ravel(); ww[q] = w[q % 3] * w[q // 3]
            I = lambda A, B, f: np.einsum("q,qa,qb,e->eab", ww, A, B, f)
            s.blocks.append((m, idx, I(N, N, hx * hz / 4), I(Dx, Dx, hz / hx), I(Dz, Dz, hx / hz), I(Dx, Dz, np.ones(len(c))), (z[c[:, 1]] + z[c[:, 1] + 1]) / 2, (x[c[:, 0]] + x[c[:, 0] + 1]) / 2))
            for k in ("p",) if m == "water" else ("u", "f") if m == "pzt" else ("u",): used[k] |= set(idx.ravel())
        n = NX * NZ; s.ux = np.full(n, -1); u = np.array(sorted(used["u"])); s.ux[u] = np.arange(len(u)); s.uz = np.where(s.ux >= 0, s.ux + len(u), -1); tot = 2 * len(u)
        s.ph = np.full(n, -1); f = np.array(sorted(used["f"])); zz = Z[f // NX]; xx = X[f % NX]; zb, zc = s.zc; el = np.clip(np.floor((xx - s.side + 1e-9) / s.r.pitch).astype(int), 0, s.r.n - 1); back, front = np.abs(zz - zb) < 1e-9, np.abs(zz - zc) < 1e-9
        s.V = tot + np.arange(s.r.n); s.ph[f[back]] = s.V[el[back]]; s.ph[f[front]] = -2; free = ~back & ~front; s.ph[f[free]] = tot + s.r.n + np.arange(free.sum()); tot += s.r.n + free.sum()
        s.pr = np.full(n, -1); p = np.array(sorted(used["p"])); s.pr[p] = tot + np.arange(len(p)); s.tot = tot + len(p); s.face = None
        e = [(1 / 3, 2 / 15, 1 / 15, -1 / 30)]; M1 = np.array([[4, 2, -1], [2, 16, 2], [-1, 2, 4]]) / 30; j = 2 * int(np.argmin(np.abs(z - s.zf))); s.jf = j; a, b, v = [], [], []; ta, tb, tv = [], [], []
        for i in range(nx):
            h = x[i + 1] - x[i]; k = [node(2 * i + q, j) for q in range(3)]; t = [node(2 * i + q, NZ - 1) for q in range(3)]
            for A in range(3):
                for B in range(3): a.append(k[A]); b.append(k[B]); v.append(M1[A, B] * h); ta.append(t[A]); tb.append(t[B]); tv.append(M1[A, B] * h)
        s.surf = np.array(a), np.array(b), np.array(v); s.top = np.array(ta), np.array(tb), np.array(tv)
        s.fx = X; s.facenodes = np.arange(NX) + j * NX; W = np.zeros(NX)
        for i in range(nx): W[2 * i:2 * i + 3] += (x[i + 1] - x[i]) * np.array([1, 4, 1]) / 6
        s.fw = W

    def solve(s, f, drive, load=None):
        """Drive the elements with the given charge (current/jw); unlisted ones are open. load: admittance across each element. Returns voltages, face velocity."""
        w = 2 * np.pi * f; R, C, D = [], [], []

        def put(rd, cd, idx, K):
            r = np.repeat(rd[idx][:, :, None], 9, 2).ravel(); c = np.repeat(cd[idx][:, None, :], 9, 1).ravel(); ok = (r >= 0) & (c >= 0); R.append(r[ok]); C.append(c[ok]); D.append(K.ravel()[ok])
        for m, idx, NN, XX, ZZ, XZ, zc, xc in s.blocks:
            ZX = XZ.transpose(0, 2, 1)
            if m == "water":
                top = s.zf + s.r.water; d = np.clip((zc - top) / s.r.sponge, 0, 1); edge = np.clip((4e-3 - np.minimum(xc, s.X[-1] - xc)) / 4e-3, 0, 1); c2 = (CW * (1 + .35j * d ** 2 + .25j * edge ** 2)) ** 2
                put(s.pr, s.pr, idx, (XX + ZZ) / RHO - (w * w / (RHO * c2))[:, None, None] * NN); continue
            if m == "pzt": P = PZT; q = 1 + 1j * P["loss"]; c11, c13, c33, c44, rho = P["c11"] * q, P["c13"] * q, P["c33"] * q, P["c44"] * q, P["rho"]
            else: rho, cl, cs, ll, ls = SOLID[m]; c33 = c11 = rho * cl ** 2 * (1 + 1j * ll); c44 = rho * cs ** 2 * (1 + 1j * ls); c13 = c11 - 2 * c44
            put(s.ux, s.ux, idx, c11 * XX + c44 * ZZ - w * w * rho * NN); put(s.uz, s.uz, idx, c33 * ZZ + c44 * XX - w * w * rho * NN); put(s.ux, s.uz, idx, c13 * XZ + c44 * ZX); put(s.uz, s.ux, idx, c13 * ZX + c44 * XZ)
            if m == "pzt":
                a = P["e31"] * XZ + P["e15"] * ZX; b = P["e33"] * ZZ + P["e15"] * XX; put(s.ux, s.ph, idx, a); put(s.ph, s.ux, idx, a.transpose(0, 2, 1)); put(s.uz, s.ph, idx, b); put(s.ph, s.uz, idx, b.transpose(0, 2, 1)); put(s.ph, s.ph, idx, -(P["k11"] * XX + P["k33"] * ZZ) * (1 - .004j))
        a, b, v = s.surf; ok = (s.uz[a] >= 0) & (s.pr[b] >= 0); R.append(s.uz[a[ok]]); C.append(s.pr[b[ok]]); D.append(v[ok].astype(complex)); R.append(s.pr[b[ok]]); C.append(s.uz[a[ok]]); D.append(w * w * v[ok].astype(complex))
        a, b, v = s.top; R.append(s.pr[a]); C.append(s.pr[b]); D.append(1j * w / (RHO * CW) * v)
        if load is not None: R.append(s.V); C.append(s.V); D.append(-np.asarray(load) / (1j * w) * np.ones(s.r.n) + 0j)
        # scaling: phi in units of 1e9 V keeps the matrix balanced
        k = np.ones(s.tot); k[2 * (s.ux.max() + 1):s.pr[s.pr >= 0].min()] = 1e9; k[:2 * (s.ux.max() + 1)] = 1.; k[s.pr[s.pr >= 0]] = 1e9
        A = sp.csc_matrix((np.concatenate(D), (np.concatenate(R), np.concatenate(C))), shape=(s.tot, s.tot)); S = sp.diags(k); L = sp.diags(np.where(k > 1, 1e3, 1e-9)); lu = sla.splu((L @ A @ S).tocsc())
        drive = np.atleast_2d(drive); B = np.zeros((s.tot, len(drive)), complex); B[s.V] = drive.T; y = S @ lu.solve(L @ B); s.y = y
        return y[s.V], 1j * w * y[s.uz[s.facenodes]]

    def far(s, f, vel, angles):
        """Far-field pressure (relative) of a face velocity, rigid surround."""
        k = 2 * np.pi * f / CW; x = s.X - s.X.mean(); return np.exp(1j * k * np.outer(np.sin(np.radians(angles)), x)) @ (vel * s.fw[:, None])


def response(row, freqs, angles=(0,)):
    """One middle element used as sender, everything else open: by exchange of sender and receiver this is also how it hears. Per frequency:
    hearing (pressure per unit charge, any unit), impedance per metre, voltage on the others over its own."""
    m = Model(row); mid = row.n // 2; d = np.zeros(row.n); d[mid] = 1.; H, Z, X = [], [], []
    for f in freqs:
        V, u = m.solve(f, d); H.append(m.far(f, u, angles)[:, 0]); Z.append(V[mid, 0] / (2j * np.pi * f)); X.append(V[:, 0] / V[mid, 0])
    return np.array(H), np.array(Z), np.array(X), m
