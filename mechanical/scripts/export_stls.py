#!/usr/bin/env python3
"""Read-only STEP -> STL tessellation exporter for 3D-printable ASA/ASA-CF enclosures (release packaging)."""

from __future__ import annotations

import argparse
from pathlib import Path

import cadquery as cq

ROOT = Path(__file__).resolve().parents[2]
MECH = ROOT / "build" / "mechanical"

PRINTABLE_STEPS = (
    ("32ch/shell-32ch.step", "shell-32ch.stl"),
    ("32ch/lid-32ch.step", "lid-32ch.stl"),
    ("128ch/shell-128ch.step", "shell-128ch.stl"),
    ("128ch/lid-128ch.step", "lid-128ch.stl"),
    ("pocket-pod/pocket-pod-shell.step", "pocket-pod-shell.stl"),
    ("pocket-pod/pocket-pod-lid.step", "pocket-pod-lid.stl"),
)


def main() -> None:
    ap = argparse.ArgumentParser(description="Tessellate committed printable STEP enclosures to STL")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for rel_step, stl_name in PRINTABLE_STEPS:
        src = MECH / rel_step
        shape = cq.importers.importStep(str(src))
        dst = args.out / stl_name
        cq.exporters.export(shape, str(dst), tolerance=0.05, angularTolerance=0.1)
        print(f"{stl_name}: {dst.stat().st_size} bytes")


if __name__ == "__main__":
    main()
