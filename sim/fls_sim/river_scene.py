"""Realistic multi-scatterer Neris shallow-river acoustic scene generator for live sonar preview."""

from __future__ import annotations

import math

from .domain import AcousticTarget, WaterEnv


def _polar(x_m: float, z_m: float) -> tuple[float, float]:
    r = math.hypot(x_m, z_m)
    az = math.degrees(math.atan2(x_m, max(z_m, 0.05)))
    return r, az


def _segment_scatterers(
    prefix: str,
    x0: float,
    z0: float,
    x1: float,
    z1: float,
    step_m: float,
    depth_m: float,
    ts_db: float,
) -> list[AcousticTarget]:
    dist = math.hypot(x1 - x0, z1 - z0)
    n = max(2, int(round(dist / step_m)) + 1)
    out: list[AcousticTarget] = []
    for i in range(n):
        u = i / max(1, n - 1)
        x = x0 + (x1 - x0) * u
        z = z0 + (z1 - z0) * u
        r, az = _polar(x, z)
        # Taper target strength slightly toward tips
        taper = -3.0 * abs(2.0 * u - 1.0)
        out.append(AcousticTarget(f"{prefix}_{i}", r, az, depth_m, ts_db + taper, 0.0))
    return out


def _fish_body(
    name: str,
    x_m: float,
    z_m: float,
    heading_rad: float,
    length_m: float,
    depth_m: float,
    core_ts_db: float,
    vel_mps: float,
) -> list[AcousticTarget]:
    """Multi-scatterer elongated fish silhouette (swim-bladder core + head/body/tail)."""
    offsets = (
        (-0.42, -9.0),
        (-0.20, -4.5),
        (0.00, 0.0),
        (0.20, -3.5),
        (0.42, -7.5),
    )
    dx = math.sin(heading_rad)
    dz = math.cos(heading_rad)
    out: list[AcousticTarget] = []
    for idx, (frac, rel_db) in enumerate(offsets):
        px = x_m + dx * (frac * length_m)
        pz = z_m + dz * (frac * length_m)
        r, az = _polar(px, pz)
        out.append(AcousticTarget(f"{name}_{idx}", r, az, depth_m, core_ts_db + rel_db, vel_mps))
    return out


def build_neris_river_targets(ping_index: int, water: WaterEnv | None = None) -> list[AcousticTarget]:
    """Build a detailed Neris stony river scene: fallen tree, boulders, gravel shelf, baitfish, salmon, asp & lure."""
    depth = water.depth_m if water else 1.5
    t = ping_index * 0.16
    targets: list[AcousticTarget] = []

    # 1. Submerged fallen tree / brushpile on left bank (-34..-10 deg, 8..13.5 m)
    targets += _segment_scatterers("trunk", -5.2, 7.6, -2.0, 12.6, 0.24, depth - 0.35, -35.0)
    targets += _segment_scatterers("limb1", -4.1, 9.3, -5.8, 11.0, 0.22, depth - 0.40, -39.0)
    targets += _segment_scatterers("limb2", -3.2, 10.7, -1.3, 11.4, 0.22, depth - 0.35, -39.5)
    targets += _segment_scatterers("limb3", -2.6, 11.7, -3.9, 13.4, 0.22, depth - 0.45, -40.5)

    # 2. Stony river boulders (multi-facet bright leading edges)
    boulders = (
        ("b1", 3.4, 6.8, 0.42, -32.0),
        ("b2", 6.2, 9.4, 0.50, -31.5),
        ("b3", -4.3, 4.9, 0.36, -33.5),
        ("b4", 0.9, 13.4, 0.45, -33.0),
    )
    for bname, bx, bz, br, bts in boulders:
        for k in range(5):
            ang = -1.2 + k * 0.6
            r, az = _polar(bx + br * math.sin(ang), bz - br * 0.6 * math.cos(ang))
            targets.append(AcousticTarget(f"{bname}_{k}", r, az, depth - 0.20, bts - abs(ang) * 2.2, 0.0))

    # 3. Stony gravel current bar / drop-off contour (15.6..18.2 m across sector)
    for i in range(44):
        az_deg = -54.0 + i * 2.5
        r_bar = 16.4 + 0.95 * math.sin(math.radians(az_deg * 2.4)) + 0.35 * math.cos(math.radians(az_deg * 5.2))
        ts_bar = -45.5 + 2.2 * math.sin(i * 1.7)
        targets.append(AcousticTarget(f"bar_{i}", r_bar, az_deg, depth - 0.10, ts_bar, 0.0))

    # 4. Shimmering school of 18 baitfish near the drop-off & boulders
    for i in range(18):
        phase = i * 1.37
        bx = 3.2 + 1.45 * math.cos(phase + t * 0.28) + 0.35 * math.sin(t * 0.6 + i)
        bz = 11.9 + 1.10 * math.sin(phase * 1.1 - t * 0.24)
        r, az = _polar(bx, bz)
        targets.append(AcousticTarget(f"bait_{i}", r, az, 0.65, -46.5 - (i % 4) * 1.1, 0.20))

    # 5. Trophy 75 cm Neris Salmon cruising from left-center toward the baitfish school
    sal_x = -1.6 + 2.9 * math.sin(t * 0.32)
    sal_z = 9.4 + 1.3 * math.cos(t * 0.24)
    sal_hdg = math.atan2(2.9 * 0.32 * math.cos(t * 0.32), -1.3 * 0.24 * math.sin(t * 0.24))
    targets += _fish_body("salmon", sal_x, sal_z, sal_hdg, 0.85, 0.72, -29.5, 0.55)

    # 6. 60 cm Asp patrolling the fallen tree edge
    asp_x = 0.8 - 2.3 * math.cos(t * 0.29)
    asp_z = 13.0 + 1.2 * math.sin(t * 0.34)
    asp_hdg = math.atan2(2.3 * 0.29 * math.sin(t * 0.29), 1.2 * 0.34 * math.cos(t * 0.34))
    targets += _fish_body("asp", asp_x, asp_z, asp_hdg, 0.68, 0.58, -32.0, 0.65)

    # 7. Angler's cast lure / jig swimming smoothly back toward the bank
    lure_prog = (t * 0.22) % 1.0
    lure_z = 14.4 - 10.2 * lure_prog
    lure_x = -0.35 + 0.35 * math.sin(t * 1.8)
    lr, laz = _polar(lure_x, lure_z)
    targets.append(AcousticTarget("lure", lr, laz, 0.70, -40.5, -0.85))

    # 8. Subtle passive driftwood stick drifting at downstream current (+X = 0.85 m/s)
    deb_x = -6.5 + ((t * 0.85) % 13.0)
    dr, daz = _polar(deb_x, 6.4)
    targets.append(AcousticTarget("debris_stick", dr, daz, 0.25, -47.5, 0.10))

    # 9. Subtle aerated micro-bubble pocket drifting past right boulder (weak, scintillating)
    bub_cx = 4.6 + ((t * 0.85) % 5.5)
    bub_cz = 10.6 + 0.15 * math.sin(t * 2.1)
    for b_i in range(4):
        jitter_x = 0.22 * math.sin(ping_index * 3.1 + b_i * 1.9)
        jitter_z = 0.18 * math.cos(ping_index * 2.7 + b_i * 2.3)
        br, baz = _polar(bub_cx + jitter_x, bub_cz + jitter_z)
        scint_db = -47.0 - 7.0 * abs(math.sin(ping_index * 1.7 + b_i * 2.1))
        targets.append(AcousticTarget(f"bubble_{b_i}", br, baz, 0.35, scint_db, 0.20))

    return targets
