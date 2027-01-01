"""Fish at 5 to 50 m from a pole. Only a patch of river around the fish echoes; the whole bed in between casts shadows."""
import copy
import numpy as np
from scipy.ndimage import map_coordinates, uniform_filter
import designs as D, engine as E, scene as S, trial as T, water as W


def custom(name):
    """'length m / slice deg / kHz / pitch in wavelengths / gain dB': a line of receivers with one transmitter."""
    L, sl, f, p, g = (float(q) for q in name.split("/")); f *= 1e3; lam = S_C / f; n = round(L / (p * lam)); h = lam * .886 / np.radians(sl); m = 1          # far field of the element height
    s = D.Design(name, f, .008, [D.ap([0, 0, 0], D.X, D.Y, p * lam, h, mv=m)], [D.ap([0, (i - (n - 1) / 2) * p * lam, 0], D.X, D.Y, .9 * p * lam, h, mv=m) for i in range(n)],
                 .7, 12.5, 3.13e-13 * f ** 2, wr=D.H(n), noise_db=-95 - g)
    s.size = n * p * lam; return s


def spot(d, R): return max(1.30 * S_C / d.f0 / d.size, .002) * R           # sideways size of one picture spot, m
S_C = 1447.0


def track(s, r, a, R, b, dt, still, g=.12, vmax=1.2):
    """Each picture minus the still part, against its surroundings, summed along every straight swim path."""
    amp = np.sqrt(s); D = uniform_filter((amp - np.median(amp, 0)) ** 2, (0, 5, max(1, round(.3 / (R * (a[1] - a[0])))))) / still
    half = R * a[-1]; x, y = np.arange(r[0], r[-1], g), np.arange(-half, half, g); X, Y = np.meshgrid(x, y, indexing="ij")
    ix = [(np.hypot(X, Y) - r[0]) / (r[1] - r[0]), (np.arctan2(Y, X) - a[0]) / (a[1] - a[0])]; K = len(s); pad = int(vmax * dt * K / 2 / g) + 1
    L = np.array([10 * np.log10(map_coordinates(d, ix, order=1, mode="nearest") + 1e-12) for d in D])
    L = np.clip(L - np.median(L, (1, 2), keepdims=True), -5, 20); L = np.pad(L, ((0, 0), (pad, pad), (pad, pad))); best = np.full(X.shape, -99.); v = np.arange(-vmax, vmax + .01, .2)
    for vx in v:
        for vy in v[np.hypot(v, vx) <= vmax + .01]:
            t = 0
            for k in range(K):
                i, j = (round(u * dt * (k - (K - 1) / 2) / g) for u in (vx, vy)); t = t + L[k, pad + i:pad + i + len(x), pad + j:pad + j + len(y)]
            best = np.maximum(best, t / K)
    return T.peaks(best, X, Y, max(.5, b))


def far(seed, rv, dname, fish, R, K=4, swim=0., live=1., shake=1., tilt=-1.5, chirp=18., water=None, head=.55, pulse=None, raw=False, known=True, bank=None):
    """Fish near range R. swim: m/s along its heading. chirp: extra dB over noise from a long coded pulse (generous).
    known: the picture software knows the shaken angle exactly. bank: (depth at the sonar, metres until full depth)."""
    d = custom(dname) if "/" in dname else copy.copy(T.CAT[dname]); d.noise_db -= chirp
    if pulse: d.sigma, d.dr = pulse, .6 * pulse                                    # a plain tone burst instead of a coded pulse
    if tilt is None: tilt = np.degrees(np.arctan2(min(.35, fish.pos[2] + .15) - max(rv.depth * head, .35), R))      # aimed at the bed zone
    b = spot(d, R); half = max(3., 3.2 * b); rng = np.random.default_rng(seed + 9)
    r0, r1 = R - 2.2, R + 2.2; d.rmin, d.rmax = max(r0 - .3, .7), r1 + .3; d.blank = 0.
    w = T.World.__new__(T.World); w.rng = np.random.default_rng(seed); w.rv, w.box, w.drift = rv, (-.5, r1 + .6, -half - 1.5, half + 1.5), None
    w.Z = S.heightmap(w.rng, rv, *w.box); w.Z -= np.median(w.Z)
    if bank: w.Z += (rv.depth - bank[0]) * np.clip(1 - (w.box[0] + (np.arange(w.Z.shape[1]) + .5) * S.G) / bank[1], 0, 1)        # shelving bank
    P, N, ww = S.bed_scatterers(w.rng, w.Z, w.box[0], w.box[2])
    q = np.hypot(P[:, 0], P[:, 1]); m = (q > r0 - .5) & (q < r1 + .4); w.P, w.N, w.w = P[m], N[m], ww[m]; w.sub = int(w.rng.integers(1 << 30))
    wat = water or W.Water(); n = int(200 * 5.2 * 2 * (half + 3) * rv.depth); wat = W.Water(**{**wat.__dict__, "points": n})
    w.water = W.Moving(np.random.default_rng(seed + 77), wat, rv.depth, -1., r1 + 1, -half - 2, half + 4, (max(r0 - .4, .7), r1 + .4, -half - 1.5, half + 3.5))
    o0 = np.array([0, 0, max(rv.depth * head, .35)]); r = np.arange(max(r0, 1.), r1, .02); a = np.arange(-half / R, half / R, min(b / R / 4, .01))
    gx, gy = r[:, None] * np.cos(a), r[:, None] * np.sin(a); Rn = T.rot(0., np.radians(tilt)); z = np.broadcast_to(o0[2] + r[:, None] * np.sin(np.radians(tilt)), gx.shape)
    pix = np.stack([gx * np.cos(np.radians(tilt)), gy, z], -1); g = fish.length / .72; h = np.array([np.sin(fish.yaw), np.cos(fish.yaw)]); st = [[], []]
    for k in range(K):
        j = rng.normal(size=3) * shake; ph = 2 * np.pi * .3 * k; w.water.t = k * wat.dt; o = o0 + [0, .003 * j[2], 0]
        sw = np.r_[h * swim * wat.dt * (k - (K - 1) / 2), 0.] + [.02 * g * live * np.sin(ph * .31), 0, 0]
        still = d.place(d.tx, o0, T.rot(0., np.radians(tilt))), d.place(d.rx, o0, T.rot(0., np.radians(tilt)))
        for s, c in zip(st, w.frame(d, o, T.rot(np.radians(.15) * j[0], np.radians(tilt) + np.radians(.1) * j[1]), fish, sw, live * .06 * g * np.sin(ph), tick=k)):
            if not known: c = (c[0], *(np.array([a[:, :3].mean(0) for a in q]) for q in still))
            s.append(d.image(c, pix))
    if raw: return st, r, a, b
    res = {}; dl = R * (a[1] - a[0]); size = (.12, max(.4, b)); ring = (1.4, max(2.6, 4 * b))
    for tag, s in zip(("empty", "fish"), st):
        s = np.array(s); res[tag] = {"bright": T.peaks(T.cfar(s.mean(0), .02, dl, size, ring)[0], gx, gy, max(.5, b)), "motion": T.peaks(T.cfar(np.sqrt(s).var(0), .02, dl, size, ring)[0], gx, gy, max(.5, b))}
        amp = np.sqrt(s); mu, sd = uniform_filter(amp.mean(0), (5, 1)), np.sqrt(uniform_filter(amp.var(0), (5, 1)))
        beta = np.median((sd / mu)[mu > np.quantile(mu, .9)])                    # how much still, bright stones flicker in swirling water
        V = sd ** 2 / (np.median(sd) ** 2 + (beta * mu) ** 2); res[tag]["flicker"] = T.peaks(T.cfar(V, .02, dl, size, ring)[0], gx, gy, max(.5, b))
        res[tag]["track"] = track(s, r, a, R, b, wat.dt, np.median(sd) ** 2 + (beta * mu) ** 2)
    return res, 4.4 * 2 * half, b
