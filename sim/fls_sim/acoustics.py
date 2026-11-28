"""Acoustic propagation physics: Marczak sound speed, 4 C absorption, vertical slab, and shallow multipath."""

from __future__ import annotations

import math

from .domain import AcousticTarget, MultipathRay, WaterEnv


def sound_speed_mps(water: WaterEnv) -> float:
    """Marczak (1997) fresh-water polynomial + UNESCO/Leroy salinity term (matches C++20 dsp/)."""
    t = water.temperature_c
    c_fresh = (
        1.40238744e3
        + 5.03821344 * t
        - 5.80539349e-2 * t * t
        + 3.34000870e-4 * t**3
        - 1.47800417e-6 * t**4
        + 3.14643091e-9 * t**5
    )
    return c_fresh + (1.340 - 0.01025 * t) * water.salinity_psu


def fresh_absorption_db_per_m(freq_hz: float, temp_c: float) -> float:
    """Pure fresh-water viscous absorption (Francois-Garrison pure-water term, dB/m; ~0.104 dB/m @ 512 kHz, 4 C)."""
    f_khz = freq_hz / 1000.0
    a3 = 4.937e-4 - 2.59e-5 * temp_c + 9.11e-7 * temp_c**2 - 1.50e-8 * temp_c**3
    return (a3 * f_khz * f_khz) / 1000.0


def vertical_beam_gain(element_height_m: float, wavelength_m: float, elevation_rad: float) -> float:
    """One-way vertical aperture pattern |sinc(h * sin(phi) / lambda)| for a 50 mm tall row (~2.8 deg)."""
    u = element_height_m * math.sin(elevation_rad) / wavelength_m
    if abs(u) < 1e-9:
        return 1.0
    return abs(math.sin(math.pi * u) / (math.pi * u))


class ShallowRiverMultipathModel:
    """Computes direct + 1st-order surface & stony-bed rays for shallow river Perspective mode (1.5 m depth)."""

    def __init__(self, surface_refl: float = -0.95, bed_refl: float = 0.45) -> None:
        self.surface_refl = surface_refl
        self.bed_refl = bed_refl

    def rays(self, target: AcousticTarget, water: WaterEnv) -> list[MultipathRay]:
        r_h = target.range_m
        zh = water.head_depth_m
        zt = target.depth_m
        d = water.depth_m

        def _ray(label: str, dz: float, refl: float) -> MultipathRay:
            slant = math.hypot(r_h, dz)
            elev = math.atan2(dz, r_h)
            return MultipathRay(label, slant, elev, refl)

        return [
            _ray("direct", zt - zh, 1.0),
            # Surface image at -zt (pressure-release boundary flips phase by 180 deg)
            _ray("surface", -(zh + zt), self.surface_refl),
            # Stony riverbed image at 2*d - zt
            _ray("bottom", (2.0 * d - zt) - zh, self.bed_refl),
        ]
