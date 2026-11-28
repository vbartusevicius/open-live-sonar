"""Single-Source-of-Truth BoardProfileFactory deriving ECP5 pinouts directly from carrier.py."""

from __future__ import annotations

import sys
from pathlib import Path

from ..domain.value_objects import BoardProfile
from .colorlight_i9 import (
    DEVICE,
    ETH_PHY_ACTIVE_PINS,
    ONBOARD_PINS,
    PACKAGE,
    PCLKT_BALLS,
    SODIMM_TO_BALL,
    SPI_FLASH_PINS,
)

_REPO_ROOT = Path(__file__).resolve().parents[3]


def _ensure_hardware_paths() -> None:
    for rel in ("hardware/pipeline", "mechanical"):
        p = str(_REPO_ROOT / rel)
        if p not in sys.path:
            sys.path.insert(0, p)


class BoardProfileFactory:
    """Builds verified 32ch (carrier) or 128ch (carrier-128) BoardProfiles from carrier.py."""

    @staticmethod
    def create(channels: int) -> BoardProfile:
        if channels not in (32, 128):
            raise ValueError(f"Unsupported carrier board channel count: {channels} (expected 32 or 128)")
        _ensure_hardware_paths()
        from fls_mech.params import for_channels
        from fls_pcb.carrier import carrier_circuit

        params = for_channels(channels)
        circuit = carrier_circuit(params)

        sig_to_sodimm: dict[str, int] = {}
        sig_to_ball: dict[str, str] = {}
        used_balls: dict[str, str] = {}

        for net_name, pin_list in circuit.nets.items():
            for ref, pin_str in pin_list:
                if ref != "J5" or not pin_str.isdigit():
                    continue
                pin_no = int(pin_str)
                if pin_no not in SODIMM_TO_BALL:
                    continue
                if pin_no == 41:
                    raise ValueError("SODIMM Pin 41 must remain unconnected (ADR-0036)")
                ball = SODIMM_TO_BALL[pin_no]
                if ball in used_balls:
                    raise ValueError(f"ECP5 ball collision {ball}: {used_balls[ball]} vs {net_name}")
                used_balls[ball] = net_name
                sig_to_sodimm[net_name] = pin_no
                sig_to_ball[net_name] = ball

        BoardProfileFactory._verify_mandatory_invariants(sig_to_ball, channels)
        sig_to_ball["USER_LED_N"] = ONBOARD_PINS["USER_LED_N"]
        sig_to_ball.update(SPI_FLASH_PINS)

        return BoardProfile(
            name="carrier" if channels == 32 else "carrier-128",
            fpga_device=DEVICE,
            fpga_package=PACKAGE,
            channels=channels,
            slots=channels // 32,
            has_per_slot_clk_gate=(channels > 32),
            signal_to_sodimm=sig_to_sodimm,
            signal_to_ball=sig_to_ball,
            eth_phy_pins=dict(ETH_PHY_ACTIVE_PINS),
        )

    @staticmethod
    def _verify_mandatory_invariants(sig_to_ball: dict[str, str], channels: int) -> None:
        if sig_to_ball.get("FPGA_CLK16M") != "J20" or "J20" not in PCLKT_BALLS:
            raise ValueError("FPGA_CLK16M must map to J20 (PCLKT2_0)")
        if sig_to_ball.get("SUB_OSC") != "J19" or "J19" not in PCLKT_BALLS:
            raise ValueError("SUB_OSC must map to J19 (PCLKT2_1)")
        for s in range(1, channels // 32 + 1):
            for req in (f"S{s}_CS", f"S{s}_DRDY", f"S{s}_SDA", *(f"S{s}_DOUT{d}" for d in range(8))):
                if req not in sig_to_ball:
                    raise ValueError(f"Missing required slot signal {req} in carrier.py")
            if channels > 32 and f"S{s}_CLK_EN_N" not in sig_to_ball:
                raise ValueError(f"Missing S{s}_CLK_EN_N on 128-ch carrier")
        overlap = set(sig_to_ball.values()) & (set(ETH_PHY_ACTIVE_PINS.values()) | set(SPI_FLASH_PINS.values()))
        if overlap:
            raise ValueError(f"SODIMM GPIO collides with onboard ETH/Flash balls: {sorted(overlap)}")
