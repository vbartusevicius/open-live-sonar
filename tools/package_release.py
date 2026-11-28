#!/usr/bin/env python3
"""Assemble clean, channel-grouped GitHub Release archives (32ch / 128ch hardware, firmware, app + SHA256SUMS)."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import zipfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PCB_ROOT = ROOT / "build" / "pcb" / "v2-1row-120deg"
MECH_ROOT = ROOT / "build" / "mechanical"
DRAWINGS_ROOT = ROOT / "build" / "drawings" / "v2-1row-120deg"


@dataclass(frozen=True)
class ChannelProfile:
    channels: int
    carrier_board: str
    pzt_drawings: tuple[str, ...]
    pzt_docs: tuple[str, ...]

    @property
    def tag(self) -> str:
        return f"{self.channels}ch"

    @property
    def boards(self) -> tuple[str, ...]:
        return (self.carrier_board, "rx-front-32", "rx-adc-32", "tx-board", "pocket-poe")


PROFILES = (
    ChannelProfile(
        channels=32,
        carrier_board="carrier",
        pzt_drawings=("array-plate-32-rfq.svg", "seal-cross-section.svg", "stake-head.svg"),
        pzt_docs=("docs/rfq-array-plate.md", "docs/acoustic-stack.md", "docs/build-plan-32ch.md"),
    ),
    ChannelProfile(
        channels=128,
        carrier_board="carrier-128",
        pzt_drawings=(
            "array-plate-128-rfq.svg",
            "front-128-layout.svg",
            "seal-cross-section.svg",
            "stake-head.svg",
        ),
        pzt_docs=("docs/rfq-array-plate.md", "docs/acoustic-stack.md", "docs/modular-design.md"),
    ),
)

RELEASE_NOTES = """| File | Use |
| --- | --- |
| `open-live-sonar-32ch-hardware.zip` | **32-ch Stake head + Pocket Pod** manufacturing package: `enclosure/` (printable STLs, CNC STEPs/DXFs, mechanical BOM, drawings), `boards/` (Gerbers, JLCPCB BOM/CPL, LCSC/external BOMs, routed PCBs & views for `carrier`, `rx-front-32`, `rx-adc-32`, `tx-board`, `pocket-poe`), and `pzt/` (32-ch array plate & TX strip RFQ drawings + specs) |
| `open-live-sonar-128ch-hardware.zip` | **128-ch Stake head + Pocket Pod** manufacturing package: `enclosure/` (128-ch + pocket-pod STLs/STEPs/DXFs/BOM), `boards/` (`carrier-128`, `rx-front-32`, `rx-adc-32`, `tx-board`, `pocket-poe`), and `pzt/` (128-ch one-piece array plate & TX strip RFQ drawings + specs) |
| `open-live-sonar-32ch-firmware.zip` | **32-ch ECP5 firmware**: `fls_colorlight_32ch_multiboot.bit` (initial JTAG flash with Golden + Primary slots), `fls_colorlight_32ch.bit` (in-app Wi-Fi OTA update), `.lpf`, timing/utilization report, and signal-flow diagram |
| `open-live-sonar-128ch-firmware.zip` | **128-ch ECP5 firmware**: `fls_colorlight_128ch_multiboot.bit` (initial JTAG flash), `fls_colorlight_128ch.bit` (in-app Wi-Fi OTA update), `.lpf`, timing/utilization report, and signal-flow diagram |
| `open-live-sonar-app.apk` | **Android display app (Capacitor + WebGL2 + C++20 WASM)**: sideloadable APK; auto-adapts to 32-ch and 128-ch Stake heads over `FLS1`, includes TVG/MTI/palettes, ±0.1° IMU level/tilt guidance, head `CONTROL`, and over-Wi-Fi `OTA_CMD` flasher |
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


def build_hardware_zip(profile: ChannelProfile, stl_dir: Path, out_zip: Path) -> None:
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        # Enclosures (head + pocket pod STEP/DXF/BOM/SVGs + tessellated STLs)
        _add_tree(zf, MECH_ROOT / profile.tag, "enclosure/head")
        for stl in (f"shell-{profile.tag}.stl", f"lid-{profile.tag}.stl"):
            _add_file(zf, stl_dir / stl, f"enclosure/head/stl/{stl}")

        _add_tree(zf, MECH_ROOT / "pocket-pod", "enclosure/pocket-pod")
        for stl in ("pocket-pod-shell.stl", "pocket-pod-lid.stl"):
            _add_file(zf, stl_dir / stl, f"enclosure/pocket-pod/stl/{stl}")

        # Boards for this channel configuration
        _add_file(zf, PCB_ROOT / "order_elsewhere.csv", "boards/order_elsewhere.csv")
        for board in profile.boards:
            bdir = PCB_ROOT / board
            _add_file(zf, bdir / f"{board}-routed.kicad_pcb", f"boards/{board}/{board}-routed.kicad_pcb")
            _add_file(zf, bdir / f"{board}_components.csv", f"boards/{board}/{board}_components.csv")
            _add_tree(zf, bdir / "fab", f"boards/{board}/fab")
            vdir = PCB_ROOT / "views" / board
            if vdir.is_dir():
                _add_tree(zf, vdir, f"boards/{board}/views")

        # PZT array plate & TX strip RFQ drawings + specs
        for svg in profile.pzt_drawings:
            _add_file(zf, DRAWINGS_ROOT / svg, f"pzt/{svg}")
        for doc in profile.pzt_docs:
            doc_path = ROOT / doc
            _add_file(zf, doc_path, f"pzt/{doc_path.name}")


def build_firmware_zip(profile: ChannelProfile, fpga_dir: Path, out_zip: Path) -> None:
    ch_dir = fpga_dir / profile.tag if (fpga_dir / profile.tag).is_dir() else fpga_dir
    files = (
        f"fls_colorlight_{profile.tag}_multiboot.bit",
        f"fls_colorlight_{profile.tag}.bit",
        f"fls_colorlight_{profile.tag}.lpf",
        f"fls_colorlight_{profile.tag}_report.json",
    )
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for fname in files:
            _add_file(zf, ch_dir / fname, fname)
        _add_file(zf, DRAWINGS_ROOT / "fpga-signal-flow.svg", "fpga-signal-flow.svg")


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
    ap = argparse.ArgumentParser(description="Package clean channel-grouped Open Live Sonar release assets")
    ap.add_argument("--stl-dir", type=Path, required=True)
    ap.add_argument("--fpga-dir", type=Path, required=True)
    ap.add_argument("--app-apk", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--notes-out", type=Path, default=None)
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    assets: list[Path] = []

    for profile in PROFILES:
        hw_zip = args.out_dir / f"open-live-sonar-{profile.tag}-hardware.zip"
        fw_zip = args.out_dir / f"open-live-sonar-{profile.tag}-firmware.zip"
        build_hardware_zip(profile, args.stl_dir, hw_zip)
        build_firmware_zip(profile, args.fpga_dir, fw_zip)
        assets.extend([hw_zip, fw_zip])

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
