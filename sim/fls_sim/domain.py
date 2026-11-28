"""Immutable domain Value Objects for acoustic scene, water properties, targets, and simulator config."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WaterEnv:
    temperature_c: float = 4.0      # Worst-case cold fresh water (AGENTS.md Physics Rule 2)
    salinity_psu: float = 0.0
    depth_m: float = 1.5            # Neris shallow river baseline (IMG-5 / Gate G0)
    head_depth_m: float = 0.75      # Head positioned mid-depth, levelled

    def __post_init__(self) -> None:
        if not (-2.0 <= self.temperature_c <= 40.0):
            raise ValueError("temperature_c out of [-2, 40] C")
        if not (0.0 <= self.salinity_psu <= 45.0):
            raise ValueError("salinity_psu out of [0, 45] PSU")
        if self.depth_m <= 0.2 or not (0.0 < self.head_depth_m < self.depth_m):
            raise ValueError("head_depth_m must lie strictly inside (0, depth_m)")


@dataclass(frozen=True)
class AcousticTarget:
    name: str
    range_m: float
    bearing_deg: float
    depth_m: float
    ts_db: float
    radial_vel_mps: float = 0.0

    def __post_init__(self) -> None:
        if self.range_m <= 0.1 or not (-60.0 <= self.bearing_deg <= 60.0):
            raise ValueError("target range/bearing outside 120-deg sector")


def wc_sphere_38mm(range_m: float = 15.0, bearing_deg: float = 12.0, depth_m: float = 0.75) -> AcousticTarget:
    """Standard 38.1 mm tungsten-carbide calibration sphere (Gate G0 / docs/acoustics.md)."""
    return AcousticTarget("wc_sphere_38mm", range_m, bearing_deg, depth_m, ts_db=-41.5, radial_vel_mps=0.0)


def fish_target(
    name: str, range_m: float, bearing_deg: float, depth_m: float, length_cm: float = 45.0, vel_mps: float = 0.35
) -> AcousticTarget:
    import math

    # First-order swim-bladder TS regression (docs/acoustics.md §5, est.)
    ts_db = 20.0 * math.log10(max(length_cm, 5.0)) - 72.0
    return AcousticTarget(name, range_m, bearing_deg, depth_m, ts_db=ts_db, radial_vel_mps=vel_mps)


def boulder_target(name: str, range_m: float, bearing_deg: float, depth_m: float = 1.4) -> AcousticTarget:
    return AcousticTarget(name, range_m, bearing_deg, depth_m, ts_db=-32.0, radial_vel_mps=0.0)


@dataclass(frozen=True)
class MultipathRay:
    label: str
    slant_range_m: float
    elevation_rad: float
    reflection_coeff: float  # Negative for air-water surface phase inversion


@dataclass(frozen=True)
class SimConfig:
    channels: int = 32
    pitch_m: float = 0.00149         # 1.49 mm (v2-1row-120deg baseline)
    element_height_m: float = 0.050  # 50 mm tall row -> ~2.8 deg vertical slab
    carrier_hz: float = 512_000.0
    range_start_m: float = 1.0
    range_end_m: float = 20.0
    range_step_m: float = 0.25
    tx_vpp: int = 100
    prf_hz: float = 15.0
    noise_std_q15: float = 6.0
    seed: int = 2026

    def __post_init__(self) -> None:
        if self.channels not in (32, 64, 96, 128):
            raise ValueError("channels must be 32, 64, 96, or 128")
        if self.range_step_m <= 0.0 or self.range_end_m <= self.range_start_m:
            raise ValueError("invalid range grid")

    @property
    def tx_offset_x_m(self) -> float:
        return (self.channels * self.pitch_m) * 0.5 + 0.0145

    def element_x_m(self, idx: int) -> float:
        return (idx - 0.5 * (self.channels - 1)) * self.pitch_m

    def range_bins(self) -> list[float]:
        n = int(round((self.range_end_m - self.range_start_m) / self.range_step_m)) + 1
        return [round(self.range_start_m + i * self.range_step_m, 4) for i in range(n)]
