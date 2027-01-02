"""Monte Carlo study: python3 run_study.py <part> [n]. Each line of out/<part>.jsonl is one random river with one fish."""
import json, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import designs as D, far as FAR, scene as S, trial as T, water as W

COMB = [(i - 3.5) * .25 for i in range(8)]
#        depth  height of fish centre above bed, other changes
BASE = [dict(depth=1.8, h=h) for h in (.15, .25, .40)] + [dict(depth=d, h=.25) for d in (1.0, 3.0)]
BEDS = [dict(depth=1.8, h=.25, bed="rough"), dict(depth=1.8, h=.25, bed="bright"), dict(depth=1.8, h=.15, fish="barbel")]
BED = {"normal": {}, "rough": dict(stones=6, boulders=.15, dune=.10), "bright": dict(mu_db=-8), "uneven": dict(dune=.30)}


WATER = {"still": W.Water(flow=0, swirl=0, temp=0, sv=-120), "calm": W.Water(), "silty": W.Water(sv=-50.), "bubbly": W.Water(sv=-40., patchy=1.5),
         "mid": W.Water(swirl=.17, temp=.03), "sunny": W.Water(edge=.05), "hotedge": W.Water(edge=.10), "flowonly": W.Water(swirl=.25), "warmonly": W.Water(temp=.05), "weir": W.Water(sv=-30., patchy=1.5), "swirls": W.Water(swirl=.25, temp=.05), "hot": W.Water(swirl=.25, temp=.20),
         "bad": W.Water(swirl=.25, temp=.05, sv=-40., patchy=1.5)}


def uses():
    U = {}
    for d in ("mini", "mini_sharp", "mini_tall", "livescope"):
        for m in ("plan", "forward"): U[f"{d}:{m}"] = ("pole", dict(dname=d, mode=m, K=4))
    U["scatter64:plan"] = ("pole", dict(dname="scatter64", mode="plan", K=1)); U["scatter32:plan"] = ("pole", dict(dname="scatter32", mode="plan", K=1))
    U["scatter64:live"] = ("pole", dict(dname="scatter64", mode="plan", K=4))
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


def far(job):
    use, c, seed = job; seed += 5 * 10 ** 7 * c.get("fresh", 0); rng = np.random.default_rng(seed + 10 ** 6); rv = S.River(depth=c["depth"], **BED[c.get("bed", "normal")]); R = c["R"]
    h = c["h"]; yaw = rng.normal(0, np.radians(12)) if not c.get("swim") else rng.uniform(0, 2 * np.pi)
    p = (R + rng.uniform(-.6, .6), rng.uniform(-.8, .8), h)
    res, area, b = FAR.far(seed, rv, use, S.Fish(p, c["len"], yaw), R, K=c.get("K", 4), swim=c.get("swim", 0.), live=c.get("live", 1.), shake=c.get("shake", 1.), head=c.get("head", .55), tilt=c.get("tilt", None if "/" in use else -1.5), move=c.get("move", 0.), aim=c.get("aim", 0.), flaw=c.get("flaw"), pulse=c.get("pulse"), turns=c.get("turns", False), chirp=18. + c.get("gain", 0), water=W.Water(**{**WATER[c.get("water", "calm")].__dict__, "dt": c.get("dt", .5)}), known=c.get("known", 1), bank=c.get("bank"))
    near = lambda q: abs(q[1] - p[0]) < .45 + c.get("swim", 0) * .5 and abs(q[2] - p[1]) < max(.45, .6 * b) + c.get("swim", 0) * .5
    out = dict(use="far:" + use, seed=job[2], area=round(area, 2), spot=round(b, 3), pos=[round(float(v), 2) for v in p], **c)
    out["hit"] = {k: round(max([q[0] for q in v if near(q)] or [-99]), 2) for k, v in res["fish"].items()}
    out["false"] = {k: [round(q[0], 2) for q in v] for k, v in res["empty"].items()}
    return out


SALMON, SMALL, ASP = dict(len=.72, h=.25), dict(len=.25, h=.15), dict(len=.50, h=.90, swim=.8, K=8, dt=.25)
DRIFTER = dict(len=.25, h=.50, swim=.5, K=8, dt=.25)          # a 25 cm fish on the move


FIX = dict(depth=2., R=48., shake=.2, head=.85, fresh=1)
POLE = dict(FIX, K=8, known=2, bank=(1.0, 15.), tilt=-3., shake=1.)          # fixed head on a 2 cm pole; the bed's echoes take the shake out
WIDE, HALFW, FULLW, SLIM, COMPACT, COMPACT16 = "0.25/7/450/1.2/7", "0.25/7/450/2.4/10", "0.113/7/450/0.55/4", "0.25/3/450/4.4/20", "0.113/7/450/1.1/6", "0.113/7/450/2.2/6"      # 48, 24, 90, 13, 52 and 26 deg of view


def one(job):
    if "R" in job[1]: return far(job)
    use, cond, seed = job; kind, kw = uses()[use]; kw = dict(kw); rng = np.random.default_rng(seed + 10 ** 6)
    rv = S.River(depth=cond["depth"], **BED[cond.get("bed", "normal")]); L = .55 if cond.get("fish") == "barbel" else .72
    yaw = rng.normal(0, np.radians(12)); h = cond["h"]
    if kind == "pole":
        r, a = rng.uniform(3, 11.5), np.radians(rng.uniform(-16, 16)); p = (r * np.cos(a), r * np.sin(a), h)
        kw.update(swim=cond.get("swim", 0.), shake=cond.get("shake", 1.), live=cond.get("live", 1.), leaves=cond.get("leaves", 0.)); S.WEAK_DB = cond.get("weak", 0.)
        if "water" in cond: kw["water"] = WATER[cond["water"]]
        rv.surface = cond.get("surface", rv.surface); res, area = T.pole(seed, rv, fish=S.Fish(p, L, yaw), **kw)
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
    "tall": (["mini_tall:plan"], [BASE[1], BASE[3]], 24),                                    # what if the unpublished slice is 40 deg
    "control": (["mini:plan"], [dict(depth=1.8, h=.25, live=0.), dict(depth=1.8, h=.25, live=0., shake=0.)], 24),   # a dead-still fish must not stand out by motion
    "livescope": (["livescope:plan"], [BASE[1], BASE[3], BASE[4]], 16),
    "custom": (["scatter64:plan", "scatter32:plan"], [BASE[1], BASE[3], BASE[4]], 20),
    "water": (["mini:plan"], [dict(BASE[1], water=q) for q in ("calm", "silty", "bubbly", "weir", "swirls", "hot", "bad")]
              + [dict(BASE[1], water=q, live=0.) for q in ("calm", "bad")], 40),
    "waterdepth": (["mini:plan"], [dict(BASE[i], water="calm") for i in (3, 4, 0)] + [dict(BASE[i], water="bubbly") for i in (3, 4)], 32),
    "waterrival": (["livescope:plan", "scatter64:live"], [dict(BASE[1], water=q) for q in ("calm", "bad")], 16),
    "far": (["mini", "livescope", "longflat"], [dict(depth=2., R=r, **f) for r in (10., 20., 35., 48.) for f in (SALMON, SMALL)], 16),
    "farmove": (["mini", "livescope", "longflat"], [dict(depth=2., R=r, **f) for r in (10., 20., 35., 48.) for f in (ASP, DRIFTER)], 16),
    "farnear": (["mini"], [dict(depth=2., R=r, **f) for r in (5., 7.5) for f in (SALMON, SMALL, ASP, DRIFTER)]
                + [dict(depth=2., R=r, bed="uneven", **SALMON) for r in (5., 7.5)], 16),   # a stand lowered near the fish
    "faruneven": (["mini", "livescope"], [dict(depth=2., R=r, bed="uneven", **SALMON) for r in (10., 20., 35., 48.)], 16),
    "cut": (["0.5/3/450/2.2/20", "0.25/3/450/2.2/20", "0.12/3/450/2.2/20", "0.5/3/450/4.4/20", "0.5/10/450/4.4/10", "mini"],
            [dict(depth=2., R=48., shake=.2, head=.85, **f) for f in (dict(SMALL, K=8), DRIFTER)], 16),
    # finalists on rivers never used while tuning: one weakness at a time. fixed: 48 m, 0.03 deg shake, head 1.7 m up in 2 m of water
    "final": (["0.5/3/450/4.4/20", "0.25/3/450/4.4/20", "0.12/3/450/2.2/20"], [dict(FIX, **f) for f in (
        dict(SMALL, K=8), DRIFTER, SALMON, ASP, dict(SMALL, K=8, shake=1.), dict(SMALL, K=8, bed="uneven"), dict(SMALL, K=8, water="bad"),
        dict(SMALL, K=8, R=25.), dict(SMALL, K=8, live=0.), dict(SMALL, K=8, gain=-10))], 16),
    "scatterfar": (["scatter64"], [dict(FIX, gain=20, **f) for f in (dict(SMALL, K=8), DRIFTER, SALMON)], 10),
    "minimal": (["0.25/3/450/4.4/20"], [dict(FIX, **f) for f in (dict(SALMON, bed="uneven"), dict(SALMON, water="bad"), dict(SALMON, live=0.), dict(len=.55, h=.15),
        dict(SMALL, K=8, R=10.), dict(SMALL, K=8, water="bubbly"), dict(SMALL, K=8, water="swirls"), dict(SMALL, K=8, head=.55))], 10),
    "gauge": (["0.25/3/450/4.4/20"], [dict(FIX, **SMALL, K=8, water=w) for w in ("calm", "mid", "flowonly", "warmonly", "swirls")]
              + [dict(FIX, **SMALL, K=8, bed="bright"), dict(FIX, **{**SMALL, "K": 8, "R": 25., "water": "warmonly"}), dict(FIX, **SALMON, water="warmonly")], 10),   # what the river test must tell apart
    "mount": (["0.25/3/450/4.4/20"], [dict(FIX, **{**SMALL, "K": 8, "known": 0, "bank": (1.0, 15.), **f}) for f in (
        dict(shake=.2), dict(shake=1.), dict(shake=3.), dict(shake=7.), dict(shake=1., known=1), dict(shake=3., known=1), dict(shake=.2, head=.75), dict(shake=1., R=25.), dict(shake=3., R=25.))], 10),   # sonar on the bank
    "mount2": (["0.25/3/450/4.4/20"], [dict(FIX, **{**SMALL, "K": 8, "known": 0, "bank": (1.0, 15.), **f}) for f in (
        dict(depth=1.6, head=.81, bank=(.8, 15.)), dict(shake=1., R=35.), dict(shake=3., R=10.), dict(SALMON, shake=1.), dict(SALMON, shake=3.), dict(shake=.5), dict(shake=.2, R=25.), dict(water="sunny"), dict(water="hotedge"))], 10),
    "watch": (["0.25/3/450/4.4/20"], [dict(FIX, **{"known": 0, "bank": (1.0, 15.), **f}) for f in (
        *(dict(SMALL, K=k) for k in (4, 16, 32)), *(dict(DRIFTER, K=k) for k in (4, 8, 16)), dict(SALMON, K=2), dict(SALMON, K=4))], 10),   # how long to look before turning on
    "wider": (["0.25/3/450/2.2/17", "0.25/3/450/1.1/14"], [dict(FIX, **{**f, "K": 8, "known": 0, "bank": (1.0, 15.)}) for f in (SMALL, DRIFTER)], 10),   # 26 and 52 deg fans, same power
    "fixed": ([WIDE], [dict(POLE, **f, R=q) for q in (12., 25., 40., 48.) for f in (SMALL, SALMON, DRIFTER)], 10),
    "fixedshake": ([WIDE], [dict(POLE, **SMALL, R=q, **f) for q in (25., 48.) for f in (dict(shake=3.), dict(shake=7.), dict(shake=1., known=0))], 10),
    "fixedalt": ([HALFW, FULLW], [dict(POLE, **SMALL, R=q) for q in (25., 48.)], 10),
    "fixedslim": ([SLIM], [dict(POLE, **SMALL, R=48., tilt=None, shake=q) for q in (1., 3.)], 10),
    "fixedwater": ([WIDE], [dict(POLE, **SMALL, R=q, **f) for q in (25., 48.) for f in (dict(water="mid"), dict(water="sunny"), dict(bed="uneven"))], 10),
    "compact": ([COMPACT], [dict(POLE, **f, R=q) for q in (12., 25., 48.) for f in (SMALL, SALMON, DRIFTER, ASP)], 10),
    "compactaim": ([COMPACT], [dict(POLE, **f, R=q, aim=18.) for q in (25., 48.) for f in (SMALL, SALMON)], 10),       # fish near the edge of the view
    "compactbad": ([COMPACT], [dict(POLE, **SMALL, R=q, **f) for q in (25., 48.) for f in (dict(shake=3.), dict(shake=7.), dict(water="mid"), dict(water="sunny"), dict(bed="uneven"), dict(water="bad"))], 10),
    "power": ([WIDE, COMPACT, HALFW], [dict(POLE, **f, R=48., gain=g) for g in (0, 10) for f in (DRIFTER, ASP)], 10),       # is a far swimmer lost in noise?
    "compactlong": ([COMPACT], [dict({**POLE, **f}, gain=5) for f in (
        dict(SMALL, R=48.), dict(SMALL, R=48., K=16), dict(DRIFTER, R=25.), dict(ASP, R=25.), dict(DRIFTER, R=12.), dict(SMALL, R=25.))], 10),       # a 3 ms pulse
    "compactsalmon": ([COMPACT], [dict(POLE, **SALMON, R=q, **f) for q in (25., 48.) for f in (dict(shake=3.), dict(water="mid"), dict(bed="uneven"), dict(water="bad"))], 10),
    "scrap": ([COMPACT, WIDE], [dict(POLE, **f, **g) for g in (dict(flaw=(3., 30., .06)), dict(flaw=(6., 60., .12)), dict(gain=-10), dict(pulse=.014)) for f in (dict(SALMON, R=48.), dict(SMALL, R=25.))], 10),       # uneven or dead salvaged elements, quieter ones, a narrower chirp
    "scrapfixed": ([COMPACT, WIDE], [dict(POLE, **f, flaw=(1., 10., .06)) for f in (dict(SALMON, R=48.), dict(SMALL, R=25.))], 10),       # the same after calibration, 1 in 16 still dead
    "compact16": ([COMPACT16], [dict(POLE, **SMALL, R=q) for q in (25., 48.)], 10),
    "readypole": (["mini"], [dict(POLE, **f, R=q) for q in (5., 7.5, 10., 15.) for f in (SALMON, SMALL, ASP)], 10),
    "readyfloat": (["mini"], [dict(POLE, **f, R=q, bank=None, shake=10., move=.05) for q in (5., 10.) for f in (SALMON, SMALL, ASP)], 10),
    "scatterpole": (["scatter64"], [dict(POLE, **SMALL, R=q, gain=20) for q in (12., 25., 48.)], 10),
    "cutstrips": (["0.243/7.8/408/1.071/7"], [dict(POLE, **f, R=q) for q in (25., 48.) for f in (SMALL, SALMON, DRIFTER)], 10),       # large head at the 408 kHz where the cut strips ring
    "customlive": (["scatter64:live"], [BASE[1]], 16),
}

if __name__ == "__main__":
    part = sys.argv[1]; U, conds, n = PARTS[part]; n = int(sys.argv[2]) if len(sys.argv) > 2 else n; t = time.time()
    jobs = [(u, c, 1000 * i + k) for k in range(n) for i, c in enumerate(conds) for u in U]
    Path("out").mkdir(exist_ok=True); F = Path(f"out/{part}.jsonl"); done = set()
    if F.exists():                                       # resume an interrupted run
        L = [l for l in F.read_text().splitlines() if l.endswith("}")]; F.write_text("".join(l + "\n" for l in L))
        done = {(o["use"].removeprefix("far:"), o["seed"]) for o in map(json.loads, L)}
    jobs = [j for j in jobs if (j[0], j[2]) not in done]
    with Pool(int(sys.argv[3]) if len(sys.argv) > 3 else 4) as P, open(F, "a") as f:
        for o in P.imap_unordered(stress if part == "stress" else one, jobs): f.write(json.dumps(o) + "\n"); f.flush()
    print(part, len(jobs), "trials", round(time.time() - t), "s")
