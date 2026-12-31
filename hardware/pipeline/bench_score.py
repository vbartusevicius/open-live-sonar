#!/usr/bin/env python3
"""Score the route_bench.py results with KiCad's DRC (eda image) and print a ranking table.

    docker compose run --rm -T eda "python3 hardware/pipeline/bench_score.py mimo-rx-32"
Best = fewest unrouted connections (board connectivity; the DRC list caps at 499), then fewest real violations (lib_footprint_issues excluded: generated footprints).
"""

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pcbnew

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fls_pcb import ses as ses_io  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
IGNORED = {"lib_footprint_issues", "lib_footprint_mismatch"}


def score(routed: Path) -> dict:
    b = pcbnew.LoadBoard(str(routed))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())                 # plane pads count as connected only through filled zones
    b.Save(str(routed))
    del b
    rep = routed.with_suffix(".drc.json")
    subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "-o", str(rep), str(routed)],
                   check=True, capture_output=True)
    d = json.loads(rep.read_text())
    kinds = Counter(v["type"] for v in d["violations"] if v["type"] not in IGNORED and v.get("severity") == "error")
    b = pcbnew.LoadBoard(str(routed))
    b.BuildConnectivity()
    conn = b.GetConnectivity()
    vias = sum(1 for t in b.GetTracks() if t.GetClass() == "PCB_VIA")
    res = {"unrouted": conn.GetUnconnectedCount(False), "violations": sum(kinds.values()),
           "tracks": len(b.GetTracks()) - vias, "vias": vias, "kinds": dict(kinds.most_common(4))}
    del b
    return res


def main() -> None:
    board = sys.argv[1]
    pcb = ROOT / "build" / "pcb" / "mimo-4x64" / board
    bench = pcb / "bench"
    rows = {"(unrouted baseline)": score(pcb / f"{board}.kicad_pcb")}
    for res in sorted(bench.glob(f"{board}-*.ses")) + sorted(bench.glob(f"{board}-*.kicad_pcb")):
        name = res.stem.removeprefix(f"{board}-")
        if name.endswith("-routed"):
            continue
        routed = bench / f"{board}-{name}-routed.kicad_pcb"
        try:
            if res.suffix == ".ses":
                b = pcbnew.LoadBoard(str(pcb / f"{board}.kicad_pcb"))
                ses_io.load(b, str(res))
                b.Save(str(routed))
            else:
                routed.write_bytes(res.read_bytes())
            rows[name] = score(routed)
        except Exception as e:  # one broken result must not hide the others
            rows[name] = {"error": f"{type(e).__name__}: {e}"[:120]}
    ok = {k: v for k, v in rows.items() if "error" not in v}
    for name, r in sorted(ok.items(), key=lambda kv: (kv[1]["unrouted"], kv[1]["violations"])) + \
            [kv for kv in rows.items() if "error" in kv[1]]:
        print(f"{name:18s} {r}")
    (bench / f"{board}-score.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
