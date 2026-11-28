"""Immutable domain Value Objects enforcing sonar physics, safety, and board invariants."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class ClockPlan:
    tcxo_hz: int = 16_384_000
    sys_hz: int = 16_384_000
    buck_sync_hz: int = 2_048_000
    imu_clk_hz: int = 32_768
    lo_carrier_hz: int = 512_000
    adc_clkin_hz: int = 8_192_000
    adc_sclk_hz: int = 16_384_000

    def __post_init__(self) -> None:
        if self.tcxo_hz != 16_384_000:
            raise ValueError("Carrier TCXO must be 16.384 MHz (ADR-0021)")
        if self.tcxo_hz % self.buck_sync_hz != 0:
            raise ValueError("buck_sync_hz must divide TCXO cleanly")
        if self.tcxo_hz % self.imu_clk_hz != 0:
            raise ValueError("imu_clk_hz must divide TCXO cleanly (16.384 MHz / 500)")
        if self.tcxo_hz % (4 * self.lo_carrier_hz) != 0:
            raise ValueError("4*lo_carrier_hz must divide TCXO cleanly")

    @property
    def buck_div(self) -> int:
        return self.tcxo_hz // self.buck_sync_hz

    @property
    def imu_div(self) -> int:
        return self.tcxo_hz // self.imu_clk_hz

    @property
    def lo_step_div(self) -> int:
        return self.tcxo_hz // (4 * self.lo_carrier_hz)


@dataclass(frozen=True)
class TxLimits:
    min_vpp: int = 50
    max_vpp: int = 200
    default_vpp: int = 100
    max_ramp_v_per_ping: int = 20
    dead_time_cycles: int = 2
    max_chirp_cycles: int = 24_576  # 1.5 ms @ 16.384 MHz
    default_cw_cycles: int = 1_024  # 62.5 us @ 16.384 MHz

    def __post_init__(self) -> None:
        if not (self.min_vpp <= self.default_vpp <= self.max_vpp):
            raise ValueError("default_vpp must lie inside [min_vpp, max_vpp]")
        if self.max_ramp_v_per_ping <= 0 or self.dead_time_cycles < 1:
            raise ValueError("ramp limit and dead_time_cycles must be positive")


@dataclass(frozen=True)
class SafetyThresholds:
    # SUB_OSC (U53 LVC1G14) runs ~85 kHz submerged vs ~250 kHz in air (ADR-0036)
    submersion_window_cycles: int = 16_384  # 1.0 ms @ 16.384 MHz
    submersion_max_wet_edges: int = 150     # < 150 kHz => submerged; >= 150 kHz => dry air
    max_pulser_temp_raw: int = 22_000       # ADS1115 raw threshold for TX NTC over-temp

    def __post_init__(self) -> None:
        if self.submersion_window_cycles < 16 or self.submersion_max_wet_edges < 1:
            raise ValueError("invalid submersion window/threshold")


@dataclass(frozen=True)
class AcousticConfig:
    channels: int
    slots: int
    adcs_per_slot: int = 8
    channels_per_adc: int = 4  # 4 complex (I, Q) channels per 8-input ADS131M08
    fir_taps: int = 8
    max_range_bins: int = 1024

    def __post_init__(self) -> None:
        if self.channels not in (32, 128):
            raise ValueError("carrier hardware builds support 32 or 128 max channels")
        if self.slots != self.channels // 32:
            raise ValueError("slots must equal channels // 32")


@dataclass(frozen=True)
class BoardProfile:
    name: str
    fpga_device: str
    fpga_package: str
    channels: int
    slots: int
    has_per_slot_clk_gate: bool
    signal_to_sodimm: Mapping[str, int]
    signal_to_ball: Mapping[str, str]
    eth_phy_pins: Mapping[str, str]

    @property
    def all_pins(self) -> dict[str, str]:
        merged = dict(self.signal_to_ball)
        merged.update(self.eth_phy_pins)
        return merged
