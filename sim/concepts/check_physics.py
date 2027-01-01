"""Checks of the simulator against textbook results. Exits non-zero on failure."""
import sys
import numpy as np
import designs as D, scene as S, engine as E, water as W

ok = True
def check(name, got, want, tol):
    global ok; good = abs(got - want) <= tol; ok &= good
    print(f"{'PASS' if good else 'FAIL'}  {name}: {got:.2f} (theory {want:.2f} +/- {tol})")

rng = np.random.default_rng(1); cat = D.catalogue(); R0 = np.eye(3); o = np.zeros(3)
# 1. calibrated echo level: a 0 dB point at 5 m reads 0 dB after range compensation
d = cat["livescope"]; d.noise_db = -200
P = np.array([[5., 0, 0]]); c = d.capture(P, np.array([1 + 0j]), o, R0, rng)
rr = np.arange(4.9, 5.1, .002); pix = np.stack([rr, 0 * rr, 0 * rr], -1)
check("on-axis level of a 0 dB target, dB", 10 * np.log10(d.image(c, pix).max()), 0, .4)
# 2. beam width of a Hamming line of 128 x 0.55 lambda: 1.30 lambda/L
a = np.radians(np.linspace(-2, 2, 801)); pix = np.stack([5 * np.cos(a), 5 * np.sin(a), 0 * a], -1)
I = d.image(c, pix, tvg=False); w = np.degrees(np.ptp(a[I > I.max() / 2]))
check("LiveScope-class beam width, deg", w, np.degrees(1.30 / (128 * .55)), .08)
# 3. two-way range width of the Gaussian envelope: 2.355 sigma / sqrt 2 in intensity
d = cat["sounder"]; d.noise_db = -200; d = d
c = d.capture(np.array([[2., 0, 0]]), np.array([1 + 0j]), o, R0, rng)
rr = np.arange(1.85, 2.15, .0005); I = d.image(c, np.stack([rr, 0 * rr, 0 * rr], -1), tvg=False)
check("range width, cm", 100 * np.ptp(rr[I > I.max() / 2]), 100 * .020 * 2.355 / np.sqrt(2), .25)
# 4. disc sounder beam, one way -3 dB = two way -6 dB
a = np.radians(np.linspace(-15, 15, 301)); lev = []
for q in a:
    c = d.capture(np.array([[2 * np.cos(q), 2 * np.sin(q), 0]]), np.array([1 + 0j]), o, R0, rng)
    lev.append(d.image(c, np.array([[2., 0, 0]]), tvg=False)[0])
lev = np.array(lev); check("sounder beam width, deg", np.degrees(np.ptp(a[lev > lev.max() / 4])), 12, .5)
# 5. flat Lambert bed below a sounder: level = mu + 10 log(insonified area) near nadir, averaged over speckle
rv = S.River(); vals = []
G0 = S.G
for i in range(60):
    n = 20000; xy = rng.uniform(-1, 1, (n, 2)); P = np.c_[np.full(n, 2.), xy]
    w = (rng.normal(size=n) + 1j * rng.normal(size=n)) / np.sqrt(2) * np.sqrt(4 / n)
    amp = S.bed_amp(P, np.tile([-1., 0, 0], (n, 1)), w, o, -14)
    c = d.capture(P, amp, o, R0, rng); rr = np.arange(1.98, 2.12, .004)
    vals.append(d.image(c, np.stack([rr, 0 * rr, 0 * rr], -1)))
lvl = np.mean(vals, 0)
yy = np.linspace(-1, 1, 801); YY, ZZ = np.meshgrid(yy, yy); r = np.sqrt(4 + YY ** 2 + ZZ ** 2); k = d.k; w = d.tx[0][0, 9]
g = (np.sinc(k * w * YY / r / 2 / np.pi) * np.sinc(k * w * ZZ / r / 2 / np.pi)) ** 4
th = [np.sum(10 ** -1.4 * (2 / r) ** 2 * g * (2 / r) ** 2 * np.exp(-((q - r) / .02) ** 2) * (q / r) ** 4) * (yy[1] - yy[0]) ** 2 for q in rr]
check("peak bed echo from a flat Lambert bed, dB", 10 * np.log10(lvl.max()), 10 * np.log10(max(th)), .8)
# 6. fish strength follows the published regression: 72 cm salmon side-on -25.0 dB; head-on about 17 dB lower
f = S.Fish((0, 0, 0)); v = []
for yaw in (0, np.pi / 2):
    f.yaw = yaw; v.append(np.mean([np.sum(np.abs(S.fish_scatterers(rng, f, np.array([5., 0, 0]), o)[1]) ** 2) for _ in range(300)]))
check("salmon side-on strength, dB", 10 * np.log10(v[0]), 25.6 * np.log10(72) - 72.6, .3)
check("side-on minus head-on, dB", 10 * np.log10(v[0] / v[1]), 17.4, .4)
# 7. shadow: a 10 cm stone 5 m from a head 1 m up shades the bed behind it for 0.1*5/(0.9) m
Z = np.zeros((40, 400), np.float32); Z[:, int(5 / S.G)] = .1
x = np.arange(5.1, 8, .01); v = E.visible(np.c_[x, 0 * x + .6, 0 * x], [0, .6, 1.], Z, S.G, 0, 0)
check("shadow length behind a 10 cm stone, m", x[~v].max() - 5, .1 * 5 / .9, .12)
# 8. swirls: phase of a 10 m path. Long-path theory k sqrt(2 L l) x index rms, less the finite-path factor 1 - l/L (exponential law)
L, l, k = 10., .75 * 1.8, 2 * np.pi * 800e3 / D.C; w = W.Water(swirl=.1, temp=.01, points=10); leg = []
for i in range(80):
    go, back = W.Moving(np.random.default_rng(i), w, 1.8).legs(np.array([[L, 0, 1.]]), np.array([0, 0, 1.]), np.array([0, 1., 0]), np.array([-.032, 0., .032]))
    leg.append([go[1, 0], back[1, 0]])
go, back = k * np.array(leg).T; q = k * np.sqrt(2 * L * l * (1 - l / L))
check("swirl phase, temperature part, there and back, rad", np.sqrt(np.mean((go + back) ** 2)), 2 * q * w.temp * W.DC_DT / D.C, .15)
check("swirl phase, flow part, one way, rad", np.sqrt(np.mean((go - back) ** 2)) / 2, q * w.swirl / D.C, .2)
# 9. particles: mean picture level = Sv + 10 log(volume of one sample of the beam)
d = cat["mini"]; d.noise_db = -200; w = W.Water(sv=-50., patchy=0., swirl=0, temp=0, points=300000); lv = []
rr = np.arange(4, 7, .05); pix = np.stack([rr, 0 * rr, 0 * rr + 10], -1); oo = np.array([0, 0, 10.]); yy = np.linspace(-.6, .6, 2401); zz = np.linspace(-1, 1, 41)
for i in range(16):
    P, A = W.Moving(np.random.default_rng(i), w, 20.).particles(oo, R0[0]); near = np.abs(P[:, 2] - 10) < 5
    lv.append(d.image(d.capture(P[near], A[near], oo, R0, rng), pix))
th = np.arange(-.6, .6, .002); dirs = lambda u, v: np.c_[np.sqrt(1 - u ** 2 - v ** 2), u, v]
u, v = np.meshgrid(th, th); ok_ = u ** 2 + v ** 2 < .9; Dv = dirs(u[ok_], v[ok_]) * 5.
Pt, _ = E.field(Dv, d.tx, d.k, 0.); Pr, _ = E.field(Dv, d.rx, d.k, 0.); _, ax = E.field(np.array([[5., 0, 0]]), d.rx, d.k, 0.)
g = np.abs(Pt[0]) ** 2 * np.abs((d.wr / d.wr.sum()) @ (Pr * np.exp(1j * d.k * ax))) ** 2 * 5. ** 4
solid = np.sum(g / np.sqrt(1 - u[ok_] ** 2 - v[ok_] ** 2)) * .002 ** 2
check("echo of drifting particles, dB", 10 * np.log10(np.mean(np.array(lv) / rr ** 2)), -50 + 10 * np.log10(solid * np.sqrt(np.pi) * d.sigma), .6)
print("sidelobes: scatter64 %.1f dB, scatter32 %.1f dB" % (cat["scatter64"].sl, cat["scatter32"].sl))
sys.exit(not ok)
