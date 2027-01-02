#!/usr/bin/env python3
"""Leaks between the receivers of the rx8 board, calculated from its real copper. Calculated only, nothing was measured.

python3 hardware/pipeline/crosstalk.py build/rx8/copper.json   (copper.json comes from dump_copper.py)
A field solution gives the capacitance between two tracks over the ground layer; it is summed along every pair of tracks and pads on one layer.
Not included: capacitance between part bodies (est. 0.01 pF, far below the rest) and return currents in the ground layer.
"""
import collections
import json
import re
import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sla
from scipy.spatial import cKDTree

F, EPS, H, WT, ER = 408e3, 8.854e-12, .21, .2, 4.4        # band centre; ground 0.21 mm below the tracks
CEL, GAIN1, RT, CT, LT, QL, GAIN2 = 200e-12, 16., 2200., 1.5e-9, 100e-6, 28., 3.


def capacitance(d, poured, g=.03):
    """F/m between two 0.2 mm tracks whose centres are d mm apart."""
    X, Z = np.arange(-2.4, 2.4 + d, g), np.arange(0, 2.2, g); nx, nz = len(X), len(Z); eps = np.where(Z[:-1] + g / 2 < H, ER, 1.)
    k = lambda i, j: i * nz + j; row = int(round(H / g)); fixed = np.full((nx, nz), np.nan); fixed[:, 0] = 0; fixed[0] = fixed[-1] = 0; fixed[:, -1] = 0
    a, b = np.abs(X) < WT / 2 + g / 4, np.abs(X - d) < WT / 2 + g / 4
    if poured: fixed[(np.abs(X) > WT / 2 + .2) & (np.abs(X - d) > WT / 2 + .2), row] = 0
    fixed[a, row] = 1; fixed[b, row] = 0; I, J = np.meshgrid(np.arange(nx), np.arange(nz), indexing="ij"); R, C, V = [], [], []
    for di, dj in ((1, 0), (0, 1)):
        p, q = I[:nx - di, :nz - dj], J[:nx - di, :nz - dj]; w = (np.r_[eps[0], (eps[1:] + eps[:-1]) / 2, 1.][q] if di else eps[np.minimum(q, nz - 2)]).ravel(); m, n = k(p, q).ravel(), k(p + di, q + dj).ravel()
        R += [m, n, m, n]; C += [m, n, n, m]; V += [w, w, -w, -w]
    A = sp.csr_matrix((np.concatenate(V), (np.concatenate(R), np.concatenate(C)))); f = fixed.ravel(); known = ~np.isnan(f); v = np.where(known, f, 0.); v[~known] = sla.spsolve(A[~known][:, ~known].tocsc(), -(A[~known][:, known] @ f[known]))
    return -(A @ v)[[k(i, row) for i in np.flatnonzero(b)]].sum() * EPS


D = np.array([.35, .5, .75, 1., 1.5, 2., 3.])


def curves():
    near = np.array([capacitance(d, False) for d in D]); far = np.array([capacitance(d, True) for d in D]); return near, far


def roles(pads):
    """Net name -> (channel, place in the chain)."""
    at = {(r, n): net for net, r, n, *_ in pads}; out = {}
    for c in range(1, 9):
        for role, ref in (("ceramic", (f"R{c}01", "1")), ("input", (f"R{c}01", "2")), ("coil", (f"L{c}", "1")), ("amp 2 out", (f"U{10 + c}", "4"))): out[at[ref]] = (c, role)
        o = [n for n in (at[f"R{c}05", "1"], at[f"R{c}05", "2"]) if n not in out][0]; out[o] = (c, "amp 1 out")
        for r in range(1, 5):
            for o_, i_ in (("1", "2"), ("7", "6"), ("8", "9"), ("14", "13")):
                if out.get(at[f"U{r}", o_]) == (c, "amp 1 out"): out[at[f"U{r}", i_]] = (c, "amp 1 -")
                if out.get(at[f"U{r}", o_]) == (c, "amp 2 out"): out[at[f"U{r}", i_]] = (c, "amp 2 -")
        for side, p in (("1", "B2"), ("3", "B1")): out[at[f"U{10 + c}", side]] = (c, "switch out")
    for net in at.values():
        if re.fullmatch(r"[PM]\d", net): out[net] = (int(net[1]), "converter in")
        elif re.match(r"(D[AB]\d|Q[AB]|BCK|LRCK|SCKI|MOSI|MC|MS|LO)(_J)?$", net): out[net] = (0, net.replace("_J", ""))
    return out


def pieces(d):
    """Copper as short samples: net, layer, position, direction, length (mm)."""
    S = []
    for net, layer, x, y, a, b, w in d["tracks"]:
        L = np.hypot(a - x, b - y)
        if L < .01: continue
        n = max(1, round(L / .25)); t = (np.arange(n) + .5) / n; S += [(net, layer, x + (a - x) * q, y + (b - y) * q, (a - x) / L, (b - y) / L, L / n) for q in t]
    for net, ref, num, layer, x, y, w, h in d["pads"]:
        for l in ("F.Cu", "B.Cu") if layer == "both" else ("F.Cu",):
            for u, v, L in ((1, 0, w), (0, 1, h)): S += [(net, l, x + u * q + v * s * (w / 2 - .1), y + v * q + u * s * (h / 2 - .1), u, v, .25) for s in (-1, 1) for q in np.arange(-L / 2 + .1, L / 2, .25)]
    return S


def capacitances(d, role):
    """{(net, net): farad} over all pairs with a role."""
    near, far = curves(); S = [s for s in pieces(d) if s[0] in role]; C = collections.defaultdict(float)
    for layer in ("F.Cu", "B.Cu"):
        q = [s for s in S if s[1] == layer]; P = np.array([s[2:4] for s in q]); U = np.array([s[4:6] for s in q]); tree = cKDTree(P)
        for i, hits in enumerate(tree.query_ball_point(P, 3.)):
            best = {}
            for j in hits:
                if q[j][0] != q[i][0]:
                    e = max(np.hypot(*(P[i] - P[j])), .35); c = (np.exp(np.interp(e, D, np.log(near))) if e < .75 else np.exp(np.interp(e, D, np.log(far)))) * abs(U[i] @ U[j]); best[q[j][0]] = max(best.get(q[j][0], 0), c)
            for n, c in best.items(): C[q[i][0], n] += c * q[i][6] * 1e-3
    return {k: max(v, C.get(k[::-1], 0)) for k, v in C.items()}


W = 2 * np.pi * F
ZT = 1 / (1 / RT + 1j * W * CT + 1 / (1j * W * LT) + 1 / (W * LT * QL)); TG = GAIN1 * abs(ZT / RT)
LEVEL = {"ceramic": 1., "input": 1., "amp 1 out": GAIN1, "amp 1 -": 1., "coil": TG, "amp 2 -": TG, "amp 2 out": GAIN2 * TG, "switch out": GAIN2 * TG, "converter in": GAIN2 * TG}
# what 1 A into a place does, as volts at the ceramic
SENS = {"ceramic": 1 / (W * CEL), "input": 1 / (W * CEL), "amp 1 -": 3300 / GAIN1, "amp 1 out": 10 / GAIN1, "coil": abs(ZT) / TG, "amp 2 -": 2000 / GAIN2 / TG, "amp 2 out": 10 / GAIN2 / TG, "switch out": 20 / GAIN2 / TG, "converter in": 900 / GAIN2 / TG}


def between(C, role):
    """8 x 8 leak matrix relative to the echo itself, and the worst single paths."""
    M = np.zeros((8, 8)); paths = []
    for (v, a), c in C.items():
        if a not in role or v not in role: continue
        (i, rv), (j, ra) = role[v], role[a]
        if i and j and (i != j or LEVEL[ra] > 2 * LEVEL[rv]) and rv in SENS: x = W * c * LEVEL[ra] * SENS[rv]; M[i - 1, j - 1] += x; paths.append((x, f"{ra} {j} -> {rv} {i}", c))
    return M, sorted(paths, reverse=True)


def digital(C, role):
    """Noise that the data lines push into each receiver, nV per root hertz at the ceramic. Random data at 12.288 Mbit/s."""
    psd = 1.65 * np.sqrt(1 / 12.288e6); N = np.zeros(8); worst = [(0, "")] * 8
    for (v, a), c in C.items():
        if role[a][0] == 0 and role[v][0] and role[v][1] in SENS and re.match(r"D[AB]|Q|MOSI", role[a][1]):
            w = 2 * np.pi * 45e3 if role[v][1] in ("converter in",) else W; x = w * c * psd * SENS[role[v][1]] * 1e9; i = role[v][0] - 1; N[i] += x ** 2; worst[i] = max(worst[i], (x, role[a][1] + " -> " + role[v][1]))
    return np.sqrt(N), worst


def shared_bias(d):
    """All coils end on the 2.05 V line: voltage one coil's current leaves at the others. Track resistance and inductance, real positions."""
    T = [t for t in d["tracks"] if t[0] == "VB"]; pts, E = [], []

    def node(x, y):
        for i, p in enumerate(pts):
            if np.hypot(p[0] - x, p[1] - y) < .35: return i
        pts.append((x, y)); return len(pts) - 1
    for _, _, x, y, a, b, w in T:
        L = np.hypot(a - x, b - y) * 1e-3; i, j = node(x, y), node(a, b)
        if i != j: E.append((i, j, .5e-3 * L * 1e3 / w + 1j * W * 4e-7 * L))
    at = {(r, n): node(x, y) for net, r, n, _, x, y, *_ in d["pads"] if net == "VB"}; n = len(pts); Y = np.eye(n, dtype=complex) * 1e-9
    for i, j, z in E: z = z + 1e-5; Y[i, i] += 1 / z; Y[j, j] += 1 / z; Y[i, j] -= 1 / z; Y[j, i] -= 1 / z
    for (r, _), i in at.items():
        if r[0] == "C": val = 10e-6 if r == "C5" else 100e-9; Y[i, i] += 1 / (.02 + 1j * W * 1.2e-9 + 1 / (1j * W * val))
    Z = np.linalg.inv(Y); k = [at[f"L{c}", "2"] for c in range(1, 9)]; i = TG / abs(1j * W * LT)                  # coil current for 1 V at the ceramic
    M = np.abs(Z[np.ix_(k, k)]) * i * abs(ZT) / (W * LT) / TG; np.fill_diagonal(M, 0); return M


def coils(d, r=1.2e-3):
    """Open coils as small magnets (est. effective radius 1.2 mm), all standing side by side."""
    p = {q[1]: [] for q in d["pads"] if re.fullmatch(r"L\d", q[1])}; [p[q[1]].append(q[4:6]) for q in d["pads"] if q[1] in p]; P = np.array([np.mean(p[f"L{c}"], 0) for c in range(1, 9)]) * 1e-3
    M = np.zeros((8, 8)); q = 1 / (W * LT / RT + 1 / QL)
    for i in range(8):
        for j in range(8):
            if i != j: v = P[i] - P[j]; s = np.hypot(*v); c = v[1] / s; M[i, j] = r ** 3 / (2 * s ** 3) * abs(3 * c * c - 1) * q   # winding axis along y
    return M


dB = lambda x: 20 * np.log10(np.maximum(x, 1e-9))

if __name__ == "__main__":
    d = json.load(open(sys.argv[1])); role = roles(d["pads"]); n, f = curves(); print("track to track, pF per cm, at", D, "mm:", (n * 1e10).round(3), "| with ground copper between:", (f * 1e10).round(4))
    C = capacitances(d, role); M, paths = between(C, role); B, K = shared_bias(d), coils(d); off = ~np.eye(8, dtype=bool)
    for name, X in (("copper", M), ("coils", K), ("shared 2.05 V line", B)): w = np.where(off, X, 0); i = np.unravel_index(w.argmax(), w.shape); print(f"{name}: worst {dB(w.max()):.0f} dB (receiver {i[1] + 1} into {i[0] + 1}), typical {dB(np.median(w[off])):.0f} dB")
    print("worst copper paths:"); [print(f"  {dB(x):.0f} dB  {t}  {c * 1e12:.3f} pF") for x, t, c in [p for p in paths if p[1].split()[-1] != p[1].split(" ->")[0].split()[-1]][:8]]
    print("own output back to own input, loudest:"); [print(f"  {dB(x):.0f} dB  {t}  {c * 1e12:.3f} pF") for x, t, c in [p for p in paths if p[1].split()[-1] == p[1].split(" ->")[0].split()[-1]][:3]]
    N, w = digital(C, role); print("data line noise, nV/rtHz at the ceramic (own noise is about 6):", N.round(2)); print("  ", max(w))
