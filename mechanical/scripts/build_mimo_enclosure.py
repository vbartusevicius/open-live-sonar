#!/usr/bin/env python3
"""Build 4x64 Corner-Symmetric FDM-MIMO Hybrid Enclosure STEP parts, SVG preview & BOM.

    docker compose run --rm -T cad "python3 mechanical/scripts/build_mimo_enclosure.py"
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "mechanical"))

from fls_mech.mimo_4x64 import export_mimo_4x64  # noqa: E402


def main() -> None:
    files = export_mimo_4x64(ROOT / "build" / "mechanical")
    for f in files:
        print(f.relative_to(ROOT))


if __name__ == "__main__":
    main()
