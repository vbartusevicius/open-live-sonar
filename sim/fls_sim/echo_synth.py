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
        rx_pga_gain: float = 1.0,
        burst_cycles: int = 16,
        blanking_m: float = 0.0,
        waveform_chirp: bool = True,
        head_pitch_deg: float = 0.0,
    ) -> SyntheticEchoCube:
        c = sound_speed_mps(water)
        lam = c / self._cfg.carrier_hz
        alpha_db_m = fresh_absorption_db_per_m(self._cfg.carrier_hz, water.temperature_c)
        ranges = self._cfg.range_bins()
        rng = random.Random(self._cfg.seed + ping_index * 997)
        two_pi = 2.0 * math.pi
        # CHIRP compresses pulse tightly (~0.45*dr); longer CW bursts widen range smear while adding energy
        burst_scale = max(0.5, min(2.5, burst_cycles / 16.0))
        pulse_sigma_m = max(0.05, 0.45 * self._cfg.range_step_m * (1.0 if waveform_chirp else 0.7 + 0.6 * burst_scale))

        # Reference amplitude scales with TX Vpp, ADC PGA, and sqrt(burst energy)
        ref_gain = 1.6e6 * (self._cfg.tx_vpp / 100.0) * rx_pga_gain * math.sqrt(burst_scale)
        n_bins = len(ranges)
        r0 = self._cfg.range_start_m
        dr_step = self._cfg.range_step_m
        elem_xs = [self._cfg.element_x_m(ch) for ch in range(self._cfg.channels)]
        tx_x = self._cfg.tx_offset_x_m
        inv_lam = two_pi / lam

        noise_sigma = self._cfg.noise_std_q15 * (0.4 + 0.6 * rx_pga_gain)
        acc_i_all = [[rng.gauss(0.0, noise_sigma) for _ in range(self._cfg.channels)] for _ in range(n_bins)]
        acc_q_all = [[rng.gauss(0.0, noise_sigma) for _ in range(self._cfg.channels)] for _ in range(n_bins)]

        pitch_rad = math.radians(head_pitch_deg)
        for tgt in targets:
            rays = self._mp.rays(tgt, water) if self._include_mp else [self._mp.rays(tgt, water)[0]]
            theta = math.radians(tgt.bearing_deg)
            sin_t, cos_t = math.sin(theta), math.cos(theta)
            doppler_phi = (4.0 * math.pi * tgt.radial_vel_mps * ping_index) / (self._cfg.prf_hz * lam)

            for ray in rays:
                r_lo = max(0, int(math.floor((ray.slant_range_m - 4.0 * pulse_sigma_m - r0) / dr_step)))
                r_hi = min(n_bins - 1, int(math.ceil((ray.slant_range_m + 4.0 * pulse_sigma_m - r0) / dr_step)))
                if r_lo > r_hi:
                    continue
                # Positive head_pitch_deg tilts upward (shallower, negative ray.elevation_rad)
                v_gain = vertical_beam_gain(self._cfg.element_height_m, lam, ray.elevation_rad + pitch_rad) ** 2
                tl2_db = 40.0 * math.log10(max(ray.slant_range_m, 0.25)) + 2.0 * alpha_db_m * ray.slant_range_m
                base_amp = ref_gain * v_gain * abs(ray.reflection_coeff) * (10.0 ** ((tgt.ts_db - tl2_db) / 20.0))
                if base_amp < 0.05:
                    continue

                px = ray.slant_range_m * sin_t
                pz = ray.slant_range_m * cos_t
                d_tx = math.hypot(px - tx_x, pz)
                sign_phi = math.pi if ray.reflection_coeff < 0.0 else 0.0
                cos_phi = []
                sin_phi = []
                for xk in elem_xs:
                    bistatic_diff = (d_tx + math.hypot(px - xk, pz)) - 2.0 * ray.slant_range_m
                    phi = inv_lam * bistatic_diff + doppler_phi + sign_phi
                    cos_phi.append(math.cos(phi))
                    sin_phi.append(math.sin(phi))

                for b_idx in range(r_lo, r_hi + 1):
                    dr = ranges[b_idx] - ray.slant_range_m
                    amp = base_amp * math.exp(-0.5 * (dr / pulse_sigma_m) ** 2)
                    if amp < 0.05:
                        continue
                    row_i = acc_i_all[b_idx]
                    row_q = acc_q_all[b_idx]
                    for ch in range(self._cfg.channels):
                        row_i[ch] += amp * cos_phi[ch]
                        row_q[ch] += amp * sin_phi[ch]

        rows = [
            [(0, 0) for _ in range(self._cfg.channels)]
            if ranges[b] < blanking_m
            else [(_sat_q15(acc_i_all[b][ch]), _sat_q15(acc_q_all[b][ch])) for ch in range(self._cfg.channels)]
            for b in range(n_bins)
        ]
        return SyntheticEchoCube(ranges_m=ranges, iq_rows=rows, sound_speed_mps=c)
