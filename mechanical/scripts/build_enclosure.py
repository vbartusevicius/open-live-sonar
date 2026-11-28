#!/usr/bin/env python3
"""Build the stake-head shell and lid (STEP), the fit-check assemblies (STEP) and SVG previews.

    docker compose run --rm cad mechanical/scripts/build_enclosure.py                 # 32 and 128 ch
    docker compose run --rm cad mechanical/scripts/build_enclosure.py --channels 32 --no-render
    docker compose run --rm cad mechanical/scripts/build_enclosure.py --report        # budget tables (markdown)
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "mechanical"))

from fls_mech import assembly, pocket_pod, report  # noqa: E402
from fls_mech.params import PROCESS, for_channels  # noqa: E402


def params(n: int, process):
    return for_channels(n, frame_process=process) if process else for_channels(n)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--channels", type=int, choices=(32, 128), action="append")
    ap.add_argument("--frame-process", choices=sorted(PROCESS), help="default: PETG (32 ch), PETG-CF (128 ch)")
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "mechanical")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--report", action="store_true", help="print the budget tables and exit")
    a = ap.parse_args()
    sizes = a.channels or [32, 128]
    if a.report:
        print(report.markdown([params(n, a.frame_process) for n in sizes]))
        return
    for n in sizes:
        p = params(n, a.frame_process)
        parts = assembly.build(p)
        files = assembly.export(p, parts, a.out)
        if not a.no_render:
            from fls_mech.render import render_all
            files += render_all(p, parts, a.out / f"{n}ch", slot=0 if n == 32 else 1)
        for f in files:
            print(f.relative_to(ROOT) if f.is_relative_to(ROOT) else f)
    for f in pocket_pod.export_pocket_pod(a.out):
        print(f.relative_to(ROOT) if f.is_relative_to(ROOT) else f)
    drawings()


def drawings() -> None:
    """The 2D drawings read the same parameters: regenerate them with every CAD build so they never drift."""
    import subprocess
    for script in ("stake_head.py", "array_plate.py", "array_plate_128.py", "front_128.py", "seal_section.py"):
        out = subprocess.run([sys.executable, script], cwd=ROOT / "tools" / "drawings", check=True,
                             capture_output=True, text=True).stdout.strip()
        print(Path(out).relative_to(ROOT) if out.startswith(str(ROOT)) else out)


if __name__ == "__main__":
    main()
