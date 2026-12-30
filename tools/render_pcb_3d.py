#!/usr/bin/env python3
"""Render photorealistic KiCad 10 raytraced 3D PCB views into docs/images/pcb/ and studio summary sheets.

    docker compose run --rm -T eda "python3 tools/render_pcb_3d.py"
"""

from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[1]
PCB_ROOT = ROOT / "build" / "pcb" / "mimo-4x64"
OUT_DIR = ROOT / "docs" / "images" / "pcb"

# VRML 2.0 coordinates in KiCad are in inches (1 unit = 2.54 mm).
MM_TO_WRL = 1.0 / 2.54


def _box_wrl(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, rgb: tuple, spec: tuple = (0.3, 0.3, 0.3), shin: float = 0.4) -> str:
    return (
        f"Transform {{ translation {cx*MM_TO_WRL:.5f} {cy*MM_TO_WRL:.5f} {cz*MM_TO_WRL:.5f} "
        f"children [ Shape {{ appearance Appearance {{ material Material {{ "
        f"diffuseColor {rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} "
        f"specularColor {spec[0]:.3f} {spec[1]:.3f} {spec[2]:.3f} shininess {shin:.2f} }} }} "
        f"geometry Box {{ size {sx*MM_TO_WRL:.5f} {sy*MM_TO_WRL:.5f} {sz*MM_TO_WRL:.5f} }} }} ] }}\n"
    )


def _cyl_wrl(cx: float, cy: float, cz: float, r: float, h: float, rgb: tuple, spec: tuple = (0.7, 0.65, 0.4), shin: float = 0.7) -> str:
    # Emit a 12-sided IndexedFaceSet cylinder along Z (supported universally by KiCad's VRML loader)
    n = 12
    z0, z1 = (cz - h / 2) * MM_TO_WRL, (cz + h / 2) * MM_TO_WRL
    rm = r * MM_TO_WRL
    pts = []
    for z in (z0, z1):
        for k in range(n):
            a = 2.0 * math.pi * k / n
            pts.append(f"{cx*MM_TO_WRL + rm*math.cos(a):.5f} {cy*MM_TO_WRL + rm*math.sin(a):.5f} {z:.5f}")
    idx = []
    for k in range(n):
        kn = (k + 1) % n
        idx.append(f"{k},{kn},{n+kn},{n+k},-1")
    idx.append(",".join(str(n + k) for k in range(n)) + ",-1")
    idx.append(",".join(str(k) for k in reversed(range(n))) + ",-1")
    return (
        f"Shape {{ appearance Appearance {{ material Material {{ "
        f"diffuseColor {rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} "
        f"specularColor {spec[0]:.3f} {spec[1]:.3f} {spec[2]:.3f} shininess {shin:.2f} }} }} "
        f"geometry IndexedFaceSet {{ solid FALSE creaseAngle 0.8 "
        f"coord Coordinate {{ point [ {', '.join(pts)} ] }} "
        f"coordIndex [ {' '.join(idx)} ] }} }}\n"
    )


def _build_wrl_for_footprint(kind: str, w: float, h: float) -> str:
    header = "#VRML V2.0 utf8\n"
    silver = (0.78, 0.80, 0.83)
    gold = (0.88, 0.72, 0.24)
    epoxy = (0.11, 0.12, 0.14)
    ferrite = (0.20, 0.21, 0.24)
    ceramic = (0.64, 0.48, 0.28)
    cream = (0.86, 0.84, 0.78)
    plastic = (0.14, 0.15, 0.17)

    w = max(0.6, w)
    h = max(0.5, h)

    if kind in ("pogo", "pogo_edge"):
        return header + _cyl_wrl(0, 0, 1.3, 0.42, 2.6, gold) + _cyl_wrl(0, 0, 2.95, 0.26, 0.7, (0.95, 0.82, 0.35))

    if kind.startswith("r0") or kind.startswith("r1"):
        bh = 0.38 if "0402" in kind else (0.48 if "0603" in kind else 0.58)
        bw, bd = min(w * 0.88, max(0.95, w * 0.72)), min(h * 0.88, max(0.5, h * 0.65))
        cap = max(0.18, bw * 0.22)
        return (
            header
            + _box_wrl(0, 0, bh / 2, bw - cap * 1.4, bd, bh, (0.09, 0.10, 0.12), (0.35, 0.35, 0.35), 0.5)
            + _box_wrl(-bw / 2 + cap / 2, 0, bh / 2, cap, bd * 1.02, bh * 1.03, silver, (0.9, 0.9, 0.9), 0.8)
            + _box_wrl(bw / 2 - cap / 2, 0, bh / 2, cap, bd * 1.02, bh * 1.03, silver, (0.9, 0.9, 0.9), 0.8)
        )

    if kind.startswith("c0") or kind.startswith("c1"):
        bh = 0.45 if "0402" in kind else (0.75 if "0603" in kind else (1.1 if "0805" in kind else 1.8))
        bw, bd = min(w * 0.90, max(1.0, w * 0.74)), min(h * 0.90, max(0.5, h * 0.68))
        cap = max(0.20, bw * 0.22)
        return (
            header
            + _box_wrl(0, 0, bh / 2, bw - cap * 1.3, bd, bh, ceramic, (0.5, 0.45, 0.35), 0.6)
            + _box_wrl(-bw / 2 + cap / 2, 0, bh / 2, cap, bd * 1.02, bh * 1.03, silver, (0.9, 0.9, 0.9), 0.8)
            + _box_wrl(bw / 2 - cap / 2, 0, bh / 2, cap, bd * 1.02, bh * 1.03, silver, (0.9, 0.9, 0.9), 0.8)
        )

    if kind == "ptc_1812":
        return (
            header
            + _box_wrl(0, 0, 0.6, 4.5, 3.2, 1.2, (0.72, 0.56, 0.22))
            + _box_wrl(-2.0, 0, 0.6, 0.7, 3.25, 1.24, silver, (0.9, 0.9, 0.9), 0.8)
            + _box_wrl(2.0, 0, 0.6, 0.7, 3.25, 1.24, silver, (0.9, 0.9, 0.9), 0.8)
        )

    if kind in ("led0805", "rgb_5050"):
        bw, bd, bh = (5.0, 5.0, 1.6) if kind == "rgb_5050" else (2.0, 1.25, 0.8)
        return (
            header
            + _box_wrl(0, 0, bh * 0.45, bw, bd, bh * 0.9, (0.92, 0.92, 0.94))
            + _cyl_wrl(0, 0, bh * 0.88, min(bw, bd) * 0.36, bh * 0.25, (0.98, 0.92, 0.55), (1, 1, 1), 0.9)
        )

    if kind == "tcxo_3225":
        return (
            header
            + _box_wrl(0, 0, 0.22, 3.2, 2.5, 0.44, epoxy)
            + _box_wrl(0, 0, 0.65, 3.0, 2.3, 0.48, (0.82, 0.78, 0.66), (0.95, 0.92, 0.8), 0.85)
        )

    if kind.startswith("ind_") or kind == "xfmr_hv_8" or kind == "eth_xfmr_24":
        bh = 4.2 if "xfmr" in kind else (3.6 if "6x6" in kind else 2.0)
        bw, bd = w * 0.86, h * 0.86
        body_col = (0.16, 0.17, 0.20) if "eth" in kind else ferrite
        return (
            header
            + _box_wrl(0, 0, bh / 2, bw, bd, bh, body_col, (0.35, 0.35, 0.4), 0.35)
            + _cyl_wrl(0, 0, bh + 0.05, min(bw, bd) * 0.32, 0.1, (0.28, 0.30, 0.34), (0.5, 0.5, 0.5), 0.5)
        )

    if kind == "sodimm_200":
        return (
            header
            + _box_wrl(0, 0, 3.6, w * 0.96, min(h * 0.75, 6.2), 7.2, plastic)
            + _box_wrl(-w * 0.48, 0, 4.0, 2.2, 8.5, 8.0, silver, (0.9, 0.9, 0.9), 0.85)
            + _box_wrl(w * 0.48, 0, 4.0, 2.2, 8.5, 8.0, silver, (0.9, 0.9, 0.9), 0.85)
            + _box_wrl(0, 0, 0.25, w * 0.88, 7.6, 0.5, gold, (0.95, 0.85, 0.4), 0.8)
        )

    if kind.startswith("b2b_"):
        bh = 5.5 if "50" in kind else 2.6
        return (
            header
            + _box_wrl(0, 0, bh / 2, w * 0.92, h * 0.82, bh, plastic)
            + _box_wrl(0, 0, bh * 0.88, w * 0.82, h * 0.40, bh * 0.28, gold, (0.95, 0.85, 0.4), 0.8)
        )

    if kind.startswith("jst_"):
        bh = 5.5 if "xh" in kind else (4.8 if "ph" in kind else 2.9)
        return (
            header
            + _box_wrl(0, 0, bh / 2, w * 0.92, h * 0.86, bh, cream, (0.3, 0.3, 0.3), 0.3)
            + _box_wrl(0, 0, bh * 0.6, w * 0.65, h * 0.35, bh * 0.4, silver, (0.85, 0.85, 0.85), 0.8)
        )

    if kind == "hdr_2x4":
        parts = [header, _box_wrl(0, 0, 1.25, w * 0.92, h * 0.92, 2.5, plastic)]
        for ix in range(4):
            for iy in range(2):
                px = (ix - 1.5) * 2.54
                py = (iy - 0.5) * 2.54
                parts.append(_box_wrl(px, py, 4.2, 0.64, 0.64, 6.0, gold, (0.95, 0.85, 0.4), 0.85))
        return "".join(parts)

    if kind == "shld_pad":
        return header + _box_wrl(0, 0, 0.08, w * 0.85, h * 0.85, 0.16, gold, (0.95, 0.85, 0.4), 0.85)

    # Default IC / diode / transistor package (QFN, TQFP, SOIC, TSSOP, SOT, BGA, LGA, SOD, SMB)
    bh = 1.65 if ("sot223" in kind or "smb" in kind) else (1.35 if "soic" in kind else 0.95)
    bw, bd = w * 0.78, h * 0.78
    pin_dot = _cyl_wrl(-bw * 0.32, -bd * 0.32, bh + 0.03, max(0.18, min(bw, bd) * 0.07), 0.06, (0.85, 0.85, 0.88), (0.5, 0.5, 0.5), 0.3)
    leads = _box_wrl(0, 0, 0.14, w * 0.94, h * 0.74, 0.22, silver, (0.9, 0.9, 0.9), 0.85)
    if "qfp" in kind:
        leads += _box_wrl(0, 0, 0.14, w * 0.74, h * 0.94, 0.22, silver, (0.9, 0.9, 0.9), 0.85)
    return header + leads + _box_wrl(0, 0, bh / 2 + 0.08, bw, bd, bh, epoxy, (0.28, 0.28, 0.30), 0.35) + pin_dot


def _populate_models(board, wrl_dir: Path) -> None:
    cache: dict[tuple[str, int, int], Path] = {}
    for fp in board.GetFootprints():
        kind = str(fp.GetFPID().GetLibItemName())
        # Measure footprint pad bounding box in local (unrotated) frame
        rot_deg = fp.GetOrientationDegrees()
        fp.SetOrientationDegrees(0.0)
        bb = fp.GetBoundingBox(False, False)
        w = pcbnew.ToMM(bb.GetWidth())
        h = pcbnew.ToMM(bb.GetHeight())
        fp.SetOrientationDegrees(rot_deg)

        key = (kind, int(round(w * 10)), int(round(h * 10)))
        if key not in cache:
            wrl = wrl_dir / f"{kind}_{key[1]}x{key[2]}.wrl"
            wrl.write_text(_build_wrl_for_footprint(kind, w, h), encoding="utf-8")
            cache[key] = wrl

        fp.Models().clear()
        m = pcbnew.FP_3DMODEL()
        m.m_Filename = str(cache[key])
        fp.Models().push_back(m)


def _render(pcb_file: Path, out_png: Path, side: str, width: int, height: int) -> None:
    cmd = [
        "kicad-cli", "pcb", "render",
        "--side", side,
        "--width", str(width),
        "--height", str(height),
        "--quality", "high",
        "--perspective",
        "--background", "transparent",
        "--zoom", "0.92",
        "--light-top", "0.80",
        "--light-bottom", "0.80",
        "--light-side", "0.45",
        "--light-camera", "0.40",
        "--light-side-elevation", "55",
        "-o", str(out_png),
        str(pcb_file),
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        wrl_dir = Path(td)
        for routed in sorted(PCB_ROOT.glob("pocket-poe/*-routed.kicad_pcb")):
            name = routed.stem.replace("-routed", "")
            board = pcbnew.LoadBoard(str(routed))
            pcbnew.ZONE_FILLER(board).Fill(board.Zones())
            _populate_models(board, wrl_dir)
            tmp_pcb = routed.parent / f"{name}-render3d.kicad_pcb"
            board.Save(str(tmp_pcb))
            try:
                _render(tmp_pcb, OUT_DIR / f"{name}-top.png", "top", 1600, 1200)
                _render(tmp_pcb, OUT_DIR / f"{name}-bottom.png", "bottom", 1600, 1200)
                print(f"Rendered {name} (straight-on top + bottom raytraced 3D)", flush=True)
            finally:
                tmp_pcb.unlink(missing_ok=True)
                for ext in (".kicad_pro", ".kicad_prl"):
                    tmp_pcb.with_suffix(ext).unlink(missing_ok=True)


if __name__ == "__main__":
    main()
