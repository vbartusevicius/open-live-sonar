"""Bridge invoking compiled C++20 dsp/ (fls_dsp_sim) so sim/ uses the exact production DSP core (DAT-3)."""

from __future__ import annotations

import json
import os
import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

from .domain import SimConfig, WaterEnv
from .echo_synth import SyntheticEchoCube

REPO_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class BeamformedFrame:
    mode: str
    sound_speed_mps: float
    angles_deg: list[float]
    ranges_m: list[float]
    grid: list[list[int]]  # grid[range_idx][angle_idx]

    def peak_range_bearing(self) -> tuple[float, float, int]:
        best_mag = -1
        best_r, best_a = 0, 0
        for r_idx, row in enumerate(self.grid):
            for a_idx, mag in enumerate(row):
                if mag > best_mag:
                    best_mag, best_r, best_a = mag, r_idx, a_idx
        return self.ranges_m[best_r], self.angles_deg[best_a], best_mag


class IDspProcessor(ABC):
    @abstractmethod
    def beamform(
        self, cube: SyntheticEchoCube, water: WaterEnv, angles_deg: list[float], mode: str = "fresnel"
    ) -> BeamformedFrame:
        ...


class CppDspBridge(IDspProcessor):
    """Calls build/dsp/fls_dsp_sim (C++20 BistaticDasBeamformer / BistaticFresnelFftBeamformer)."""

    def __init__(self, config: SimConfig, binary_path: Path | None = None) -> None:
        self._cfg = config
        env_bin = os.environ.get("FLS_DSP_SIM_BIN")
        self._bin = binary_path or (Path(env_bin) if env_bin else (REPO_ROOT / "build" / "dsp" / "fls_dsp_sim"))

    def beamform(
        self,
        cube: SyntheticEchoCube,
        water: WaterEnv,
        angles_deg: list[float],
        mode: str = "fresnel",
        window_mode: int = 1,
        cf_exponent: float = 0.0,
    ) -> BeamformedFrame:
        if mode not in ("das", "fresnel"):
            raise ValueError("mode must be 'das' or 'fresnel'")
        if not self._bin.exists():
            raise FileNotFoundError(f"Compiled C++20 DSP binary missing: {self._bin}")

        use_cfg = mode == "fresnel" and (window_mode != 1 or cf_exponent > 0.0)
        cli_mode = "fresnel_cfg" if use_cfg else mode
        lines = [
            f"{cli_mode} {self._cfg.channels} {water.temperature_c:.4f} {water.salinity_psu:.4f} {len(angles_deg)}",
            " ".join(f"{a:.4f}" for a in angles_deg),
            str(len(cube.ranges_m)),
        ]
        if use_cfg:
            lines.append(f"{int(window_mode)} {cf_exponent:.3f}")
        for r_m, row in zip(cube.ranges_m, cube.iq_rows):
            flat = " ".join(f"{iv} {qv}" for iv, qv in row)
            lines.append(f"{r_m:.4f} {flat}")

        raw = subprocess.check_output([str(self._bin)], input="\n".join(lines) + "\n", text=True)
        parsed = json.loads(raw)
        return BeamformedFrame(
            mode=mode,
            sound_speed_mps=float(parsed["sound_speed_mps"]),
            angles_deg=[float(a) for a in parsed["angles_deg"]],
            ranges_m=[float(r) for r in parsed["ranges_m"]],
            grid=[[int(v) for v in row] for row in parsed["grid"]],
        )
