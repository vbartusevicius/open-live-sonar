"""Detection tables from out/*.jsonl at a fixed false-mark rate (default one per 50 m2 of river bed)."""
import glob, json, sys
from collections import defaultdict
import numpy as np

RATE = float(sys.argv[1]) if len(sys.argv) > 1 else 1 / 50.


def table(files=None, rate=RATE):
    G = defaultdict(list)
    for fn in files or sorted(glob.glob("out/*.jsonl")):
        for l in open(fn):
            o = json.loads(l); G[(o["use"], o["depth"], o["h"], o.get("bed", "normal"), o.get("fish", "salmon"), o.get("swim", 0), o.get("shake", 1), " ".join(f"{k}={o[k]}" for k in ("R", "len", "K", "live", "leaves", "surface", "weak", "water") if k in o))].append(o)
    rows = []
    for key, v in G.items():
        area = sum(o["area"] for o in v)
        for s in v[0]["hit"]:
            fa = np.sort([q for o in v for q in o["false"][s]])[::-1]; k = int(area * rate); thr = fa[k] if k < len(fa) else -50
            hit = np.array([o["hit"][s] > thr for o in v]); p = hit.mean(); se = np.sqrt(max(p * (1 - p), .01) / len(v))
            far = np.array([np.hypot(*o["pos"][:2]) > 7.5 for o in v])
            rows.append((key, s, p, se, len(v), hit[~far].mean() if (~far).any() else np.nan, hit[far].mean() if far.any() else np.nan))
    return rows


def far(rate=RATE):
    """Fish by distance. Resting fish: flicker score where recorded, else motion. Swimming fish: track score."""
    G = defaultdict(list)
    for fn in [f for p in ("far*", "cut", "final", "minimal", "scatterfar") for f in glob.glob(f"out/{p}.jsonl")]:
        for l in open(fn):
            o = json.loads(l); x = " ".join(f"{k}={o[k]}" for k in ("shake", "head", "gain", "live", "water") if k in o)
            G[("new rivers" if o.get("fresh") else "", o["use"][4:], x, o["len"], o.get("swim", 0), o.get("bed", "normal"), o["R"])].append(o)
    for k, v in sorted(G.items()):
        s = "track" if k[4] else "flicker" if all("flicker" in o["hit"] for o in v) else "motion"
        fa = np.sort([q for o in v for q in o["false"][s]])[::-1]; t = fa[min(len(fa) - 1, int(sum(o["area"] for o in v) * rate))]
        print(f"{k[1]:20s}{k[6]:5.1f} m {100 * k[3]:3.0f} cm swims {k[4]:3.1f} {k[5]:7s}| {s:8s}{100 * np.mean([o['hit'][s] > t for o in v]):4.0f} %  n {len(v):3d}  {k[2]} {k[0]}")


if __name__ == "__main__":
    if glob.glob("out/far*.jsonl"): far(); print()
    print(f"{'use':20s}depth  h   bed    fish   swim shake | score         found   +/-   n   <7.5m >7.5m")
    for (u, d, h, b, f, sw, sh, x), s, p, se, n, a, c in sorted(table(), key=lambda r: (r[0][0], r[1], r[0][1:])):
        print(f"{u:20s}{d:4.1f} {h:4.2f} {b:7s}{f:7s}{sw:4.1f} {sh:4.0f} | {s:14s}{100*p:4.0f} % {100*se:3.0f}  {n:4d}  {100*a:4.0f}  {100*c:4.0f}  {x}")
