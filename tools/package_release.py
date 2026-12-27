#!/usr/bin/env python3
"""Assemble clean GitHub Release archives (4x64 MIMO firmware, pocket pod, app + SHA256SUMS).

The legacy 32ch/128ch stake-head hardware + firmware zips were removed with the archived stake head
(ADR-0041). The 4x64 MIMO boards are pre-prototype and are NOT shipped as orderable fab packages;
only the ECP5 firmware bitstreams, the pocket pod enclosure STLs/STEPs, the pocket-poe fab, and the
Android app are released.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PCB_ROOT = ROOT / "build" / "pcb" / "mimo-4x64"
MECH_ROOT = ROOT / "build" / "mechanical"
DRAWINGS_ROOT = ROOT / "build" / "drawings" / "fpga"

RELEASE_NOTES = """| File | Use |
| --- | --- |
| `open-live-sonar-mimo-4x64-firmware.zip` | **4x64 MIMO ECP5 firmware**: `fls_mimo_capture_4x64.bit` (SRAM + SPI-flash image), `fls_mimo_smoke.bit` (smoke test), `.lpf`, timing/utilization reports, and signal-flow diagram |
| `open-live-sonar-pocket-pod.zip` | **Pocket Pod** manufacturing package: `enclosure/` (printable STLs, committed STEP/DXF, O-ring spec) and `boards/pocket-poe/` (Gerbers, JLCPCB BOM/CPL, LCSC/external BOMs, routed PCB & views) |
| `open-live-sonar-app.apk` | **Android display app (Capacitor + WebGL2 + C++20 WASM)**: sideloadable APK; reads 32/128-ch `FLS1` streams (4x64 support not written yet), includes TVG/MTI/palettes, ±0.1° IMU level/tilt guidance, head `CONTROL`, and over-Wi-Fi `OTA_CMD` flasher |
| `SHA256SUMS.txt` | SHA-256 checksums of the files above |
"""


def _add_file(zf: zipfile.ZipFile, src: Path, arcname: str) -> None:
    if not src.is_file():
        raise FileNotFoundError(f"Required release input missing: {src}")
    zf.write(src, arcname)


def _add_tree(zf: zipfile.ZipFile, src_dir: Path, prefix: str) -> None:
    if not src_dir.is_dir():
        raise FileNotFoundError(f"Required release directory missing: {src_dir}")
    for path in sorted(src_dir.rglob("*")):
        if path.is_file():
            rel = path.relative_to(src_dir).as_posix()
            zf.write(path, f"{prefix}/{rel}")


def build_firmware_zip(fpga_dir: Path, out_zip: Path) -> None:
    """4x64 MIMO ECP5 bitstreams + LPF + reports + signal-flow diagram."""
    mimo_dir = fpga_dir / "mimo-4x64"
    if not mimo_dir.is_dir():
        raise FileNotFoundError(f"4x64 MIMO firmware directory missing: {mimo_dir}")
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for top in ("fls_mimo_capture_4x64", "fls_mimo_smoke"):
            tdir = mimo_dir / top
            if not (tdir / f"{top}.bit").is_file():
                raise FileNotFoundError(f"4x64 MIMO bitstream missing: {tdir / top}.bit")
            _add_tree(zf, tdir, top)
        signal_flow = DRAWINGS_ROOT / "fpga-signal-flow.svg"
        if signal_flow.is_file():
            _add_file(zf, signal_flow, "fpga-signal-flow.svg")


def build_pocket_pod_zip(stl_dir: Path, out_zip: Path) -> None:
    """Pocket pod enclosure STLs/STEPs + pocket-poe fab package."""
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        _add_tree(zf, MECH_ROOT / "pocket-pod", "enclosure/pocket-pod")
        for stl in ("pocket-pod-shell.stl", "pocket-pod-lid.stl"):
            _add_file(zf, stl_dir / stl, f"enclosure/pocket-pod/stl/{stl}")

        board = "pocket-poe"
        bdir = PCB_ROOT / board
        if bdir.is_dir():
            _add_file(zf, bdir / "order_elsewhere.csv", "boards/order_elsewhere.csv")
            _add_file(zf, bdir / f"{board}-routed.kicad_pcb", f"boards/{board}/{board}-routed.kicad_pcb")
            comp = bdir / f"{board}_components.csv"
            if comp.is_file():
                _add_file(zf, comp, f"boards/{board}/{board}_components.csv")
            _add_tree(zf, bdir / "fab", f"boards/{board}/fab")
            vdir = PCB_ROOT / "views" / board
            if vdir.is_dir():
                _add_tree(zf, vdir, f"boards/{board}/views")


def copy_app_apk(app_apk: Path, out_apk: Path) -> None:
    if not app_apk.is_file():
        raise FileNotFoundError(f"Android APK missing: {app_apk}")
    shutil.copy2(app_apk, out_apk)


def write_sha256sums(out_dir: Path, files: list[Path]) -> Path:
    lines = []
    for path in sorted(files, key=lambda p: p.name):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {path.name}")
    sums = out_dir / "SHA256SUMS.txt"
    sums.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return sums


def main() -> int:
    ap = argparse.ArgumentParser(description="Package clean Open Live Sonar release assets")
    ap.add_argument("--stl-dir", type=Path, required=True)
    ap.add_argument("--fpga-dir", type=Path, required=True)
    ap.add_argument("--app-apk", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--notes-out", type=Path, default=None)
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    assets: list[Path] = []

    fw_zip = args.out_dir / "open-live-sonar-mimo-4x64-firmware.zip"
    build_firmware_zip(args.fpga_dir, fw_zip)
    assets.append(fw_zip)

    pod_zip = args.out_dir / "open-live-sonar-pocket-pod.zip"
    build_pocket_pod_zip(args.stl_dir, pod_zip)
    assets.append(pod_zip)

    out_apk = args.out_dir / "open-live-sonar-app.apk"
    copy_app_apk(args.app_apk, out_apk)
    assets.append(out_apk)

    write_sha256sums(args.out_dir, assets)
    if args.notes_out is not None:
        args.notes_out.parent.mkdir(parents=True, exist_ok=True)
        args.notes_out.write_text(RELEASE_NOTES, encoding="utf-8")

    for path in sorted(args.out_dir.iterdir()):
        print(f"{path.name:40s} {path.stat().st_size:>10d} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
