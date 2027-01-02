"""Sonar designs, built from public data where it exists. Every aperture marked 'est.' is an assumption.

A frame is one sounding set at a pose; Design.image() returns intensity on a pixel grid, in river coordinates.
Sonar axes: f = look direction, a = horizontal/array axis, e = f-perpendicular second axis.
"""
import numpy as np
import engine as E

C = 1447.0      # m/s at 10 C, fresh


def ap(pos, n, u, w, h, mu=1, mv=1):
    """Rectangular aperture w (along u) x h (along n x u), split into mu x mv sub-points."""
    n, u = np.asarray(n, float), np.asarray(u, float); v = np.cross(n, u)
    return np.array([np.r_[np.asarray(pos) + (i - (mu - 1) / 2) * w / mu * u + (j - (mv - 1) / 2) * h / mv * v, n, u, w / mu, h / mv]
                     for i in range(mu) for j in range(mv)])


class Design:
    """tx, rx: aperture lists in local axes (n, u, v) with origin at the head; steer fans are set by the grid."""
    def __init__(s, name, f0, sigma, tx, rx, rmin, rmax, alpha_db, wt=None, wr=None, noise_db=-95.0, blank=0.0):
        s.name, s.f0, s.sigma, s.tx, s.rx, s.rmin, s.rmax = name, f0, sigma, tx, rx, rmin, rmax
        s.k = 2 * np.pi * f0 / C; s.alpha = alpha_db / 8.686; s.noise_db = noise_db
        s.wt = np.ones(len(tx)) if wt is None else wt; s.wr = np.ones(len(rx)) if wr is None else wr
        s.dr = sigma * .6

    def place(s, aps, o, R):
        out = []
        for a in aps:
            b = a.copy(); b[:, 0:3] = a[:, 0:3] @ R + o; b[:, 3:6] = a[:, 3:6] @ R; b[:, 6:9] = a[:, 6:9] @ R; out.append(b)
        return out

    def add(s, P, amp, phase, T, X, depth, surf, ns, water=None, o=None, axis=None):
        """Channel data of scatterers P; phase: random phase per point for the leg that bounces off the surface."""
        if len(P) == 0: return 0
        Pt, dt = E.field(P, T, s.k, s.alpha); Pr, dr = E.field(P, X, s.k, s.alpha)
        if water is not None:                                       # swirls lengthen or shorten each leg
            off = np.array([(a[:, :3].mean(0) - o) @ axis for a in T + X]); go, back = water.legs(P, o, axis, off); e, b = go[:len(T)], back[len(T):]
            bend = lambda F, q, x: ((F * np.exp(-1j * s.k * x)).astype(np.complex64), (q + x).astype(np.float32))
            Pt, dt = bend(Pt, dt, e); Pr, dr = bend(Pr, dr, b)
        d = E.synth(amp, Pt, dt, Pr, dr, s.k, s.rmin, s.dr, ns, s.sigma)
        if surf > 0:
            Q = P.copy(); Q[:, 2] = 2 * depth - P[:, 2]; a2 = amp * surf * np.exp(2j * np.pi * phase)
            Qt, qt = E.field(Q, T, s.k, s.alpha); Qr, qr = E.field(Q, X, s.k, s.alpha)
            if water is not None: Qt, qt = bend(Qt, qt, e); Qr, qr = bend(Qr, qr, b)
            d += E.synth(a2, Qt, qt, Pr, dr, s.k, s.rmin, s.dr, ns, s.sigma) + E.synth(a2, Pt, dt, Qr, qr, s.k, s.rmin, s.dr, ns, s.sigma)
        return d

    def capture(s, P, amp, o, R, rng, depth=None, surf=0.0, fish=None, water=None):
        """R rows: local look, array, third axis in world. fish: (shadowed bed mask, fish points, fish amplitudes).
        Returns (empty, with fish) captures; the two share bed, noise and surface."""
        keep = lambda P, a: (np.abs(a) > 0) & (np.linalg.norm(P - o, axis=1) < s.rmax + .5) & ((P - o) @ R[0] > 0)
        T, X = s.place(s.tx, o, R), s.place(s.rx, o, R); ns = int((s.rmax + .6 - s.rmin) / s.dr); ph = rng.random(len(P))
        arg = (T, X, depth, surf, ns, water, o, R[1]); m = keep(P, amp); d = s.add(P[m], amp[m], ph[m], *arg)
        d = (d + 10 ** (s.noise_db / 20) * (rng.normal(size=d.shape) + 1j * rng.normal(size=d.shape)) / np.sqrt(2)).astype(np.complex64)
        ct, cr = np.array([t[:, :3].mean(0) for t in T]), np.array([x[:, :3].mean(0) for x in X])
        if fish is None: return (d, ct, cr)
        hid, fp, fa = fish; h = m & hid; f = keep(fp, fa)
        d2 = d - s.add(P[h], amp[h], ph[h], *arg) + s.add(fp[f], fa[f], rng.random(f.sum()), *arg)
        return (d, ct, cr), (d2, ct, cr)

    def image(s, cap, pix, o=None, tvg=True):
        d, ct, cr = cap
        I = np.abs(E.das(pix, ct, cr, s.wt / s.wt.sum(), s.wr / s.wr.sum(), s.k, s.rmin, s.dr, d)) ** 2
        if tvg:
            r = np.linalg.norm(pix - ct.mean(0), axis=-1); I = I * r ** 4 * np.exp(4 * s.alpha * r)
        return I


X, Y, Z = np.eye(3)
H = lambda n: .54 - .46 * np.cos(2 * np.pi * (np.arange(n) + .5) / n)


def line(n, pitch, w, h, axis=1):
    u = np.eye(3)[axis]
    return [ap((i - (n - 1) / 2) * pitch * u, X, u, w, h) for i in range(n)]


def scattered(n, size, w, h, k, seed=5, steps=2500):
    """Non-overlapping pads in a square, moved one at a time by simulated annealing to lower the peak sidelobe."""
    rng = np.random.default_rng(seed)
    uu, vv = [q.ravel() for q in np.meshgrid(np.linspace(-.75, .75, 101), np.linspace(-.3, .3, 41))]
    side = uu ** 2 + vv ** 2 > (1.5 * 2 * np.pi / k / size) ** 2
    lo = np.array([-size / 2 + w / 2, -size / 2 + h / 2])
    free = lambda p, P: all(abs(p[0] - q[0]) > w + .0015 or abs(p[1] - q[1]) > h + .0015 for q in P)
    P = []
    while len(P) < n:
        p = rng.uniform(lo, -lo)
        if free(p, P): P.append(p)
    col = lambda p: np.exp(1j * k * (uu * p[0] + vv * p[1]))
    af = sum(col(p) for p in P); cost = np.abs(af)[side].max() / n; best = (cost, list(P))
    for i in range(steps):
        j = rng.integers(n); q = np.clip(P[j] + rng.normal(0, .02 * (1 - i / steps) + .002, 2), lo, -lo)
        if not free(q, P[:j] + P[j + 1:]): continue
        a2 = af - col(P[j]) + col(q); c2 = np.abs(a2)[side].max() / n
        if c2 < cost or rng.random() < np.exp(-(c2 - cost) / (.004 * (1 - i / steps) + 1e-5)):
            P[j], af, cost = q, a2, c2
            if cost < best[0]: best = (cost, list(P))
    return [ap([0, a, b], X, Y, w, h) for a, b in best[1]], 20 * np.log10(best[0])


def catalogue():
    D = {}
    lam = lambda f: C / f
    # Ready-made live sonar, small: 39 deg fan (maker), 20 deg slice (est., same as its big brother), 125 mm case.
    f = 800e3
    for tag, L, sl in (("", .064, .349), ("_sharp", .100, .349), ("_tall", .064, .698)):   # length est. 64 or 100 mm; slice 20 or 40 deg
        n = int(round(L / (1.4 * lam(f)))); p = L / n
        D["mini" + tag] = Design("mini" + tag, f, .008, [ap([0, 0, .0], X, Y, lam(f) / .75, lam(f) * .886 / sl)],
                                 line(n, p, p * .9, lam(f) * .886 / sl), .7, 12.5, .2, wr=H(n))
    # Used Garmin LiveScope class: 135 x 20 deg, about 96 mm, two-wavelength range detail.
    n = 128; p = .55 * lam(f)
    D["livescope"] = Design("livescope", f, .007, [ap([0, 0, 0], X, Y, .4 * lam(f), lam(f) * .886 / .349)],
                            line(n, p, p * .9, lam(f) * .886 / .349), .7, 12.5, .2, wr=H(n))
    # Ready-made side scan: 1 MHz, 190 mm case; 120 mm element, 50 deg tall fan (est.).
    f = 1000e3
    D["sidescan"] = Design("sidescan", f, .012, [ap([0, 0, 0], X, Y, .12, lam(f) * .886 / .87, mu=24)],
                           [ap([0, 0, 0], X, Y, .12, lam(f) * .886 / .87, mu=24)], .4, 9., .3)
    # One cheap 200 kHz depth-sounder disc: 12 deg beam, 5 cm range blur incl. ringing, 0.45 m dead zone (est.).
    f = 200e3; w = .886 * lam(f) / np.radians(12)
    e = [ap([0, 0, 0], X, Y, w, w)]
    D["sounder"] = Design("sounder", f, .020, e, e, .45, 4.5, .02)
    f = 455e3; w = .886 * lam(f) / np.radians(20)
    e = [ap([0, 0, 0], X, Y, w, w)]
    D["sounder455"] = Design("sounder455", f, .015, e, e, .40, 4.5, .07)
    # Custom heads of the 2026-12-31 review.
    f = 600e3; k = 2 * np.pi * f / C
    rx, sl = scattered(64, .120, .0013, .010, k)
    col = [ap([0, .075, (i - 3.5) * .010], X, Y, .0015, .009) for i in range(8)]
    D["scatter64"] = Design("scatter64", f, .008, col, rx, .7, 12.5, .12); D["scatter64"].sl = sl
    rx, sl = scattered(32, .120, .0013, .010, k)
    D["scatter32"] = Design("scatter32", f, .008, col, rx, .7, 12.5, .12); D["scatter32"].sl = sl
    # Down-looking crossed line: 32 receivers across the track, one long transmitter along it.
    n = 32; p = .6 * lam(f)
    for m in (16, 32):
        D[f"swath{m}"] = Design(f"swath{m}", f, .010, [ap([0, 0, 0], X, Z, .100, .5 * lam(f), mu=12)],
                                line(m, p, p * .9, .006), .4, 4.5, .12, wr=H(m))
    # Motor boat of the review: two crossed rows of 32, each with a crossed row of 16 transmitters.
    row = lambda m, ax: line(m, p, p * .9, p * .9, ax)
    D["boat3d_a"] = Design("boat3d_a", f, .010, row(16, 2), row(32, 1), .4, 4.5, .12, wt=H(16), wr=H(32))
    D["boat3d_b"] = Design("boat3d_b", f, .010, row(16, 1), row(32, 2), .4, 4.5, .12, wt=H(16), wr=H(32))
    # What 50 m would take: half a metre of receivers, 20 deg or 3 deg tall, for a narrow fan of +/- 7 deg.
    f = 800e3; n = 72
    for tag, sl in (("long", .349), ("longflat", .052)):
        D[tag] = Design(tag, f, .008, [ap([0, 0, 0], X, Y, 4 * lam(f), lam(f) * .886 / sl)], line(n, 4 * lam(f), 3.6 * lam(f), lam(f) * .886 / sl), .7, 12.5, .2, wr=H(n))
    for d in D.values(): d.size = max(a[:, 1].max() for a in d.rx) - min(a[:, 1].min() for a in d.rx)
    return D
