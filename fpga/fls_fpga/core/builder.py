"""Dependency-injected SonarCore and SonarGatewareBuilder supporting 32ch and 128ch (1..4 slots)."""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal, signed

from ..clocking.clock_gate import ClockGatePolicyFactory
from ..clocking.clock_tree import ClockTree
from ..clocking.pll import Ecp5Pll98M
from ..comms.control_dispatcher import ControlDispatcher
from ..comms.fls1_framer import Fls1Framer
from ..comms.mdio_ctrl import MdioController
from ..comms.rgmii_rx import RgmiiUdpReceiver
from ..comms.rgmii_udp import RgmiiUdpTransmitter
from ..domain.interfaces import IBeamformerStrategy, ISafetyInterlock, IWaveformStrategy
from ..domain.value_objects import BoardProfile, ClockPlan, SafetyThresholds, TxLimits
from ..dsp.beam_scanner import MultiBeamScanner
from ..dsp.beamformer import BistaticDasBeamformerRtl
from ..dsp.dc_cal_stage import DcCalStage
from ..dsp.doppler_engine import SlowTimeDopplerEngine
from ..dsp.matched_filter import MatchedFilterFir
from ..peripherals.hyperram_ctrl import HyperRamController
from ..peripherals.sensor_hub import SensorHub
from ..peripherals.spi_flash_ctrl import W25q64FlashController
from ..peripherals.telemetry_poller import TelemetryPoller
from ..platform.board_profile import BoardProfileFactory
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
from ..tx.waveforms import CwBurstStrategy, LfmChirpStrategy
from .ecp5_reboot import Ecp5RebootController
from .ota_updater import OtaActiveInterlock, OtaUpdater
from .ping_scheduler import PingScheduler, SchedulerTimings
from .self_test import BootSelfTest
from .subsystems import SafetySensors, SonarSubsystems


class SonarCore(Elaboratable):
    """Platform-independent Colorlight i9 sonar core composed via Dependency Injection (32ch & 128ch)."""

    def __init__(self, profile: BoardProfile, subsystems: SonarSubsystems) -> None:
        self.profile = profile
        self.sub = subsystems

        self.hv_trip_n = Signal(init=1, name="HV_TRIP_N")
        self.sub_osc = Signal(name="SUB_OSC")
        self.hum_int = Signal(init=1, name="HUM_INT")
        self.rearm_hv = Signal(name="rearm_hv")
        self.fir_enable = Signal(init=0, name="fir_enable")
        self.slot_override_en = Signal(name="slot_override_en")
        self.slot_override_mask = Signal(profile.slots, init=(1 << profile.slots) - 1, name="slot_override_mask")
        self.cal_drv = Signal(name="CAL_DRV")
        self.sync_out = Signal(name="SYNC_FPGA")
        self.user_led_n = Signal(init=1, name="USER_LED_N")

    def elaborate(self, platform) -> Module:
        m = Module()
        s = self.sub
        for name, mod in (
            ("pll", s.pll), ("clock_tree", s.clock_tree), ("clock_gate", s.clock_gate),
            ("safety", s.safety), ("cavitation", s.cavitation), ("pulser", s.pulser),
            ("rx_bank", s.rx_bank), ("dc_cal", s.dc_cal), ("matched_filter", s.matched_filter),
            ("scanner", s.scanner), ("doppler", s.doppler), ("sensor_hub", s.sensor_hub),
            ("telemetry", s.telemetry), ("hyperram", s.hyperram), ("spi_flash", s.spi_flash),
            ("mdio", s.mdio), ("framer", s.framer), ("rgmii_tx", s.rgmii_tx),
            ("rgmii_rx", s.rgmii_rx), ("control", s.control), ("ota", s.ota),
            ("reboot", s.reboot), ("self_test", s.self_test), ("scheduler", s.scheduler),
        ):
            m.submodules[name] = mod

        self._wire_safety_and_slots(m)
        self._wire_tx_and_dsp(m)
        self._wire_ota_and_comms(m)
        m.d.comb += self.user_led_n.eq(~(s.safety.tx_inhibit | s.clock_tree.timestamp_us[19]))
        return m

    def _wire_safety_and_slots(self, m: Module) -> None:
        s = self.sub
        sens = s.safety_sensors
        vpp_target = Signal(9)
        with m.If(s.cavitation.cavitation_detected):
            m.d.comb += vpp_target.eq(s.cavitation.recommended_vpp)
        with m.Else():
            m.d.comb += vpp_target.eq(s.control.tx_vpp)

        m.d.comb += [
            sens.ovp.hv_trip_n.eq(self.hv_trip_n),
            sens.submersion.sub_osc.eq(self.sub_osc),
            sens.over_temp.pulser_temp_raw.eq(s.telemetry.adc_raw),
            sens.leak.hum_int_n.eq(self.hum_int),
            sens.ota.ota_active.eq(s.ota.ota_active),
            s.safety.rearm.eq(self.rearm_hv | s.control.rearm_hv_pulse),
            s.safety.requested_vpp.eq(vpp_target),
            s.safety.hv_bst_req.eq(s.scheduler.hv_bst_req),
            s.safety.ping_strobe.eq(s.scheduler.ping_strobe),
            s.cavitation.active_vpp.eq(s.safety.active_vpp),
            s.cavitation.clear_flag.eq(s.control.rearm_hv_pulse),
        ]
        active_mask = Signal(self.profile.slots)
        with m.If(self.slot_override_en):
            m.d.comb += active_mask.eq(self.slot_override_mask)
        with m.Else():
            m.d.comb += active_mask.eq(s.sensor_hub.slot_present_mask)

        m.d.comb += [
            s.clock_gate.slot_enable_mask.eq(active_mask),
            s.rx_bank.slot_enable_mask.eq(active_mask),
            s.rx_bank.capture_arm.eq(s.scheduler.rx_arm | s.self_test.busy),
            s.rx_bank.init_cfg_req.eq(s.scheduler.adc_init_req),
            s.self_test.start.eq(s.scheduler.adc_init_req),
            s.self_test.sample_valid.eq(s.dc_cal.out_valid),
            s.self_test.sample_last.eq(s.dc_cal.out_last),
            s.self_test.sample_i.eq(s.dc_cal.out_i),
            s.self_test.sample_q.eq(s.dc_cal.out_q),
            self.cal_drv.eq(s.self_test.cal_drv),
            s.scheduler.safety_inhibit.eq(s.safety.tx_inhibit),
            s.scheduler.probe_done.eq(s.sensor_hub.probe_done),
            s.scheduler.slot_present_mask.eq(active_mask),
            s.scheduler.tx_done.eq(s.pulser.done),
            s.scheduler.rx_blanking.eq(s.pulser.rx_blanking),
            s.scheduler.jitter_cycles.eq(s.pulser.jitter_cycles),
            s.scheduler.framer_busy.eq(s.framer.busy),
            s.sensor_hub.probe_start.eq(s.scheduler.probe_start),
            s.telemetry.poll_start.eq(s.scheduler.ping_strobe & ~s.sensor_hub.probe_start),
        ]

    def _wire_tx_and_dsp(self, m: Module) -> None:
        s = self.sub
        m.d.comb += [
            s.pulser.start.eq(s.scheduler.tx_start),
            s.pulser.safety_inhibit.eq(s.safety.tx_inhibit),
            s.pulser.waveform_sel.eq(s.control.waveform_mode),
            s.pulser.jitter_step.eq(s.scheduler.jitter_step),
            self.sync_out.eq(s.scheduler.adc_init_req),
            s.dc_cal.in_valid.eq(s.rx_bank.out_valid),
            s.dc_cal.in_last.eq(s.rx_bank.out_last),
            s.dc_cal.in_ch.eq(s.rx_bank.out_ch),
            s.dc_cal.in_i.eq(s.rx_bank.out_i),
            s.dc_cal.in_q.eq(s.rx_bank.out_q),
            s.matched_filter.in_valid.eq(s.dc_cal.out_valid & self.fir_enable),
            s.matched_filter.in_i.eq(s.dc_cal.out_i),
            s.matched_filter.in_q.eq(s.dc_cal.out_q),
            s.scanner.ch_wr_en.eq(
                (self.fir_enable & s.matched_filter.out_valid) | (~self.fir_enable & s.dc_cal.out_valid)
            ),
            s.scanner.ch_wr_addr.eq(s.dc_cal.out_ch),
            s.scanner.scan_start.eq(s.dc_cal.out_valid & s.dc_cal.out_last & ~s.self_test.busy),
            s.scanner.active_channels.eq(s.rx_bank.active_channel_count),
        ]
        with m.If(self.fir_enable):
            m.d.comb += [s.scanner.ch_wr_i.eq(s.matched_filter.out_i), s.scanner.ch_wr_q.eq(s.matched_filter.out_q)]
        with m.Else():
            m.d.comb += [s.scanner.ch_wr_i.eq(s.dc_cal.out_i), s.scanner.ch_wr_q.eq(s.dc_cal.out_q)]

        # Track previous beam sample for 2-pulse Slow-Time Doppler & Cavitation Guard
        prev_i = Signal(signed(16))
        prev_q = Signal(signed(16))
        with m.If(s.scanner.beam_valid):
            m.d.sync += [prev_i.eq(s.scanner.beam_sum_i[4:20].as_signed()), prev_q.eq(s.scanner.beam_sum_q[4:20].as_signed())]
        m.d.comb += [
            s.doppler.in_valid.eq(s.scanner.beam_valid),
            s.doppler.cur_i.eq(s.scanner.beam_sum_i[4:20].as_signed()),
            s.doppler.cur_q.eq(s.scanner.beam_sum_q[4:20].as_signed()),
            s.doppler.prev_i.eq(prev_i),
            s.doppler.prev_q.eq(prev_q),
            s.cavitation.ping_eval.eq(s.scanner.beam_last),
            s.cavitation.echo_energy.eq(s.scanner.beam_mag),
        ]

    def _wire_ota_and_comms(self, m: Module) -> None:
        s = self.sub
        m.d.comb += [
            s.control.rx_frame_ok.eq(s.rgmii_rx.frame_ok),
            s.control.rx_msg_type.eq(s.rgmii_rx.msg_type),
            s.control.rx_seq.eq(s.rgmii_rx.sequence),
            s.control.rx_pl_valid.eq(s.rgmii_rx.pl_valid),
            s.control.rx_pl_byte.eq(s.rgmii_rx.pl_byte),
            s.control.rx_pl_index.eq(s.rgmii_rx.pl_index),
            s.ota.rx_frame_ok.eq(s.rgmii_rx.frame_ok),
            s.ota.rx_msg_type.eq(s.rgmii_rx.msg_type),
            s.ota.rx_seq.eq(s.rgmii_rx.sequence),
            s.ota.rx_opcode.eq(s.rgmii_rx.ota_opcode),
            s.ota.rx_addr.eq(s.rgmii_rx.ota_addr),
            s.ota.rx_len.eq(s.rgmii_rx.ota_len),
            s.ota.rx_crc32.eq(s.rgmii_rx.ota_crc32),
            s.ota.rx_pl_valid.eq(s.rgmii_rx.pl_valid),
            s.ota.rx_pl_byte.eq(s.rgmii_rx.pl_byte),
            s.ota.rx_pl_index.eq(s.rgmii_rx.pl_index),
            s.spi_flash.req_valid.eq(s.ota.fl_req_valid),
            s.spi_flash.req_op.eq(s.ota.fl_req_op),
            s.spi_flash.req_addr.eq(s.ota.fl_req_addr),
            s.spi_flash.req_len.eq(s.ota.fl_req_len),
            s.spi_flash.wr_byte.eq(s.ota.fl_wr_byte),
            s.ota.fl_wr_next.eq(s.spi_flash.wr_next),
            s.ota.fl_rd_valid.eq(s.spi_flash.rd_valid),
            s.ota.fl_rd_byte.eq(s.spi_flash.rd_byte),
            s.ota.fl_done.eq(s.spi_flash.done),
            s.ota.fl_guard_fault.eq(s.spi_flash.guard_fault),
            s.reboot.reboot_req.eq(s.ota.reboot_req),
            s.reboot.tx_busy.eq(s.framer.busy),
        ]

        beam_snap = Signal(32)
        with m.If(s.scanner.beam_valid):
            m.d.sync += beam_snap.eq((s.doppler.is_moving << 31) | (s.scanner.beam_index << 16) | s.scanner.beam_mag)
            m.d.comb += [
                s.hyperram.req_valid.eq(1),
                s.hyperram.req_write.eq(1),
                s.hyperram.req_addr.eq((s.scheduler.ping_sequence[:19] << 7) | s.scanner.beam_index),
                s.hyperram.req_wdata.eq(s.scanner.beam_mag),
            ]

        pl_idx = Signal(2)
        ota_reply = s.ota.ack_pulse | s.ota.err_pulse
        with m.If(ota_reply):
            m.d.comb += [
                s.framer.start.eq(1),
                s.framer.msg_type.eq(6 * s.ota.ack_pulse + 7 * s.ota.err_pulse),
                s.framer.sequence.eq(s.ota.resp_seq),
                s.framer.payload_len.eq(0),
                s.rgmii_tx.udp_payload_len.eq(28),
            ]
        with m.Elif(s.control.ack_pulse):
            m.d.comb += [
                s.framer.start.eq(1),
                s.framer.msg_type.eq(6),
                s.framer.sequence.eq(s.control.resp_seq),
                s.framer.payload_len.eq(0),
                s.rgmii_tx.udp_payload_len.eq(28),
            ]
        with m.Else():
            m.d.comb += [
                s.framer.start.eq(s.scheduler.framer_start & ~s.ota.ota_active),
                s.framer.msg_type.eq(1),
                s.framer.sequence.eq(s.scheduler.ping_sequence),
                s.framer.payload_len.eq(4),
                s.rgmii_tx.udp_payload_len.eq(32),
            ]

        m.d.comb += [
            s.framer.timestamp_us.eq(s.clock_tree.timestamp_us),
            s.framer.payload_valid.eq(1),
            s.framer.payload_byte.eq((beam_snap >> (pl_idx * 8))[:8]),
            s.rgmii_tx.in_valid.eq(s.framer.out_valid),
            s.framer.out_ready.eq(s.rgmii_tx.in_ready),
            s.rgmii_tx.in_last.eq(s.framer.out_last),
            s.rgmii_tx.in_byte.eq(s.framer.out_byte),
        ]
        with m.If(s.framer.payload_ready):
            m.d.sync += pl_idx.eq(pl_idx + 1)


class SonarGatewareBuilder:
    """Fluent DI Builder constructing 32ch or 128ch Colorlight i9 sonar gateware."""

    def __init__(self, channels: int = 32) -> None:
        self._channels = channels
        self._clock_plan = ClockPlan()
        self._tx_limits = TxLimits()
        self._safety_thresholds = SafetyThresholds()
        self._timings = SchedulerTimings()
        self._extra_interlocks: list[ISafetyInterlock] = []
        self._extra_waveforms: list[IWaveformStrategy] = []
        self._beamformer: IBeamformerStrategy | None = None
        self._use_usrmclk = False
        self._use_hard_pll = False

    def with_channels(self, channels: int) -> SonarGatewareBuilder:
        self._channels = channels
        return self

    def with_clock_plan(self, plan: ClockPlan) -> SonarGatewareBuilder:
        self._clock_plan = plan
        return self

    def with_tx_limits(self, limits: TxLimits) -> SonarGatewareBuilder:
        self._tx_limits = limits
        return self

    def with_safety_thresholds(self, thresholds: SafetyThresholds) -> SonarGatewareBuilder:
        self._safety_thresholds = thresholds
        return self

    def with_timings(self, timings: SchedulerTimings) -> SonarGatewareBuilder:
        self._timings = timings
        return self

    def with_usrmclk(self, enable: bool = True) -> SonarGatewareBuilder:
        self._use_usrmclk = enable
        return self

    def with_hard_pll(self, enable: bool = True) -> SonarGatewareBuilder:
        self._use_hard_pll = enable
        return self

    def with_extra_interlock(self, interlock: ISafetyInterlock) -> SonarGatewareBuilder:
        self._extra_interlocks.append(interlock)
        return self

    def with_extra_waveform(self, waveform: IWaveformStrategy) -> SonarGatewareBuilder:
        self._extra_waveforms.append(waveform)
        return self

    def with_beamformer(self, beamformer: IBeamformerStrategy) -> SonarGatewareBuilder:
        self._beamformer = beamformer
        return self

    def build_core(self) -> SonarCore:
        profile = BoardProfileFactory.create(self._channels)
        sensors = SafetySensors(
            ovp=HardwareOvpInterlock(bit_index=0),
            submersion=SubmersionInterlock(self._safety_thresholds, bit_index=1),
            over_temp=OverTempInterlock(self._safety_thresholds, bit_index=2),
            leak=LeakHumidityInterlock(bit_index=3),
            ota=OtaActiveInterlock(bit_index=4),
        )
        interlocks: list[ISafetyInterlock] = [
            sensors.ovp, sensors.submersion, sensors.over_temp, sensors.leak, sensors.ota,
            *self._extra_interlocks,
        ]
        waveforms: list[IWaveformStrategy] = [CwBurstStrategy(), LfmChirpStrategy(), *self._extra_waveforms]
        bf = self._beamformer or BistaticDasBeamformerRtl()

        subsystems = SonarSubsystems(
            pll=Ecp5Pll98M(use_hard_pll=self._use_hard_pll),
            clock_tree=ClockTree(self._clock_plan),
            clock_gate=ClockGatePolicyFactory.create(profile.slots, profile.has_per_slot_clk_gate),
            safety=CompositeSafetySupervisor(interlocks, self._tx_limits),
            safety_sensors=sensors,
            cavitation=CavitationGuard(),
            pulser=TxPulserController(waveforms, self._tx_limits),
            rx_bank=RxSlotBank(slots=profile.slots),
            dc_cal=DcCalStage(),
            matched_filter=MatchedFilterFir(taps=8),
            beamformer=bf,
            scanner=MultiBeamScanner(bf, max_channels=profile.channels, max_beams=16),
            doppler=SlowTimeDopplerEngine(),
            sensor_hub=SensorHub(slots=profile.slots),
            telemetry=TelemetryPoller(),
            hyperram=HyperRamController(),
            spi_flash=W25q64FlashController(use_usrmclk=self._use_usrmclk),
            mdio=MdioController(),
            framer=Fls1Framer(),
            rgmii_tx=RgmiiUdpTransmitter(),
            rgmii_rx=RgmiiUdpReceiver(),
            control=ControlDispatcher(),
            ota=OtaUpdater(),
            reboot=Ecp5RebootController(),
            self_test=BootSelfTest(),
            scheduler=PingScheduler(self._timings),
        )
        return SonarCore(profile=profile, subsystems=subsystems)

    def build_ecp5_top(self):
        from ..platform.ecp5_wrapper import Ecp5CarrierTop

        return Ecp5CarrierTop(self.build_core())
