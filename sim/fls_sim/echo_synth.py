"""Bistatic complex Q15 per-channel echo matrix synthesizer for 32ch..128ch arrays."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from .acoustics import (
    ShallowRiverMultipathModel,
    fresh_absorption_db_per_m,
    sound_speed_mps,
    vertical_beam_gain,
)
from .domain import AcousticTarget, SimConfig, WaterEnv


@dataclass(frozen=True)
class SyntheticEchoCube:
    ranges_m: list[float]
    # iq_rows[r][ch] = (i_q15, q_q15)
    iq_rows: list[list[tuple[int, int]]]
    sound_speed_mps: float


def _sat_q15(val: float) -> int:
    return max(-32768, min(32767, int(round(val))))


class BistaticEchoSynthesizer:
    """Synthesizes complex Q15 channel echoes with exact bistatic path, 4 C loss, multipath & Doppler."""

    def __init__(
        self,
        config: SimConfig,
        multipath: ShallowRiverMultipathModel | None = None,
        include_multipath: bool = True,
    ) -> None:
        self._cfg = config
        self._mp = multipath or ShallowRiverMultipathModel()
        self._include_mp = include_multipath

    def synthesize_ping(
        self,
        water: WaterEnv,
        targets: list[AcousticTarget],
        ping_index: int = 0,
    ) -> SyntheticEchoCube:
        c = sound_speed_mps(water)
        lam = c / self._cfg.carrier_hz
        alpha_db_m = fresh_absorption_db_per_m(self._cfg.carrier_hz, water.temperature_c)
        ranges = self._cfg.range_bins()
        rng = random.Random(self._cfg.seed + ping_index * 997)
        two_pi = 2.0 * math.pi
        pulse_sigma_m = max(0.05, 0.45 * self._cfg.range_step_m)

        # Normalize reference amplitude so a -41.5 dB sphere at 15 m lands cleanly in Q15 dynamic range
        ref_gain = 1.6e6 * (self._cfg.tx_vpp / 100.0)

        rows: list[list[tuple[int, int]]] = []
        for r_bin in ranges:
            acc_i = [rng.gauss(0.0, self._cfg.noise_std_q15) for _ in range(self._cfg.channels)]
            acc_q = [rng.gauss(0.0, self._cfg.noise_std_q15) for _ in range(self._cfg.channels)]

            for tgt in targets:
                rays = self._mp.rays(tgt, water) if self._include_mp else [self._mp.rays(tgt, water)[0]]
                theta = math.radians(tgt.bearing_deg)
                # Slow-time Doppler shift across consecutive pings (moving fish vs static boulders)
                doppler_phi = (4.0 * math.pi * tgt.radial_vel_mps * ping_index) / (self._cfg.prf_hz * lam)

                for ray in rays:
                    dr = r_bin - ray.slant_range_m
                    if abs(dr) > 4.0 * pulse_sigma_m:
                        continue
                    env = math.exp(-0.5 * (dr / pulse_sigma_m) ** 2)
                    # Two-way vertical beam gain (TX strip + RX 50 mm row) suppresses surface/bottom bounces
                    v_gain = vertical_beam_gain(self._cfg.element_height_m, lam, ray.elevation_rad) ** 2
                    tl2_db = 40.0 * math.log10(max(ray.slant_range_m, 0.25)) + 2.0 * alpha_db_m * ray.slant_range_m
                    amp = ref_gain * env * v_gain * abs(ray.reflection_coeff) * (10.0 ** ((tgt.ts_db - tl2_db) / 20.0))
                    if amp < 0.05:
                        continue

                    px = ray.slant_range_m * math.sin(theta)
                    pz = ray.slant_range_m * math.cos(theta)
                    d_tx = math.hypot(px - self._cfg.tx_offset_x_m, pz)
                    sign_phi = math.pi if ray.reflection_coeff < 0.0 else 0.0

                    for ch in range(self._cfg.channels):
                        d_rx = math.hypot(px - self._cfg.element_x_m(ch), pz)
                        bistatic_diff = (d_tx + d_rx) - 2.0 * ray.slant_range_m
                        phi = (two_pi * bistatic_diff / lam) + doppler_phi + sign_phi
                        acc_i[ch] += amp * math.cos(phi)
                        acc_q[ch] += amp * math.sin(phi)

            rows.append([(_sat_q15(acc_i[ch]), _sat_q15(acc_q[ch])) for ch in range(self._cfg.channels)])

        return SyntheticEchoCube(ranges_m=ranges, iq_rows=rows, sound_speed_mps=c)
