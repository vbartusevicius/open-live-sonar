"""Monte Carlo study: python3 run_study.py <part> [n]. Each line of out/<part>.jsonl is one random river with one fish."""
import json, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import scene as S, trial as T

COMB = [(i - 3.5) * .25 for i in range(8)]
#        depth  height of fish centre above bed, other changes
BASE = [dict(depth=1.8, h=h) for h in (.15, .25, .40)] + [dict(depth=d, h=.25) for d in (1.0, 3.0)]
BEDS = [dict(depth=1.8, h=.25, bed="rough"), dict(depth=1.8, h=.25, bed="bright"), dict(depth=1.8, h=.15, fish="barbel")]
BED = {"normal": {}, "rough": dict(stones=6, boulders=.15, dune=.10), "bright": dict(mu_db=-8)}


def uses():
    U = {}
    for d in ("mini", "mini_sharp", "livescope"):
        for m in ("plan", "forward"): U[f"{d}:{m}"] = ("pole", dict(dname=d, mode=m, K=4))
    U["scatter64:plan"] = ("pole", dict(dname="scatter64", mode="plan", K=1)); U["scatter32:plan"] = ("pole", dict(dname="scatter32", mode="plan", K=1))
    U["comb8"] = ("down", dict(dname="sounder", channels=COMB, cover=2.0)); U["single12"] = ("down", dict(dname="sounder", channels=[0.], cover=.35))
    U["comb4x20"] = ("down", dict(dname="sounder455", channels=[-.9, -.3, .3, .9], cover=2.4))
    U["swath32"] = ("down", dict(dname="swath32", half=45)); U["swath16"] = ("down", dict(dname="swath16", half=45))
    U["mini:down"] = ("down", dict(dname="mini", half=19)); U["boat3d"] = ("3d", {}); U["sidescan"] = ("side", {})
    return U


def one(job):
    use, cond, seed = job; kind, kw = uses()[use]; kw = dict(kw); rng = np.random.default_rng(seed + 10 ** 6)
    rv = S.River(depth=cond["depth"], **BED[cond.get("bed", "normal")]); L = .55 if cond.get("fish") == "barbel" else .72
    yaw = rng.normal(0, np.radians(12)); h = cond["h"]
    if kind == "pole":
        r, a = rng.uniform(3, 11.5), np.radians(rng.uniform(-16, 16)); p = (r * np.cos(a), r * np.sin(a), h)
        kw.update(swim=cond.get("swim", 0.), shake=cond.get("shake", 1.)); res, area = T.pole(seed, rv, fish=S.Fish(p, L, yaw), **kw)
    elif kind in ("down", "3d"):
        w = kw.get("cover", 2 * rv.depth * .9 * np.tan(np.radians(kw.get("half", 45)))) / 2; p = (rng.uniform(-w, w), rng.uniform(-.6, .6), h); f = S.Fish(p, L, yaw)
        res, area = T.boat_down(seed, rv, fish=f, **kw) if kind == "down" else T.boat3d(seed, rv, f)
    else:
        p = (rng.uniform(1.3, 6.5), rng.uniform(-.7, .7), h); res, area = T.sidescan(seed, rv, S.Fish(p, L, yaw))
    fwd = kw.get("mode") == "forward"; R0 = np.hypot(p[0], p[1])
    near = lambda q: abs(np.hypot(q[1], q[2]) - R0) < .4 if fwd else np.hypot(q[1] - p[0], q[2] - p[1]) < .45
    out = dict(use=use, seed=seed, area=round(area, 2), pos=[round(float(v), 2) for v in p], **cond)
    out["hit"] = {k: round(max([q[0] for q in v if near(q)] or [-99]), 2) for k, v in res["fish"].items()}
    out["false"] = {k: [round(q[0], 2) for q in v] for k, v in res["empty"].items()}
    return out


PARTS = {
    "boats": (["comb8", "single12", "comb4x20", "swath32", "swath16", "mini:down", "boat3d", "sidescan"], BASE + BEDS, 80),
    "mini": (["mini:plan", "mini:forward", "mini_sharp:plan"], BASE + BEDS + [dict(depth=1.8, h=.4, swim=.3), dict(depth=1.8, h=.25, shake=4.)], 48),
    "livescope": (["livescope:plan", "livescope:forward"], BASE + [dict(depth=1.8, h=.25, bed="rough"), dict(depth=1.8, h=.25, shake=4.)], 32),
    "custom": (["scatter64:plan", "scatter32:plan"], BASE + [dict(depth=1.8, h=.25, bed="rough")], 40),
}

if __name__ == "__main__":
    part = sys.argv[1]; U, conds, n = PARTS[part]; n = int(sys.argv[2]) if len(sys.argv) > 2 else n; t = time.time()
    jobs = [(u, c, 1000 * i + k) for k in range(n) for i, c in enumerate(conds) for u in U]
    Path("out").mkdir(exist_ok=True); F = Path(f"out/{part}.jsonl"); done = set()
    if F.exists():                                       # resume an interrupted run
        L = [l for l in F.read_text().splitlines() if l.endswith("}")]; F.write_text("".join(l + "\n" for l in L))
        done = {(o["use"], o["seed"]) for o in map(json.loads, L)}
    jobs = [j for j in jobs if (j[0], j[2]) not in done]
    with Pool(int(sys.argv[3]) if len(sys.argv) > 3 else 4) as P, open(F, "a") as f:
        for o in P.imap_unordered(one, jobs): f.write(json.dumps(o) + "\n"); f.flush()
    print(part, len(jobs), "trials", round(time.time() - t), "s")
