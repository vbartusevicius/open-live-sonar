"""Monte Carlo study: python3 run_study.py <part> [n]. Each line of out/<part>.jsonl is one random river with one fish."""
import json, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import designs as D, scene as S, trial as T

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
    U["mini:down"] = ("down", dict(dname="mini", half=19)); U["swath32:25deg"] = ("down", dict(dname="swath32", half=25)); U["boat3d"] = ("3d", {}); U["sidescan"] = ("side", {})
    return U


def variants():
    """Stress tests of the row of eight sounders: one weakness at a time. Values: (sounder, boat_down, river, fish) changes."""
    V = {"baseline": {}}
    for b in (8, 18, 25): V[f"beam {b} deg"] = dict(beam=b)
    for s in (.035, .05): V[f"echo blur {round(s * 235)} cm"] = dict(sigma=s)
    V["dead zone 0.8 m"] = dict(blank=.8)
    for s in (.2, .4): V[f"one sounding per {round(s * 100)} cm"] = dict(step=s)
    V["bubbly water (10x)"] = dict(sv=-45.)
    V["strong bed (+6 dB)"] = dict(mu=-8.); V["weak fish (-6 dB)"] = dict(weak=6.)
    V["bouldery bed"] = dict(bed="rough"); V["6 sounders, 35 cm apart"] = dict(ch=[(i - 2.5) * .35 for i in range(6)])
    V["4 sounders, 50 cm apart"] = dict(ch=[(i - 1.5) * .5 for i in range(4)]); V["rocking 5 deg"] = dict(roll=5.)
    V["all weaknesses"] = dict(beam=18, sigma=.035, step=.2, sv=-45., weak=6., roll=5., bed="rough")
    return V


def stress(job):
    name, cond, seed = job; v = variants()[name]; rng = np.random.default_rng(seed + 10 ** 6)
    w = .886 * D.C / 200e3 / np.radians(v.get("beam", 12)); e = [D.ap([0, 0, 0], D.X, D.Y, w, w)]
    T.CAT["v"] = D.Design("v", 200e3, v.get("sigma", .020), e, e, v.get("blank", .45), 4.5, .02); T.OMEGA["v"] = np.radians(v.get("beam", 12)) ** 2 * .8
    T.SV = v.get("sv", -55.); ch = v.get("ch", COMB); rv = S.River(depth=cond["depth"], **BED[v.get("bed", "normal")]); rv.mu_db = v.get("mu", rv.mu_db)
    S.WEAK_DB = v.get("weak", 0.); p = (rng.uniform(-1, 1), rng.uniform(-.6, .6), cond["h"])
    res, area = T.boat_down(seed, rv, "v", S.Fish(p, .72, rng.normal(0, np.radians(12))), channels=ch, cover=2., step=v.get("step", .1), roll_deg=v.get("roll", 1.5))
    hit = max([q[0] for q in res["fish"]["gap"] if np.hypot(q[1] - p[0], q[2] - p[1]) < .45] or [-99])
    return dict(use=name, seed=seed, area=area, pos=[round(float(q), 2) for q in p], hit=dict(gap=round(hit, 2)), **cond,
                false=dict(gap=[round(q[0], 2) for q in res["empty"]["gap"]]))


def one(job):
    use, cond, seed = job; kind, kw = uses()[use]; kw = dict(kw); rng = np.random.default_rng(seed + 10 ** 6)
    rv = S.River(depth=cond["depth"], **BED[cond.get("bed", "normal")]); L = .55 if cond.get("fish") == "barbel" else .72
    yaw = rng.normal(0, np.radians(12)); h = cond["h"]
    if kind == "pole":
        r, a = rng.uniform(3, 11.5), np.radians(rng.uniform(-16, 16)); p = (r * np.cos(a), r * np.sin(a), h)
        kw.update(swim=cond.get("swim", 0.), shake=cond.get("shake", 1.), live=cond.get("live", 1.), leaves=cond.get("leaves", 0.)); S.WEAK_DB = cond.get("weak", 0.); rv.surface = cond.get("surface", rv.surface); res, area = T.pole(seed, rv, fish=S.Fish(p, L, yaw), **kw)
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
    "boats": (["comb8", "single12", "comb4x20", "swath32", "swath16", "swath32:25deg", "mini:down", "boat3d", "sidescan"], BASE + BEDS, 80),
    "mini": (["mini:plan", "mini:forward", "mini_sharp:plan"], BASE + BEDS + [dict(depth=1.8, h=.4, swim=.3), dict(depth=1.8, h=.25, shake=4.)], 48),
    "stress": (list(variants()), [dict(depth=1.8, h=.25), dict(depth=1.2, h=.25), dict(depth=1.8, h=.15)], 60),
    "ministress": (["mini:plan"], [dict(depth=1.8, h=.25, **q) for q in (dict(live=.3), dict(live=.1), dict(leaves=.1), dict(surface=.7), dict(weak=6.), dict(shake=10.),
                                   dict(live=.3, leaves=.1, surface=.7, weak=6., shake=4., bed="rough"))], 40),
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
        for o in P.imap_unordered(stress if part == "stress" else one, jobs): f.write(json.dumps(o) + "\n"); f.flush()
    print(part, len(jobs), "trials", round(time.time() - t), "s")
