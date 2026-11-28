"""Parameter object grouping SonarCore's injected subsystems (avoids Long Parameter List smell)."""

from __future__ import annotations

from dataclasses import dataclass

from ..clocking.clock_tree import ClockTree
from ..clocking.pll import Ecp5Pll98M
from ..comms.control_dispatcher import ControlDispatcher
from ..comms.fls1_framer import Fls1Framer
from ..comms.mdio_ctrl import MdioController
from ..comms.rgmii_rx import RgmiiUdpReceiver
from ..comms.rgmii_udp import RgmiiUdpTransmitter
from ..core.ecp5_reboot import Ecp5RebootController
from ..core.ota_updater import OtaActiveInterlock, OtaUpdater
from ..core.ping_scheduler import PingScheduler
from ..core.self_test import BootSelfTest
from ..domain.interfaces import IBeamformerStrategy, IClockGatePolicy
from ..dsp.beam_scanner import MultiBeamScanner
from ..dsp.dc_cal_stage import DcCalStage
from ..dsp.doppler_engine import SlowTimeDopplerEngine
from ..dsp.matched_filter import MatchedFilterFir
from ..peripherals.hyperram_ctrl import HyperRamController
from ..peripherals.sensor_hub import SensorHub
from ..peripherals.spi_flash_ctrl import W25q64FlashController
from ..peripherals.telemetry_poller import TelemetryPoller
from ..rx.slot_bank import RxSlotBank
from ..safety.cavitation_guard import CavitationGuard
from ..safety.interlocks import (
    HardwareOvpInterlock,
    LeakHumidityInterlock,
    OverTempInterlock,
    SubmersionInterlock,
)
from ..safety.supervisor import CompositeSafetySupervisor
from ..tx.pulser_ctrl import TxPulserController


@dataclass(frozen=True)
class SafetySensors:
    ovp: HardwareOvpInterlock
    submersion: SubmersionInterlock
    over_temp: OverTempInterlock
    leak: LeakHumidityInterlock
    ota: OtaActiveInterlock


@dataclass(frozen=True)
class SonarSubsystems:
    pll: Ecp5Pll98M
    clock_tree: ClockTree
    clock_gate: IClockGatePolicy
    safety: CompositeSafetySupervisor
    safety_sensors: SafetySensors
    cavitation: CavitationGuard
    pulser: TxPulserController
    rx_bank: RxSlotBank
    dc_cal: DcCalStage
    matched_filter: MatchedFilterFir
    beamformer: IBeamformerStrategy
    scanner: MultiBeamScanner
    doppler: SlowTimeDopplerEngine
    sensor_hub: SensorHub
    telemetry: TelemetryPoller
    hyperram: HyperRamController
    spi_flash: W25q64FlashController
    mdio: MdioController
    framer: Fls1Framer
    rgmii_tx: RgmiiUdpTransmitter
    rgmii_rx: RgmiiUdpReceiver
    control: ControlDispatcher
    ota: OtaUpdater
    reboot: Ecp5RebootController
    self_test: BootSelfTest
    scheduler: PingScheduler
