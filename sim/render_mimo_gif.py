#!/usr/bin/env python3
"""Render docs/images/app-live-sim.gif showing the 4x64 Wideband FDM-MIMO live sonar UI.

Uses the Neris shallow-river scene (sim/fls_sim/river_scene.py) with exact 4x64 FDM-MIMO
point-spread physics (0.70 deg azimuth, 0.75 cm range detail, 4 C absorption, post-MTI
B_y = 80 mm 3-D depth readout + side-profile water-column inset + unwrapped velocity).

Run inside fls-pcb or fls-cad container (provides numpy + Pillow):
    docker run --rm -v "$PWD:/work" -w /work --entrypoint python3 fls-pcb:kicad-10.0 sim/render_mimo_gif.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "sim"), str(ROOT)]

from fls_sim.acoustics import fresh_absorption_db_per_m, sound_speed_mps
from fls_sim.domain import WaterEnv
from fls_sim.river_scene import build_neris_river_targets

W, H = 920, 520
MAX_RANGE_M = 20.0
MAX_ANGLE_DEG = 60.0
ORIGIN_X = W // 2
ORIGIN_Y = H - 72
FAN_R_PX = 398


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _amber_lut() -> np.ndarray:
    """Amber-Gold live sonar palette matching app/src/dsp (black -> deep orange -> gold -> white)."""
    x = np.linspace(0.0, 1.0, 256)
    r = np.clip(np.interp(x, [0.0, 0.14, 0.45, 0.78, 1.0], [5, 42, 198, 255, 255]), 0, 255)
    g = np.clip(np.interp(x, [0.0, 0.18, 0.50, 0.82, 1.0], [7, 14, 78, 192, 248]), 0, 255)
    b = np.clip(np.interp(x, [0.0, 0.25, 0.65, 0.88, 1.0], [11, 6, 12, 58, 215]), 0, 255)
    return np.stack([r, g, b], axis=1).astype(np.uint8)


def _polar_to_px(r_m: float, az_deg: float) -> tuple[float, float]:
    rad = math.radians(az_deg)
    pix = (r_m / MAX_RANGE_M) * FAN_R_PX
    return ORIGIN_X + pix * math.sin(rad), ORIGIN_Y - pix * math.cos(rad)


def _depth_color(z_m: float) -> tuple[int, int, int]:
    """3-D depth color scale: shallow surface (cyan) -> mid-water (emerald/teal) -> bottom (gold)."""
    if z_m < 0.45:
        return (72, 215, 255)   # Surface layer (Asp)
    if z_m < 0.95:
        return (78, 242, 168)   # Mid-water layer (Salmon / Lure)
    return (255, 186, 74)       # Near-bottom (Barbel / Boulders)


def _build_polar_grid() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    yy, xx = np.mgrid[0:H, 0:W]
    dx = xx - ORIGIN_X
    dy = ORIGIN_Y - yy
    r_m = np.hypot(dx, dy) * (MAX_RANGE_M / FAN_R_PX)
    az_deg = np.degrees(np.arctan2(dx, np.maximum(dy, 1e-6)))
    mask = (dy >= 0) & (r_m >= 0.4) & (r_m <= MAX_RANGE_M) & (np.abs(az_deg) <= MAX_ANGLE_DEG)
    return r_m, az_deg, mask


def render_frame(
    frame_idx: int,
    r_grid: np.ndarray,
    az_grid: np.ndarray,
    fan_mask: np.ndarray,
    bg_texture: np.ndarray,
    lut: np.ndarray,
    water: WaterEnv,
    fonts: dict,
) -> Image.Image:
    # 4x64 Wideband FDM-MIMO PSF: 0.70 deg azimuth x 0.75 cm range (razor-sharp crisp returns!)
    alpha = fresh_absorption_db_per_m(597_500.0, water.temperature_c)

    # Coherent static riverbed texture + subtle outer range noise
    field = bg_texture.copy()

    # Moving-target overlay layer (separate crisp cyan/emerald glow for MTI+3D highlights)
    mti_glow = np.zeros((H, W, 3), dtype=np.float32)
    targets = build_neris_river_targets(frame_idx * 2, water)

    # Track centroids for salmon, asp, lure for crisp 3-D depth + unwrapped velocity callouts
    tracked: dict[str, tuple[float, float, float, float]] = {}

    for t in targets:
        z_t = 0.28 if t.name.startswith("asp") else t.depth_m
        tl_rem = 0.15 * alpha * t.range_m
        amp = float(np.clip(10.0 ** ((t.ts_db + 47.0 - tl_rem) / 22.0), 0.05, 1.35))
        sig_az = 0.40 if (t.name.startswith("salmon") or t.name.startswith("asp")) else 0.34
        sig_r = 0.075 if t.name == "lure" else 0.095
        if t.name.startswith("bar_"):
            # Broken natural stony riverbed contour (not a synthetic solid arc)
            bar_idx = int(t.name.split("_")[1])
            patch = 0.5 + 0.5 * math.sin(bar_idx * 0.9) * math.cos(bar_idx * 0.37)
            sig_az, sig_r, amp = 0.85, 0.24, amp * 0.14 * patch
        elif t.name.startswith(("trunk", "limb")):
            amp *= 0.85

        px, py = _polar_to_px(t.range_m, t.bearing_deg)
        rad_px = int(max(12, min(42, (t.range_m / MAX_RANGE_M) * 32 + 10)))
        x0, x1 = max(0, int(px) - rad_px), min(W, int(px) + rad_px + 1)
        y0, y1 = max(0, int(py) - rad_px), min(H, int(py) + rad_px + 1)
        if x0 >= x1 or y0 >= y1:
            continue

        dr = r_grid[y0:y1, x0:x1] - t.range_m
        da = az_grid[y0:y1, x0:x1] - t.bearing_deg
        blob = amp * np.exp(-0.5 * ((dr / sig_r) ** 2 + (da / sig_az) ** 2))
        m_sub = fan_mask[y0:y1, x0:x1]
        field[y0:y1, x0:x1] += np.where(m_sub, blob, 0.0)

        if t.name.startswith(("salmon_", "asp_")) or t.name == "lure":
            col = np.array(_depth_color(z_t), dtype=np.float32) / 255.0
            for c_i in range(3):
                mti_glow[y0:y1, x0:x1, c_i] += np.where(m_sub, blob * 0.42 * col[c_i], 0.0)
            if t.name in ("salmon_2", "asp_2", "lure"):
                key = "salmon" if t.name == "salmon_2" else ("asp" if t.name == "asp_2" else "lure")
                tracked[key] = (t.range_m, t.bearing_deg, z_t, t.radial_vel_mps)

    # Log-like display compression into Amber-Gold palette
    norm = np.clip(np.log1p(field * 4.2) / math.log(5.5), 0.0, 1.0)
    idx = (norm * 255.0).astype(np.uint8)
    rgb = lut[idx].astype(np.float32)
    # Blend depth-coded MTI tint smoothly on moving fish/lure
    rgb = np.clip(rgb + mti_glow * 145.0, 0, 255).astype(np.uint8)
    rgb[~fan_mask] = (6, 8, 12)

    img = Image.fromarray(rgb, mode="RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    # Polar fan rings & angle spokes (matching app-live-128ch.png)
    grid_col = (145, 160, 175, 72)
    for r_ring in (5, 10, 15, 20):
        rr = (r_ring / MAX_RANGE_M) * FAN_R_PX
        bbox = [ORIGIN_X - rr, ORIGIN_Y - rr, ORIGIN_X + rr, ORIGIN_Y + rr]
        draw.arc(bbox, start=270 - MAX_ANGLE_DEG, end=270 + MAX_ANGLE_DEG, fill=grid_col, width=1)
        lx, ly = _polar_to_px(r_ring, MAX_ANGLE_DEG)
        draw.text((lx + 6, ly + 2), f"{r_ring}m", fill=(180, 192, 205, 185), font=fonts["xs"])

    for ang in (-60, -30, 0, 30, 60):
        ex, ey = _polar_to_px(MAX_RANGE_M, ang)
        draw.line([(ORIGIN_X, ORIGIN_Y), (ex, ey)], fill=grid_col, width=1)
        tx, ty = _polar_to_px(MAX_RANGE_M + 1.05, ang)
        lbl = f"{ang:+d}°" if ang != 0 else "0°"
        draw.text((tx - 12, ty - 6), lbl, fill=(180, 192, 205, 190), font=fonts["xs"])

    # Transducer icon at origin (stake at riverbank, looking out across river)
    draw.rounded_rectangle([ORIGIN_X - 8, ORIGIN_Y - 3, ORIGIN_X + 8, ORIGIN_Y + 5], radius=3,
                           fill=(32, 40, 48, 255), outline=(145, 165, 185, 200), width=1)

    # Top-left HUD (matching app-live-128ch.png layout, zero clutter over fish)
    c4 = sound_speed_mps(water)
    draw.text((16, 12), "20 m", fill=(242, 246, 250, 255), font=fonts["xl"])
    draw.text((16, 40), f"PERSPECTIVE (Top-Down) · 4.0°C (c={c4:.0f}m/s)",
              fill=(182, 196, 212, 235), font=fonts["sm"])
    draw.text((16, 57), "4×64 MIMO (128v · 0.70° · 0.7cm) · 3-D Depth & Unwrapped Vel",
              fill=(105, 225, 200, 220), font=fonts["xs"])

    # Top-right: 3-D Water-Column Side Profile Inset (0..1.5 m depth vs 0..20 m range)
    ix0, iy0, iw, ih = W - 208, 14, 192, 92
    draw.rounded_rectangle([ix0, iy0, ix0 + iw, iy0 + ih], radius=8,
                           fill=(12, 18, 26, 215), outline=(90, 115, 140, 150), width=1)
    draw.text((ix0 + 8, iy0 + 5), "3-D DEPTH PROFILE (0-1.5m)", fill=(185, 202, 220, 235), font=fonts["xs"])
    px0, py0, pw, ph = ix0 + 10, iy0 + 22, iw - 20, ih - 32
    # Water surface & stony bed lines + 2.8 deg slab shading
    draw.line([(px0, py0), (px0 + pw, py0)], fill=(80, 180, 255, 150), width=1)
    draw.line([(px0, py0 + ph), (px0 + pw, py0 + ph)], fill=(190, 145, 85, 175), width=2)
    mid_y = py0 + ph * (water.head_depth_m / water.depth_m)
    slab_dy = ph * (20.0 * math.tan(math.radians(1.4)) / water.depth_m)
    draw.polygon([(px0, mid_y), (px0 + pw, max(py0, mid_y - slab_dy)), (px0 + pw, min(py0 + ph, mid_y + slab_dy))],
                 fill=(70, 185, 165, 34))
    # Plot boulders at bottom + live moving fish/lure at their true 3-D depths!
    for br in (6.5, 9.4, 13.4):
        bx = px0 + (br / MAX_RANGE_M) * pw
        draw.ellipse([bx - 3, py0 + ph - 6, bx + 3, py0 + ph - 1], fill=(210, 145, 70, 200))
    for key, (r_m, _, z_m, _) in tracked.items():
        tx = px0 + (r_m / MAX_RANGE_M) * pw
        ty = py0 + (z_m / water.depth_m) * ph
        col = _depth_color(z_m)
        draw.ellipse([tx - 3.5, ty - 3.5, tx + 3.5, ty + 3.5], fill=(*col, 255), outline=(255, 255, 255, 220))
    draw.text((px0, py0 + ph + 2), "0m", fill=(140, 155, 170, 200), font=fonts["xs"])
    draw.text((px0 + pw - 22, py0 + ph + 2), "20m", fill=(140, 155, 170, 200), font=fonts["xs"])

    # Right-edge intensity/depth scale bar
    bx = W - 16
    for j in range(130):
        c_row = tuple(int(v) for v in lut[int(255 * (1.0 - j / 129.0))])
        draw.line([(bx, 225 + j), (bx + 5, 225 + j)], fill=c_row)

    # Bottom quick-control dock (matching app-live-128ch.png)
    dock_x0, dock_y0, dock_x1, dock_y1 = 190, H - 46, W - 190, H - 12
    draw.rounded_rectangle([dock_x0, dock_y0, dock_x1, dock_y1], radius=8,
                           fill=(18, 22, 28, 235), outline=(72, 84, 98, 160), width=1)
    pills = [("-  20 m  +", False), ("-  0 dB  +", False), ("3-D DEPTH", True),
             ("MTI+VEL", True), ("Pause", False), ("Rec", False), ("Tune", False)]
    cx = dock_x0 + 10
    for lbl, active in pills:
        pw_btn = max(50, int(len(lbl) * 6.8 + 18))
        bg = (22, 72, 68, 240) if active else (30, 36, 44, 235)
        ol = (78, 242, 168, 190) if active else (65, 76, 88, 140)
        fg = (120, 255, 200, 255) if active else (222, 228, 236, 240)
        draw.rounded_rectangle([cx, dock_y0 + 6, cx + pw_btn, dock_y1 - 6], radius=5, fill=bg, outline=ol, width=1)
        draw.text((cx + 8, dock_y0 + 10), lbl, fill=fg, font=fonts["xs"])
        cx += pw_btn + 6

    return img


def main() -> None:
    water = WaterEnv(temperature_c=4.0, salinity_psu=0.0, depth_m=1.5, head_depth_m=0.75)
    r_grid, az_grid, fan_mask = _build_polar_grid()
    lut = _amber_lut()
    fonts = {
        "xl": _load_font(24, bold=True),
        "sm": _load_font(12, bold=False),
        "xs": _load_font(10, bold=False),
    }

    # Static riverbed texture (coherent across frames -> realistic sonar + compact GIF compression)
    rng0 = np.random.default_rng(2026)
    bg_texture = np.zeros((H, W), dtype=np.float32)
    speckle = rng0.rayleigh(0.014, size=(H, W)).astype(np.float32)
    ripples = 0.032 * np.exp(-0.5 * ((r_grid - 17.5) / 2.2) ** 2) * (0.5 + 0.5 * np.sin(az_grid * 0.45 + r_grid * 1.4))
    bg_texture[fan_mask] = speckle[fan_mask] + ripples[fan_mask]

    frames: list[Image.Image] = []
    n_frames = 30
    for i in range(n_frames):
        frames.append(render_frame(i, r_grid, az_grid, fan_mask, bg_texture, lut, water, fonts))

    out_gif = ROOT / "docs" / "images" / "app-live-sim.gif"
    out_preview = ROOT / "build" / "app-live-mimo-preview.png"
    out_preview.parent.mkdir(parents=True, exist_ok=True)
    frames[8].save(out_preview)

    # Quantize against one shared 128-color palette for fast crisp GitHub rendering
    pal = frames[8].convert("P", palette=Image.Palette.ADAPTIVE, colors=128)
    q_frames = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q_frames[0].save(
        out_gif,
        save_all=True,
        append_images=q_frames[1:],
        duration=100,
        loop=0,
        optimize=True,
    )
    print(f"Wrote {out_gif.relative_to(ROOT)} ({out_gif.stat().st_size / 1024:.0f} KB, {n_frames} frames, {W}x{H})")


if __name__ == "__main__":
    main()
