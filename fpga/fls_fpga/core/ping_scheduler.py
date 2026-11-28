"""Deterministic PingScheduler FSM coordinating boot slot probe, ADC init, TX, RX, and FLS1 streaming."""

from __future__ import annotations

from dataclasses import dataclass

from amaranth import Elaboratable, Module, Signal


@dataclass(frozen=True)
class SchedulerTimings:
    hv_charge_cycles: int = 32
    rx_window_cycles: int = 512
    inter_ping_cycles: int = 16


class PingScheduler(Elaboratable):
    """Explicit state machine driving one coherent sonar ping cycle with safety-first fault lockout."""

    def __init__(self, timings: SchedulerTimings | None = None) -> None:
        self.timings = timings or SchedulerTimings()

        # Inputs from subsystems
        self.run_enable = Signal(init=1, name="sched_run_en")
        self.safety_inhibit = Signal(name="sched_safety_inhibit")
        self.probe_done = Signal(name="sched_probe_done")
        self.slot_present_mask = Signal(4, name="sched_slot_present_mask")
        self.tx_done = Signal(name="sched_tx_done")
        self.rx_blanking = Signal(name="sched_rx_blanking")
        self.jitter_cycles = Signal(10, name="sched_jitter_cycles")
        self.framer_busy = Signal(name="sched_framer_busy")

        # Control outputs to subsystems
        self.probe_start = Signal(name="sched_probe_start")
        self.adc_init_req = Signal(name="sched_adc_init_req")
        self.hv_bst_req = Signal(name="sched_hv_bst_req")
        self.jitter_step = Signal(name="sched_jitter_step")
        self.tx_start = Signal(name="sched_tx_start")
        self.ping_strobe = Signal(name="sched_ping_strobe")
        self.rx_arm = Signal(name="sched_rx_arm")
        self.framer_start = Signal(name="sched_framer_start")
        self.ping_sequence = Signal(32, name="sched_ping_seq")
        self.state_code = Signal(4, name="sched_state_code")

    def elaborate(self, platform) -> Module:
        m = Module()
        timer = Signal(16)
        probed = Signal()

        m.d.sync += [
            self.probe_start.eq(0),
            self.adc_init_req.eq(0),
            self.jitter_step.eq(0),
            self.tx_start.eq(0),
            self.ping_strobe.eq(0),
            self.framer_start.eq(0),
        ]

        with m.FSM(name="ping_sched_fsm"):
            with m.State("BOOT_PROBE"):
                m.d.comb += self.state_code.eq(0)
                with m.If(~probed):
                    m.d.sync += [self.probe_start.eq(1), probed.eq(1)]
                with m.Elif(self.probe_done):
                    m.d.sync += self.adc_init_req.eq(1)
                    m.next = "INIT_ADCS"

            with m.State("INIT_ADCS"):
                m.d.comb += self.state_code.eq(1)
                m.d.sync += timer.eq(self.timings.inter_ping_cycles)
                m.next = "IDLE"

            with m.State("IDLE"):
                m.d.comb += [self.state_code.eq(2), self.hv_bst_req.eq(0), self.rx_arm.eq(0)]
                with m.If(self.safety_inhibit):
                    m.next = "FAULT_LOCKOUT"
                with m.Elif(self.run_enable & (self.slot_present_mask != 0)):
                    with m.If(timer == 0):
                        m.d.sync += [
                            timer.eq(self.timings.hv_charge_cycles),
                            self.ping_strobe.eq(1),
                            self.jitter_step.eq(1),
                        ]
                        m.next = "HV_CHARGE"
                    with m.Else():
                        m.d.sync += timer.eq(timer - 1)

            with m.State("HV_CHARGE"):
                m.d.comb += [self.state_code.eq(3), self.hv_bst_req.eq(1)]
                with m.If(self.safety_inhibit):
                    m.next = "FAULT_LOCKOUT"
                with m.Elif(timer == 0):
                    m.d.sync += timer.eq(self.jitter_cycles)
                    m.next = "JITTER_WAIT"
                with m.Else():
                    m.d.sync += timer.eq(timer - 1)

            with m.State("JITTER_WAIT"):
                m.d.comb += [self.state_code.eq(4), self.hv_bst_req.eq(1)]
                with m.If(self.safety_inhibit):
                    m.next = "FAULT_LOCKOUT"
                with m.Elif(timer == 0):
                    m.d.sync += self.tx_start.eq(1)
                    m.next = "TX_BURST"
                with m.Else():
                    m.d.sync += timer.eq(timer - 1)

            with m.State("TX_BURST"):
                m.d.comb += [self.state_code.eq(5), self.hv_bst_req.eq(0)]
                with m.If(self.safety_inhibit):
                    m.next = "FAULT_LOCKOUT"
                with m.Elif(self.tx_done):
                    m.next = "BLANKING"

            with m.State("BLANKING"):
                m.d.comb += [self.state_code.eq(6), self.hv_bst_req.eq(0)]
                with m.If(~self.rx_blanking):
                    m.d.sync += timer.eq(self.timings.rx_window_cycles)
                    m.next = "RX_ACQUIRE"

            with m.State("RX_ACQUIRE"):
                # HV boost strictly blanked during RX acquisition (R-EMI-1)
                m.d.comb += [self.state_code.eq(7), self.hv_bst_req.eq(0), self.rx_arm.eq(1)]
                with m.If(timer == 0):
                    m.d.sync += [self.framer_start.eq(1), self.ping_sequence.eq(self.ping_sequence + 1)]
                    m.next = "STREAM_FRAME"
                with m.Else():
                    m.d.sync += timer.eq(timer - 1)

            with m.State("STREAM_FRAME"):
                m.d.comb += [self.state_code.eq(8), self.hv_bst_req.eq(0)]
                with m.If(~self.framer_busy):
                    m.d.sync += timer.eq(self.timings.inter_ping_cycles)
                    m.next = "IDLE"

            with m.State("FAULT_LOCKOUT"):
                m.d.comb += [self.state_code.eq(9), self.hv_bst_req.eq(0), self.rx_arm.eq(0)]
                with m.If(~self.safety_inhibit):
                    m.d.sync += timer.eq(self.timings.inter_ping_cycles)
                    m.next = "IDLE"

        return m
