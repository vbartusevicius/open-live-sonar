"""The small river test: one bought side-scan element, one fixed beam, loudness only. What can it prove?

python3 rig.py [rivers]. Writes out/rig.jsonl; python3 rig.py report prints the tables.
Gain 8 dB stands for averaging 7 quick pings into each of the pictures, half a second apart.
"""
import json, sys
from collections import defaultdict
from multiprocessing import Pool
import numpy as np
from scipy.ndimage import uniform_filter1d
import designs as D, far as F, scene as S, trial as T, water as W
from run_study import BED, WATER

LAM, N, LONG = D.C / 450e3, 18, .18   # 18 cm elements, the length that gives a 1 deg beam at 450 kHz (assumed: no maker publishes it)
PULSE = .05                           # m: a burst of about 50 waves
NOISE = -100.                         # dB under the sent level at 1 m, per tenth of the line: 2 W sent, 88 dB re uPa heard (estimate)


def rig(name):
    """'single': one bought element sends and listens. 'crossed': a second one, turned on its side, sends a flat, thin fan."""
    thin = LAM * .886 / np.radians(50); p = LONG / N
    tx = D.ap([0, 0, 0], D.X, D.Y, LONG, thin, mu=N) if name == "single" else D.ap([0, 0, 0], D.X, D.Y, thin, LONG, mv=N)
    s = D.Design(name, 450e3, PULSE, [tx], [D.ap([0, (i - (N - 1) / 2) * p, 0], D.X, D.Y, .9 * p, thin) for i in range(N)], .7, 12.5, 3.13e-13 * 450e3 ** 2, noise_db=NOISE)
    s.size = LONG; return s


for _n in ("single", "crossed"): T.CAT[_n] = rig(_n)


def change(A, B, dr):
    """Loudness before and after (pictures, range): how far each range cell moved, against how much it wanders by itself."""
    a, b = (20 * np.log10(uniform_filter1d(x, max(1, round(.06 / dr)), axis=1) + 1e-9) for x in (A, B))
    return np.abs(uniform_filter1d((b.mean(0) - a.mean(0)) / np.sqrt(a.var(0) + b.var(0) + .25), round(.10 / dr)))


def one(job):
    """Helper lowers a dead fish on a thin line, or only the line, between two short recordings."""
    R, length, water, beam, gain, bed, seed = job; seed += 9 * 10 ** 7; rng = np.random.default_rng(seed); x = R + rng.uniform(-1.3, 1.3)
    fish = S.Fish((x, rng.normal(0, .004 * R), .15 if length < .4 else .25), length, rng.normal(0, .2))
    st, r, a, b = F.far(seed, S.River(depth=2., **BED[bed]), beam, fish, R, K=24, live=1., shake=.2, tilt=None, chirp=gain,
                        water=W.Water(**{**WATER[water].__dict__, "dt": .5}), head=.5, pulse=PULSE, raw=True)
    i = len(a) // 2; e, f = (np.sqrt(np.array(s))[:, :, i] for s in st); dr = r[1] - r[0]; m = np.abs(r - x) < .3
    empty, full = change(e[:12], e[12:], dr), change(e[:12], f[12:], dr); mu = e.mean(0); top = mu > np.quantile(mu, .8); k = np.argmax(np.where(m, f[12:].mean(0), 0))
    return dict(R=R, len=length, water=water, beam=beam, gain=gain, bed=bed, seed=seed, empty=round(float(empty[m].max()), 2), anywhere=round(float(empty.max()), 2), hit=round(float(full[m].max()), 2),
                beta=round(float(np.median((e.std(0) / mu)[top])), 3), over_bed=round(float(20 * np.log10(f[12:].mean(0)[k] / np.median(mu))), 1))


def report():
    G = defaultdict(list)
    for l in open("out/rig.jsonl"): o = json.loads(l); G[o["beam"], o["R"], o["len"], o["water"], o["gain"], o["bed"]].append(o)
    E = [o["empty"] for v in G.values() for o in v]; t = np.quantile(E, .9)
    print(f"One rule for all rivers: say 'fish' above {t:.2f}, wrong on 1 bare line in 10 over all {len(E)} rivers")
    print("beam, range, fish, water, gain, bed | fish found | bare lines called fish | stone flicker 50/10/90 % | fish over bed dB 50/10/90 % | n")
    for k, v in sorted(G.items()):
        e, h, q, c = (np.array([o[t_] for o in v]) for t_ in ("empty", "hit", "beta", "over_bed"))
        print(*k, "|", f"{np.mean(h > t):.0%} | {np.mean(e > t):.0%} |", *np.round(np.quantile(q, [.5, .1, .9]), 2), "|", *np.round(np.quantile(c, [.5, .1, .9]), 1), "|", len(v))


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]: report(); sys.exit()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    C = [(25., .25, "calm", "crossed", 8, "normal"), (48., .25, "calm", "single", 8, "normal"), (10., .25, "calm", "single", 8, "normal")] + [
         (25., .25, w, "single", g, b) for w, g, b in (("calm", 8, "normal"), ("calm", 0, "normal"), ("swirls", 8, "normal"), ("calm", 8, "bright"), ("bad", 8, "normal"))]
    with Pool(4) as p, open("out/rig.jsonl", "a") as f:
        for o in p.imap_unordered(one, [(*c, s) for s in range(n) for c in C]): f.write(json.dumps(o) + "\n"); f.flush()
