"""4x64 & 5x64 Wideband FDM-MIMO echo synthesizer and C++20 DSP bridge (ADR-0039 / DAT-3)."""

from __future__ import annotations

import json
import math
import os
import random
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .acoustics import sound_speed_mps
from .domain import WaterEnv

REPO_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class MimoTx:
    x_m: float
    y_m: float
    center_hz: float
    bandwidth_hz: float


@dataclass(frozen=True)
class MimoSimConfig:
    name: str
    rx_channels: int
    rx_pitch_m: float
    tx_elements: tuple[MimoTx, ...]

    @staticmethod
    def corner_4x64() -> MimoSimConfig:
        x0 = 32 * 0.00149
        return MimoSimConfig(
            name="4x64",
            rx_channels=64,
            rx_pitch_m=0.00149,
            tx_elements=(
                MimoTx(-x0, +0.040, 447_500.0, 95_000.0),
                MimoTx(-x0, -0.040, 747_500.0, 95_000.0),
                MimoTx(+x0, -0.040, 547_500.0, 95_000.0),
                MimoTx(+x0, +0.040, 647_500.0, 95_000.0),
            ),
        )

    @staticmethod
    def vernier_5x64() -> MimoSimConfig:
        x0 = 32 * 0.00149
        return MimoSimConfig(
            name="5x64",
            rx_channels=64,
            rx_pitch_m=0.00149,
            tx_elements=(
                MimoTx(-x0, +0.040, 437_500.0, 75_000.0),
                MimoTx(-x0, -0.040, 757_500.0, 75_000.0),
                MimoTx(+x0, -0.040, 517_500.0, 75_000.0),
                MimoTx(+x0, +0.040, 677_500.0, 75_000.0),
                MimoTx(+0.052, 0.0, 597_500.0, 75_000.0),
            ),
        )

    def rx_x_m(self, idx: int) -> float:
        return (idx - 0.5 * (self.rx_channels - 1)) * self.rx_pitch_m


@dataclass(frozen=True)
class MimoPointTarget:
    range_m: float
    azimuth_deg: float
    elevation_deg: float
    amplitude: float = 1.0
    radial_vel_mps: float = 0.0


def chirp_compressed_envelope(dr_m: float, bw_hz: float, c_mps: float, hann_weighted: bool = False) -> float:
    """Matched-filter LFM CHIRP range response vs range offset dr_m."""
    tau = 2.0 * dr_m / c_mps
    u = bw_hz * tau
    if abs(u) < 1e-9:
        return 1.0
    sinc = math.sin(math.pi * u) / (math.pi * u)
    if not hann_weighted:
        return sinc
    # Normalized Hann-windowed spectrum convolution (peak = 1.0 at u = 0, -31.5 dB sidelobes)
    def _s(x: float) -> float:
        return 1.0 if abs(x) < 1e-9 else math.sin(math.pi * x) / (math.pi * x)
    return _s(u) + 0.5 * _s(u - 1.0) + 0.5 * _s(u + 1.0)


def synthesize_mimo_snapshot(
    cfg: MimoSimConfig,
    water: WaterEnv,
    targets: list[MimoPointTarget],
    ref_range_m: float,
    time_s: float = 0.0,
    freq_offset_hz: float = 0.0,
    noise_std: float = 0.0,
    rng: random.Random | None = None,
    adc_bits: int = 0,
    full_scale: float = 4.0,
) -> list[tuple[float, float]]:
    """Synthesize M x N_rx complex baseband channel samples at ref_range_m (with optional ADC quantization)."""
    c = sound_speed_mps(water)
    two_pi = 2.0 * math.pi
    n_rx = cfg.rx_channels
    flat: list[list[float]] = [[0.0, 0.0] for _ in range(len(cfg.tx_elements) * n_rx)]

    for tgt in targets:
        az = math.radians(tgt.azimuth_deg)
        el = math.radians(tgt.elevation_deg)
        cos_el = math.cos(el)
        px = tgt.range_m * cos_el * math.sin(az)
        py = tgt.range_m * math.sin(el)
        pz = tgt.range_m * cos_el * math.cos(az)

        for m, tx in enumerate(cfg.tx_elements):
            f_m = tx.center_hz + freq_offset_hz
            k_m = two_pi * f_m / c
            env = chirp_compressed_envelope(ref_range_m - tgt.range_m, tx.bandwidth_hz, c, hann_weighted=False)
            amp = tgt.amplitude * env
            if abs(amp) < 1e-9:
                continue
            d_tx = math.sqrt((px - tx.x_m) ** 2 + (py - tx.y_m) ** 2 + pz * pz)
            phi_dop = (4.0 * math.pi * f_m * tgt.radial_vel_mps * time_s) / c
            base = m * n_rx
            for k in range(n_rx):
                xr = cfg.rx_x_m(k)
                d_rx = math.sqrt((px - xr) ** 2 + py * py + pz * pz)
                phi = k_m * (d_tx + d_rx - 2.0 * ref_range_m) + phi_dop
                flat[base + k][0] += amp * math.cos(phi)
                flat[base + k][1] += amp * math.sin(phi)

    if noise_std > 0.0:
        gen = rng or random.Random(2026)
        inv_s2 = noise_std / math.sqrt(2.0)
        for pair in flat:
            pair[0] += gen.gauss(0.0, inv_s2)
            pair[1] += gen.gauss(0.0, inv_s2)

    if adc_bits > 0:
        levels = float((1 << (adc_bits - 1)) - 1)
        step = full_scale / levels
        for pair in flat:
            for j in (0, 1):
                clipped = max(-full_scale, min(full_scale, pair[j]))
                pair[j] = round(clipped / step) * step

    return [(p[0], p[1]) for p in flat]


class CppMimoDspBridge:
    """Invokes compiled C++20 build/dsp/fls_dsp_mimo_sim (DAT-3 single source of truth)."""

    def __init__(self, binary_path: Path | None = None) -> None:
        env_bin = os.environ.get("FLS_DSP_MIMO_BIN")
        self._bin = binary_path or (Path(env_bin) if env_bin else (REPO_ROOT / "build" / "dsp" / "fls_dsp_mimo_sim"))

    def _run(self, payload: str) -> dict:
        if not self._bin.exists():
            raise FileNotFoundError(f"Compiled C++20 MIMO binary missing: {self._bin}")
        raw = subprocess.check_output([str(self._bin)], input=payload, text=True)
        return json.loads(raw)

    def beamform_slice(
        self,
        cfg: MimoSimConfig,
        water: WaterEnv,
        flat_iq: list[tuple[float, float]],
        range_m: float,
        azimuths_deg: list[float],
        hann: bool = True,
        elev_deg: float = 0.0,
        freq_offset_hz: float = 0.0,
    ) -> dict:
        hdr = (f"beamform {cfg.name} {1 if hann else 0} {water.temperature_c:.4f} {water.salinity_psu:.4f} "
               f"{range_m:.6f} {elev_deg:.4f} {freq_offset_hz:.3f} {len(azimuths_deg)}")
        az_line = " ".join(f"{a:.5f}" for a in azimuths_deg)
        iq_line = " ".join(f"{iv:.7f} {qv:.7f}" for iv, qv in flat_iq)
        return self._run(f"{hdr}\n{az_line}\n{iq_line}\n")

    def estimate_depth(
        self,
        cfg: MimoSimConfig,
        water: WaterEnv,
        mode: int,
        range_m: float,
        curr_per_tx: list[tuple[float, float]],
        prev_per_tx: list[tuple[float, float]] | None = None,
        curr_lo: list[tuple[float, float]] | None = None,
        curr_hi: list[tuple[float, float]] | None = None,
        prev_lo: list[tuple[float, float]] | None = None,
        prev_hi: list[tuple[float, float]] | None = None,
        head_depth_m: float = 0.75,
        imu_pitch_deg: float = 0.0,
        split_hz: float = 47_500.0,
        mti_vel_mps: float | None = None,
        mti_pri_s: float = 0.030,
    ) -> dict:
        has_mti = 0 if prev_per_tx is None else (2 if mti_vel_mps is not None else 1)
        has_split = 1 if (curr_lo is not None and curr_hi is not None) else 0
        vel_arg = 0.0 if mti_vel_mps is None else mti_vel_mps
        lines = [
            f"depth {cfg.name} {mode} {water.temperature_c:.4f} {water.salinity_psu:.4f} "
            f"{range_m:.6f} {head_depth_m:.4f} {imu_pitch_deg:.4f} {split_hz:.3f} "
            f"{has_mti} {has_split} {vel_arg:.6f} {mti_pri_s:.6f}",
            " ".join(f"{iv:.7f} {qv:.7f}" for iv, qv in curr_per_tx),
        ]
        if prev_per_tx is not None:
            lines.append(" ".join(f"{iv:.7f} {qv:.7f}" for iv, qv in prev_per_tx))
        if has_split and curr_lo is not None and curr_hi is not None:
            lines.append(" ".join(f"{iv:.7f} {qv:.7f}" for iv, qv in curr_lo))
            lines.append(" ".join(f"{iv:.7f} {qv:.7f}" for iv, qv in curr_hi))
            if prev_lo is not None and prev_hi is not None:
                lines.append(" ".join(f"{iv:.7f} {qv:.7f}" for iv, qv in prev_lo))
                lines.append(" ".join(f"{iv:.7f} {qv:.7f}" for iv, qv in prev_hi))
        return self._run("\n".join(lines) + "\n")

    def estimate_velocity(
        self,
        water: WaterEnv,
        carrier_hz: float,
        pri_s: float,
        slice_freqs_hz: list[float],
        prev_full: tuple[float, float],
        curr_full: tuple[float, float],
        prev_slices: list[tuple[float, float]],
        curr_slices: list[tuple[float, float]],
    ) -> dict:
        lines = [
            f"velocity {water.temperature_c:.4f} {water.salinity_psu:.4f} {carrier_hz:.3f} {pri_s:.6f} {len(slice_freqs_hz)}",
            " ".join(f"{f:.3f}" for f in slice_freqs_hz),
            f"{prev_full[0]:.7f} {prev_full[1]:.7f} {curr_full[0]:.7f} {curr_full[1]:.7f}",
            " ".join(f"{iv:.7f} {qv:.7f}" for iv, qv in prev_slices),
            " ".join(f"{iv:.7f} {qv:.7f}" for iv, qv in curr_slices),
        ]
        return self._run("\n".join(lines) + "\n")
