"""2-D finite-difference Laplace solver for trace-to-trace mutual capacitance
on the JLCPCB 6-layer stackup JLC06161H-3313 (mimo-rx-32, ADR-0039/0040).

Stackup (JLCPCB impedance page, JLC06161H-3313, 1.6 mm, outer 1 oz / inner 0.5 oz):
    mask ~15 um (er 3.8)
    L1 F.Cu   35 um
    prepreg 3313    0.0994 mm er 4.1
    L2 In1.Cu 15.2 um   (GND pour)
    core            0.55 mm  er 4.6
    L3 In2.Cu 15.2 um
    prepreg 2116    0.1088 mm er 4.16
    L4 In3.Cu 15.2 um   (GND pour)
    core            0.55 mm  er 4.6
    L5 In4.Cu 15.2 um
    prepreg 3313    0.0994 mm er 4.1
    L6 B.Cu   35 um
    mask ~15 um (er 3.8)

Red-black SOR on a uniform square grid (pitch H). Conductors are pinned
nodes; lateral/top/bottom edges use zero-normal-flux (Neumann). Mutual
capacitance per unit length is the Maxwell coefficient: A=1 V, everything
else 0 V; C_mut = -Q_B = EPS0 * sum(er_face * phi_free_cells_adjacent_to_B).

Weak-coupling current-injection model applies because C_mut << victim node
capacitance (PVDF element ~74 pF vs C_mut ~fF): V_vic = j*w*C_mut*L*V_agg*Z_vic.

Validation (run_validation): parallel plate exact, IPC-2141 microstrip,
Cohn symmetric stripline; all must agree < 10 %.
"""
from __future__ import annotations

import hashlib
import math
import os

import numpy as np

EPS0 = 8.854187e-12
C0 = 2.99792458e8
H = float(os.environ.get("RXF_H", "5e-6"))  # grid pitch, m
MASK_T = 0.015      # solder mask mm over outer copper
TRACK_W = 0.1e-3    # default track width, m

# z spans (mm, F.Cu top = 0, downward positive)
# Dielectric gaps are measured between copper faces (JLC table: copper
# thicknesses listed separately from core/prepreg thicknesses).
_T = 0.0152        # inner 0.5 oz copper
_O = 0.035         # outer 1 oz copper
_z0 = _O + 0.0994                      # In1 top
_z1 = _z0 + _T + 0.55                  # In2 top
_z2 = _z1 + _T + 0.1088                # In3 top
_z3 = _z2 + _T + 0.55                  # In4 top
_z4 = _z3 + _T + 0.0994                # B top
_Z = {
    "F.Cu":   (0.0, _O),
    "In1.Cu": (_z0, _z0 + _T),
    "In2.Cu": (_z1, _z1 + _T),
    "In3.Cu": (_z2, _z2 + _T),
    "In4.Cu": (_z3, _z3 + _T),
    "B.Cu":   (_z4, _z4 + _O),
}
BOARD_MM = _Z["B.Cu"][1]            # 1.5384 mm (~1.6 nominal)
TOTAL_MM = BOARD_MM + MASK_T        # incl. bottom solder mask

_BANDS = [   # (z_lo, z_hi, er) dielectric bands; copper handled separately
    (-0.3, -MASK_T, 1.0),
    (-MASK_T, 0.0, 3.8),
    (_O, _Z["In1.Cu"][0], 4.1),
    (_Z["In1.Cu"][1], _Z["In2.Cu"][0], 4.6),
    (_Z["In2.Cu"][1], _Z["In3.Cu"][0], 4.16),
    (_Z["In3.Cu"][1], _Z["In4.Cu"][0], 4.6),
    (_Z["In4.Cu"][1], _Z["B.Cu"][0], 4.1),
    (_Z["B.Cu"][1], _Z["B.Cu"][1] + MASK_T, 3.8),
    (_Z["B.Cu"][1] + MASK_T, TOTAL_MM + 0.3, 1.0),
]
CU_LAYERS = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"]


class Grid:
    def __init__(self, half_win_m: float, top_mm=-0.3, bot_mm=None, pitch=None):
        bot_mm = TOTAL_MM + 0.3 if bot_mm is None else bot_mm
        self.pitch = H if pitch is None else pitch      # grid pitch, m
        self.hmm = self.pitch * 1e3
        self.nx = int(2 * half_win_m / self.pitch) + 1
        self.nz = int((bot_mm - top_mm) / self.hmm) + 1
        self.x0 = -half_win_m
        self.top = top_mm
        self.e = np.ones((self.nz, self.nx))
        zs = top_mm + np.arange(self.nz) * self.hmm
        for zlo, zhi, er in _BANDS:
            m = (zs >= zlo - 1e-9) & (zs < zhi - 1e-9)
            self.e[m, :] = er
        self.cond = np.zeros((self.nz, self.nx), bool)
        self.pot = np.zeros((self.nz, self.nx))
        self.masks = {}

    def put_rect(self, name, xc_m, zlo_mm, zhi_mm, w_m, v):
        i0 = int(round((zlo_mm - self.top) / self.hmm))
        i1 = int(round((zhi_mm - self.top) / self.hmm))
        j0 = int(round((xc_m - w_m / 2 - self.x0) / self.pitch))
        j1 = int(round((xc_m + w_m / 2 - self.x0) / self.pitch))
        i0, i1 = max(0, i0), min(self.nz - 1, i1)
        j0, j1 = max(0, j0), min(self.nx - 1, j1)
        m = np.zeros((self.nz, self.nx), bool)
        m[i0:i1 + 1, j0:j1 + 1] = True
        self.cond |= m
        self.pot[m] = v
        self.masks[name] = m

    def put_plane(self, layer, v=0.0):
        z0, z1 = _Z[layer]
        i0 = int(round((z0 - self.top) / self.hmm))
        i1 = int(round((z1 - self.top) / self.hmm))
        self.cond[i0:i1 + 1, :] = True
        self.pot[i0:i1 + 1, :] = v

    def solve(self, tol=1e-9, watch=None, flux_rtol=3e-3, check_every=200,
              max_iter=12000):
        # Red-black Gauss-Seidel SOR on div(eps grad phi)=0, edge-replicated
        # neighbours (exact Neumann borders). Convergence is measured on the
        # watched conductor's flux (0.3 % stability window).
        e = self.e
        eu = 0.5 * (e + np.vstack([e[0:1], e[:-1]]))
        ed = 0.5 * (e + np.vstack([e[1:], e[-1:]]))
        el = 0.5 * (e + np.hstack([e[:, 0:1], e[:, :-1]]))
        er = 0.5 * (e + np.hstack([e[:, 1:], e[:, -1:]]))
        esum = eu + ed + el + er
        free = ~self.cond
        phi = self.pot.copy()
        ii, jj = np.indices(phi.shape)
        rb = ((ii + jj) % 2).astype(bool)
        om = 1.9
        last_q = None
        qs = []
        self.q_est = None
        it = 0
        for it in range(max_iter):
            md = 0.0
            for color in (0, 1):
                m = free & (rb == color)
                pu = np.vstack([phi[0:1], phi[:-1]])
                pd = np.vstack([phi[1:], phi[-1:]])
                pl = np.hstack([phi[:, 0:1], phi[:, :-1]])
                pr = np.hstack([phi[:, 1:], phi[:, -1:]])
                nv = (eu * pu + ed * pd + el * pl + er * pr) / esum
                u = phi[m] + om * (nv[m] - phi[m])
                if u.size:
                    md = float(np.max(np.abs(u - phi[m])))
                phi[m] = u
            if it % check_every == check_every - 1:
                self.phi = phi
                self.free = free
                if watch is not None:
                    q = self.flux(watch)
                    if os.environ.get("RXF_DEBUG"):
                        print("  it", it, "flux", q * 1e12)
                    if last_q is not None and abs(q - last_q) <= flux_rtol * max(
                            abs(q), 1e-18):
                        break
                    # geometric extrapolation: q_i ~ q_inf + a*r^i
                    qs.append(q)
                    if len(qs) >= 3:
                        q1, q2, q3 = qs[-3:]
                        d21, d32 = q2 - q1, q3 - q2
                        r = d32 / d21 if abs(d21) > 1e-30 else 1.0
                        if 0.0 < r < 0.995:
                            q_inf = q3 + d32 * r / (1 - r)
                            if abs(q_inf - q3) <= max(flux_rtol, 0.10) * max(
                                    abs(q_inf), 1e-18):
                                self.q_est = q_inf
                                break
                        if len(qs) > 6:
                            qs = qs[-3:]
                    last_q = q
                elif md < tol:
                    break
        self.iters = it
        self.phi = phi
        self.free = free
        return phi

    def flux(self, name):
        """Per-unit-length charge on conductor `name` (C/m)."""
        m = self.masks[name]
        q = 0.0
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb = np.roll(m, (di, dj), (0, 1)) & self.free
            nphi = np.roll(self.phi, (di, dj), (0, 1))
            ne = 0.5 * (self.e + np.roll(self.e, (di, dj), (0, 1)))
            q += float(np.sum(ne[nb] * (nphi[nb] - self.phi[nb])))
        return EPS0 * q


def solve_mutual(layer_a: str, layer_b: str, d_m: float,
                 w_a: float = TRACK_W, w_b: float = TRACK_W,
                 planes=("In1.Cu", "In3.Cu"), via_a: bool = False,
                 half_win: float | None = None) -> float:
    """Mutual C' (F/m): wire A (or via column) vs wire B, centre distance d_m."""
    if half_win is None:
        half_win = max(2.5e-3, 1.6 * d_m + 0.8e-3)
    g = Grid(half_win)
    if via_a:
        g.put_rect("A", -d_m / 2, _Z["F.Cu"][0], _Z["B.Cu"][1], 0.4e-3, 1.0)
    else:
        g.put_rect("A", -d_m / 2, _Z[layer_a][0], _Z[layer_a][1], w_a, 1.0)
    g.put_rect("B", d_m / 2, _Z[layer_b][0], _Z[layer_b][1], w_b, 0.0)
    for pl in planes:
        if pl not in (layer_a, layer_b):
            g.put_plane(pl)
    g.solve(watch="B")
    # flux("B") = Q_B (negative for B at 0 V); C_mut = -Q_B / 1 V
    return max(-g.flux("B"), 0.0)


def total_cap_to_ground(layer, w=TRACK_W, planes=("In1.Cu", "In3.Cu"), half_win=4e-3):
    """C' of wire to all grounded surroundings = -Q_other; equals Q self."""
    g = Grid(half_win)
    g.put_rect("A", 0.0, _Z[layer][0], _Z[layer][1], w, 1.0)
    for pl in planes:
        if pl != layer:
            g.put_plane(pl)
    g.solve(tol=3e-8, watch="A")
    # charge on A: flux out of A = sum eps*(phi_A - phi_free)
    m = g.masks["A"]
    q = 0.0
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nb = np.roll(m, (di, dj), (0, 1)) & g.free
        ne = np.roll(g.e, (di, dj), (0, 1))
        q += float(np.sum(ne[nb] * (1.0 - g.phi[nb])))
    return EPS0 * q


_DS = tuple(0.0 if i == 0 else d for i, d in enumerate(
    [0.0, 0.05e-3, 0.1e-3, 0.15e-3, 0.25e-3, 0.4e-3, 0.6e-3,
     0.9e-3, 1.4e-3, 2.2e-3]))

_CACHE = os.environ.get("RXF_CACHE") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "rx_coupling_cache.npz")


def table(layer_a: str, layer_b: str, **kw):
    """(d array m, C' F/m) for a layer pair; cached on disk."""
    key = hashlib.sha1(repr((layer_a, layer_b, sorted(kw.items()), H)).encode()
                       ).hexdigest()[:16]
    tag = f"{layer_a}|{layer_b}|{key}"
    if os.path.exists(_CACHE):
        z = np.load(_CACHE)
        if tag + "/d" in z:
            return z[tag + "/d"], z[tag + "/c"]
    ds = np.array(_DS)
    # One fixed window sized for the largest spacing; each successive d
    # warm-starts from the previous solution (B moves only locally).
    kw2 = dict(kw)
    via = kw2.pop("via_a", False)
    planes = kw2.pop("planes", ("In1.Cu", "In3.Cu"))
    half_win = kw2.pop("half_win", None)
    if half_win is None:
        half_win = min(4.5e-3, max(2.5e-3, 1.6 * max(ds[-1], 5e-6) + 0.8e-3))
    g = Grid(half_win)
    gc = Grid(half_win, pitch=2 * H)
    for pl in planes:
        if pl not in (layer_a, layer_b):
            g.put_plane(pl)
            gc.put_plane(pl)
    cs = np.zeros(len(ds))
    prev = None
    prevc = None
    for i, d in enumerate(ds):
        # d=0 means edges touching -> centre distance = (wa+wb)/2.
        w_a = 0.4e-3 if via else kw2.get("w_a", TRACK_W)
        w_b = kw2.get("w_b", TRACK_W)
        dm = max(d, (w_a + w_b) / 2)
        if prev is not None:
            g.cond &= ~prev                      # free old conductor cells
            gc.cond &= ~prevc
            g.pot = g.phi.copy()                 # warm start
            gc.pot = gc.phi.copy()
            for pl in planes:
                if pl not in (layer_a, layer_b):
                    g.put_plane(pl)              # restore plane BCs
                    gc.put_plane(pl)
        if via:
            g.put_rect("A", -dm / 2, _Z["F.Cu"][0], _Z["B.Cu"][1], w_a, 1.0)
            gc.put_rect("A", -dm / 2, _Z["F.Cu"][0], _Z["B.Cu"][1], w_a, 1.0)
        else:
            g.put_rect("A", -dm / 2, _Z[layer_a][0], _Z[layer_a][1], w_a, 1.0)
            gc.put_rect("A", -dm / 2, _Z[layer_a][0], _Z[layer_a][1], w_a, 1.0)
        g.put_rect("B", dm / 2, _Z[layer_b][0], _Z[layer_b][1], w_b, 0.0)
        gc.put_rect("B", dm / 2, _Z[layer_b][0], _Z[layer_b][1], w_b, 0.0)
        prev = g.masks["A"] | g.masks["B"]
        prevc = gc.masks["A"] | gc.masks["B"]
        # coarse-grid solve -> seed the fine grid free field, then re-impose
        # exact fine-grid conductors.
        gc.solve(watch="B", flux_rtol=0.03, check_every=100)
        seed = np.repeat(np.repeat(gc.phi, 2, axis=0), 2, axis=1)
        g.pot = seed[:g.pot.shape[0], :g.pot.shape[1]]
        g.pot[g.masks["A"]] = 1.0
        g.pot[g.masks["B"]] = 0.0
        g.solve(watch="B", flux_rtol=0.02, check_every=100)
        q = g.q_est if g.q_est is not None else g.flux("B")
        cs[i] = max(-q, 0.0)
    old = dict(np.load(_CACHE)) if os.path.exists(_CACHE) else {}
    old[tag + "/d"] = ds
    old[tag + "/c"] = cs
    np.savez(_CACHE, **old)
    return ds, cs


def c_interp(ds, cs, d_m: float) -> float:
    return float(np.interp(d_m, ds, cs, left=float(cs[0]), right=0.0))


def run_validation():
    """Solver vs independent references; {name: (solver, ref, err%)}.

    1. symmetric stripline: 0.1 mm wire midway in the 0.55 mm homogeneous
       er=4.6 cavity (In1..In2) vs Cohn zero-thickness formula.
    2. microstrip Z0: JLC states 50 ohm for w=0.138 mm on this stackup;
       Z0 = 1/(c0*sqrt(C_eps*C_air)).
    3. guarded parallel plate: wide A on In4, narrow centred B strip on
       B.Cu vs eps*w/d + standard fringe correction.
    """
    out = {}
    w = 0.1e-3
    # --- 1) symmetric stripline inside the In1..In2 cavity (er 4.6) ---
    zmid = (_Z["In1.Cu"][1] + _Z["In2.Cu"][0]) / 2
    g = Grid(3e-3)
    g.put_rect("A", 0.0, zmid - 0.0076, zmid + 0.0076, w, 1.0)
    g.put_plane("In1.Cu")
    g.put_plane("In2.Cu")
    g.solve(watch="A")
    b = (_Z["In2.Cu"][0] - _Z["In1.Cu"][1]) * 1e-3
    kp = 1.0 / math.cosh(math.pi * w / (2 * b))
    # Cohn zero-thickness: C' = 4*eps*K(k)/K'(k), k=tanh(pi w/2b).
    # For k'=sech>0.707: K/K' ~= pi/ln(2(1+sqrt(k'))/(1-sqrt(k')))
    c_cohn = 4 * EPS0 * 4.6 * math.pi / math.log(
        2 * (1 + math.sqrt(kp)) / (1 - math.sqrt(kp)))
    # finite-thickness correction (side faces, ~Cohn t/b term)
    c_cohn += 4 * EPS0 * 4.6 * _T * 1e-3 / b
    s_sl = g.flux("A")
    out["stripline_Cohn"] = (s_sl, c_cohn, abs(s_sl - c_cohn) / c_cohn * 100)
    # --- 2) microstrip Z0 vs JLC 50-ohm claim ---
    ce = total_cap_to_ground("F.Cu", w=0.138e-3, planes=("In1.Cu",))
    g = Grid(3e-3)
    g.e[:] = 1.0
    g.put_rect("A", 0.0, _Z["F.Cu"][0], _Z["F.Cu"][1], 0.138e-3, 1.0)
    g.put_plane("In1.Cu")
    g.solve(watch="A")
    m = g.masks["A"]; q = 0.0
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nb = np.roll(m, (di, dj), (0, 1)) & g.free
        ne = 0.5 * (g.e + np.roll(g.e, (di, dj), (0, 1)))
        q += float(np.sum(ne[nb] * (1.0 - g.phi[nb])))
    cair = EPS0 * q
    z0 = 1.0 / (C0 * math.sqrt(ce * cair))
    out["microstrip_Z0_ohm_JLC"] = (z0, 50.0, abs(z0 - 50.0) / 50.0 * 100)
    out["microstrip_Ceps_pFm"] = (ce * 1e12, 0.0, 0.0)
    out["microstrip_Cair_pFm"] = (cair * 1e12, 0.0, 0.0)
    # --- 3) guarded parallel plate: A 3 mm on In4, B 0.4 mm strip on B.Cu ---
    d = (_Z["B.Cu"][0] - _Z["In4.Cu"][1]) * 1e-3   # 0.0994 mm
    g = Grid(3e-3)
    g.put_rect("A", 0.0, _Z["In4.Cu"][0], _Z["In4.Cu"][1], 3e-3, 1.0)
    g.put_rect("B", 0.0, _Z["B.Cu"][0], _Z["B.Cu"][1], 0.4e-3, 0.0)
    g.solve(watch="B")
    # conformal strip-over-plane: C' = 2*eps*K(k)/K'(k), k=tanh(pi w/(4d)).
    k = math.tanh(math.pi * 0.4e-3 / (4 * d))   # k ~ 1 for wide strip
    c_ref = 2 * EPS0 * 4.1 * math.log(2 * (1 + math.sqrt(k)) /
                                      (1 - math.sqrt(k))) / math.pi
    s_pp = -g.flux("B")
    out["guarded_plate"] = (s_pp, c_ref, abs(s_pp - c_ref) / c_ref * 100)
    return out
