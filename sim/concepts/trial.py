"""One random river + one fish -> score lists with and without the fish, for one way of using one design."""
import numpy as np
from scipy.ndimage import uniform_filter, median_filter
import designs as D, engine as E, scene as S, water as W

CAT = D.catalogue()
R_DOWN = np.array([[0, 0, -1.], [1, 0, 0], [0, -1, 0]])          # looks down, array across the boat
SV = -55.0                 # dB per m3, echo of drifting particles and small bubbles (pessimistic)


def rot(az, el, flip=False):
    """Look direction az (0 = across the river), el (positive up). flip: array vertical (forward mode)."""
    f = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
    a = np.array([-np.sin(az), np.cos(az), 0]); e = np.cross(f, a)
    return np.stack([f, e, -a]) if flip else np.stack([f, a, e])


def peaks(score, x, y, rad=.5, top=12):
    """Greedy maxima with a suppression radius: list of (score, x, y)."""
    s = np.where(np.isfinite(score), score, -99).ravel().copy(); x, y = np.broadcast_to(x, score.shape).ravel(), np.broadcast_to(y, score.shape).ravel()
    out = []
    for _ in range(top):
        i = int(np.argmax(s)); 
        if s[i] <= -90: break
        out.append((float(s[i]), float(x[i]), float(y[i]))); s[(x - x[i]) ** 2 + (y - y[i]) ** 2 < rad ** 2] = -99
    return out


def gap(I, r, omega, rng_cell, hmin=.10):
    """Echo hanging above the bed, along the last axis (range r): dB by which it and the bed behind exceed the dip between.
    The dip is filled by particles and bubbles in the sounded volume (omega sr x rng_cell m x r^2)."""
    fill = 10 ** (SV / 10) * omega * rng_cell * r ** 2
    return np.minimum(E.gap(10 * np.log10(I + fill + 1e-14), int(hmin / (r[1] - r[0]))), 25)


def cfar(I, dr, dl, size=(.12, .6), ring=(1.4, 2.6)):
    """Box mean against the median of its surroundings, dB. Axis 0 range (dr), axis 1 sideways (dl metres, per row)."""
    L = 10 * np.log10(uniform_filter(I, (max(1, round(size[0] / dr)), max(1, round(size[1] / dl)))) + 1e-9)
    a, b = max(3, round(ring[0] / dr)), max(3, round(ring[1] / dl)); sa, sb = max(1, a // 9), max(1, b // 9)
    sub = median_filter(L[::sa, ::sb], (min(9, a), min(9, b)), mode="nearest")
    bg = np.repeat(np.repeat(sub, sa, 0), sb, 1)[:L.shape[0], :L.shape[1]]
    return L - bg, L


class World:
    def __init__(s, seed, rv, box):
        s.rng = np.random.default_rng(seed); s.rv, s.box = rv, box
        s.Z = S.heightmap(s.rng, rv, *box); s.Z -= np.median(s.Z)
        s.P, s.N, s.w = S.bed_scatterers(s.rng, s.Z, box[0], box[2]); s.sub = int(s.rng.integers(1 << 30)); s.drift = s.water = None

    def frame(s, d, o, R, fish, sway=(0, 0, 0), bend=0., near=None, surf=True, cull=None, tick=0):
        """(empty, with fish) captures at one pose; tick changes noise and surface ripples between pictures."""
        rng = np.random.default_rng(s.sub + 7919 * tick); o = np.asarray(o, float)
        v = s.P - o; L = np.linalg.norm(v, axis=1); m = v @ R[0] > .5 * L
        if near is not None: m &= np.hypot(v[:, 0], v[:, 1]) < near
        if cull is not None: m &= np.abs(v @ R[cull[0]]) < cull[1] * L
        m &= L < d.rmax + .5; P = s.P[m]; A = S.bed_amp(P, s.N[m], s.w[m], o, s.rv.mu_db); ok = A != 0; P, A = P[ok], A[ok]
        bedz = S.z_at(s.Z, s.box[0], s.box[2], fish.pos[0], fish.pos[1]); arg = (o, s.Z, S.G, s.box[0], s.box[2])
        cen = np.array([fish.pos[0], fish.pos[1], bedz + fish.pos[2]]) + np.asarray(sway)
        fp, fw, ell = S.fish_scatterers(np.random.default_rng(s.sub + 1), fish, cen, o, bend=bend)
        see = E.visible(P, *arg); P, A = P[see], A[see]
        if s.drift is not None: P, A = np.vstack([P, s.drift[0]]), np.r_[A, s.drift[1]]
        if s.water is not None:
            V, B = s.water.particles(o, R[0]); see = E.visible(V, *arg); P, A = np.vstack([P, V[see]]), np.r_[A, B[see]]
        hid = ~E.visible(P, *arg, ell); fw = fw * E.visible(fp, *arg)
        return d.capture(P, A, o, R, rng, s.rv.depth, s.rv.surface if surf else 0., (hid, fp, fw), s.water)


def smooth_range(I, dr, m=.04):
    return uniform_filter(I, [1] * (I.ndim - 1) + [max(1, round(m / dr))])


def pole(seed, rv, dname, mode, fish, tilt=-4., K=1, head=.55, half=28., swim=0.0, shake=1.0, live=1.0, leaves=0.0, water=None):
    """Head on a pole at x=0. mode: 'plan' (fan flat) or 'forward' (fan upright, aimed at the fish +/- 5 deg)."""
    d = CAT[dname]; w = World(seed, rv, (-.5, 12.6, -6.8, 6.8)); rng = np.random.default_rng(seed + 9)
    if water is not None: w.water = W.Moving(np.random.default_rng(seed + 77), water, rv.depth)
    o0 = np.array([0, 0, max(rv.depth * head, .35)]); fl = mode == "forward"
    aim = np.arctan2(fish.pos[1], fish.pos[0]) + np.radians(rng.uniform(-5, 5)) if fl else 0.
    r = np.arange(1.5, 12.2, .02)
    if fl:
        half_f = 19.5 if dname.startswith("mini") else 40.
        b = np.radians(np.arange(-half_f, half_f + .1, .6)); area = .5 * (12.2 ** 2 - 1.5 ** 2) * np.radians(20)
    else:
        half = min(half, 19.5) if dname.startswith("mini") else half
        b = np.radians(np.arange(-half, half + .1, .6)); area = .5 * (12.2 ** 2 - 1.5 ** 2) * np.radians(2 * half)
    els = np.radians(np.arange(-8, 8.1, 2.)) if len(d.tx) > 1 and not fl else np.zeros(1)
    R = rot(aim, np.radians(tilt), fl); st = [[], []]                # pictures are drawn on the nominal pose
    dirs = (np.cos(els)[None, :, None] * np.cos(b)[:, None, None] * R[0] + np.cos(els)[None, :, None] * np.sin(b)[:, None, None] * R[1]
            + np.sin(els)[None, :, None] * R[2])
    pix = o0 + r[:, None, None, None] * dirs[None]
    n = rng.poisson(leaves * 12 * 13) if leaves else 0                # drifting leaves: -42 dB each, 0.5 m/s downstream
    LV, LA = np.c_[rng.uniform(.8, 12.5, n), rng.uniform(-6, 7, n), rng.uniform(.3, rv.depth - .1, n)], 10 ** (-42 / 20) * np.exp(2j * np.pi * rng.random(n))
    for q in range(K):
        j = rng.normal(size=3) * shake if K > 1 else np.zeros(3); ph = 2 * np.pi * 1.7 * .2 * q
        az, el = aim + np.radians(.15) * j[0], np.radians(tilt) + np.radians(.10) * j[1]; o = o0 + [0, .003 * j[2], 0]
        sw = (.02 * live * np.sin(ph * .31), swim * .2 * (q - K / 2), 0) if K > 1 else (0, 0, 0)
        if water is not None: w.water.t = q * water.dt
        if leaves: w.drift = (LV - [0, .5 * .2 * q, 0], LA)
        for s, cap in zip(st, w.frame(d, o, rot(az, el, fl), fish, sw, live * .06 * np.sin(ph) if K > 1 else 0., tick=q)): s.append(d.image(cap, pix))
    gx, gy = r[:, None] * np.cos(aim + 0 * b if fl else b), r[:, None] * np.sin(aim + 0 * b if fl else b); dl = np.radians(.6) * 6.
    hh = o0[2] + r[:, None] * (np.sin(np.radians(tilt)) * np.cos(b) + np.cos(np.radians(tilt)) * np.sin(b)) if fl else None
    res = {}
    for tag, s in zip(("empty", "fish"), st):
        s = np.array(s); I = s.mean(0); out = {}; size = (.12, .25) if fl else (.12, .6)
        C = np.stack([cfar(I[..., q], .02, dl, size)[0] for q in range(len(els))], -1).max(-1)
        if fl:
            J = np.maximum(10 * np.log10(uniform_filter(I[..., 0], (5, 1)) + 1e-9), -60)[:, ::-1]      # from the surface down
            g = uniform_filter(np.minimum(E.gap(J, 3), 25), (9, 1))[:, ::-1].copy(); g[hh > rv.depth - .12] = -99
            C[hh > rv.depth - .12] = -99; out["gap"] = peaks(g, gx, gy)
        out["bright"] = peaks(C, gx, gy)
        if K > 1:
            V = np.sqrt(s).var(0); M = np.stack([cfar(V[..., q], .02, dl, size)[0] for q in range(V.shape[-1])], -1).max(-1)
            if fl: M[hh > rv.depth - .12] = -99
            out["motion"] = peaks(M, gx, gy)
        res[tag] = out
    return res, area


def boat_down(seed, rv, dname, fish, channels=(0.,), half=0., step=.10, length=3.0, cover=None, roll_deg=1.5):
    """Boat moves upstream over the fish; sonar looks down. half: across-track view (deg) of an array."""
    d = CAT[dname]; w = World(seed, rv, (-4, 4, -3.5, 3.5)); rng = np.random.default_rng(seed + 9)
    b = np.radians(np.arange(-half, half + .1, 2.)) if half else np.zeros(1); r = np.arange(.5, rv.depth + 1.2, .012); ys = np.arange(-length / 2, length / 2, step)
    roll = np.radians(roll_deg) * np.sin(2 * np.pi * .7 * ys / .5 + rng.uniform(0, 6)); xo = .03 * np.sin(2 * ys + 1)
    prof = np.zeros((2, len(ys), len(channels) * len(b), len(r))); gx, gy = np.zeros(prof.shape[1:]), np.zeros(prof.shape[1:])
    near = np.hypot(1.25 * rv.depth * np.tan(np.radians(max(half, 14))), .4) + .3
    for i, y in enumerate(ys):
        cr, sr = np.cos(roll[i]), np.sin(roll[i]); R = R_DOWN @ np.array([[cr, 0, sr], [0, 1, 0], [-sr, 0, cr]])
        for c, x in enumerate(channels):
            o = np.array([x + xo[i], y, rv.depth - .08]); dirs = np.cos(b)[:, None] * R[0] + np.sin(b)[:, None] * R[1]
            pix = o + r[None, :, None] * dirs[:, None]; s = slice(c * len(b), (c + 1) * len(b)); gx[i, s], gy[i, s] = pix[..., 0], pix[..., 1]
            for q, cap in enumerate(w.frame(d, o, R, fish, near=near, surf=False, cull=(2, .35))): prof[q, i, s] = d.image(cap, pix)
    res = {}; om = OMEGA[dname]
    for tag, I in zip(("empty", "fish"), prof):
        g = gap(smooth_range(I, .012, .036), r, om, d.sigma * 1.8); res[tag] = {"gap": peaks(uniform_filter(g, (max(1, round(.5 / step)), 1, 5)), gx, gy)}
    width = cover or 2 * rv.depth * .9 * np.tan(np.radians(half)); return res, width * length


OMEGA = {"sounder": .035, "sounder455": .09, "swath32": .016 * .08, "swath16": .016 * .16, "mini": .35 * .028, "mini_sharp": .35 * .017}


def boat3d(seed, rv, fish):
    """One picture of the two-crossed-rows motor boat head, +/-45 deg across, +/-30 deg along."""
    w = World(seed, rv, (-4, 4, -4, 4)); r = np.arange(.5, rv.depth + 1.6, .015); o = np.array([0, 0, rv.depth - .1]); res = {}
    A, B = np.meshgrid(np.radians(np.arange(-45, 46, 3.)), np.radians(np.arange(-30, 31, 3.)), indexing="ij")
    dirs = np.stack([np.sin(A) * np.cos(B), np.sin(B), -np.cos(A) * np.cos(B)], -1); pix = o + r[None, None, :, None] * dirs[:, :, None]
    caps = [(CAT[n], w.frame(CAT[n], o, R_DOWN, fish, near=3.5, surf=False)) for n in ("boat3d_a", "boat3d_b")]
    for q, tag in enumerate(("empty", "fish")):
        I = np.minimum(*[d.image(c[q], pix) for d, c in caps]); g = gap(uniform_filter(I, (3, 3, 3)), r, .08 ** 2, .018)
        res[tag] = {"gap": peaks(uniform_filter(g, (3, 3, 3)), pix[..., 0], pix[..., 1])}
    return res, 2 * rv.depth * .9 * 2 * rv.depth * .9 * np.tan(np.radians(30))


def sidescan(seed, rv, fish, step=.06, length=3.0, tilt=-30., wobble=.5):
    """Side scan towed upstream past the fish; wobble = heading wander, deg rms."""
    d = CAT["sidescan"]; w = World(seed, rv, (-.5, 8, -4, 4)); rng = np.random.default_rng(seed + 9)
    ys = np.arange(-length / 2, length / 2, step); r = np.arange(.5, 7.6, .015); res = {}
    yaw = np.radians(wobble * np.sqrt(2)) * np.sin(2 * np.pi * ys / 1.7 + rng.uniform(0, 6))
    Is = np.zeros((2, len(r), len(ys)))
    for i, y in enumerate(ys):
        o = np.array([0, y, rv.depth - .1]); R = rot(yaw[i], np.radians(tilt))
        for q, cap in enumerate(w.frame(d, o, R, fish, cull=(1, .12))): Is[q, :, i] = d.image(cap, o + r[:, None] * R[0])
    for tag, I in zip(("empty", "fish"), Is):
        alt = rv.depth - .1; hr = np.sqrt(np.maximum(r ** 2 - (alt - .25) ** 2, .01))[:, None]
        c, L = cfar(I, .015, step, (.10, .5)); sh = uniform_filter(10 * np.log10(uniform_filter(I, (5, 3)) + 1e-6), (15, 5))
        bg = L - c; dark = np.stack([bg - np.roll(sh, -int(s / .015), 0) for s in (.15, .3, .5, .7, .9)]).max(0)
        c[hr[:, 0] < 1.2] = -99
        res[tag] = {"bright": peaks(c, hr, ys[None]), "bright+shadow": peaks(c + np.clip(dark, 0, 15), hr, ys[None])}
    return res, 5.8 * length
