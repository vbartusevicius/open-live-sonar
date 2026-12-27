#!/usr/bin/env python3
"""Build the pocket pod shell and lid (STEP) and the fit-check assembly (STEP).

    docker compose run --rm cad mechanical/scripts/build_enclosure.py
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "mechanical"))

from fls_mech import pocket_pod  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "mechanical")
    a = ap.parse_args()
    for f in pocket_pod.export_pocket_pod(a.out):
        print(f.relative_to(ROOT) if f.is_relative_to(ROOT) else f)


if __name__ == "__main__":
    main()
