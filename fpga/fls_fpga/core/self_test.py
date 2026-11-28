"""Boot self-test (SW-2): per-channel CAL_DRV continuity and idle noise-floor checker."""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal, signed


class BootSelfTest(Elaboratable):
    """Pulses 1 pF CAL_DRV injection and verifies every active RX channel responds within bounds (SW-2)."""

    def __init__(self, min_cal_amp: int = 200, max_noise_amp: int = 150) -> None:
        self.min_cal_amp = min_cal_amp
        self.max_noise_amp = max_noise_amp

        self.start = Signal(name="st_start")
        self.sample_valid = Signal(name="st_sample_valid")
        self.sample_last = Signal(name="st_sample_last")
        self.sample_i = Signal(signed(16), name="st_sample_i")
        self.sample_q = Signal(signed(16), name="st_sample_q")

        self.cal_drv = Signal(name="st_cal_drv")
        self.busy = Signal(name="st_busy")
        self.done = Signal(name="st_done")
        self.passed = Signal(name="st_passed")
        self.fault_count = Signal(8, name="st_fault_count")

    def elaborate(self, platform) -> Module:
        m = Module()
        abs_i = Signal(16)
        abs_q = Signal(16)
        amp = Signal(17)
        with m.If(self.sample_i < 0):
            m.d.comb += abs_i.eq((-self.sample_i)[:16])
        with m.Else():
            m.d.comb += abs_i.eq(self.sample_i[:16])
        with m.If(self.sample_q < 0):
            m.d.comb += abs_q.eq((-self.sample_q)[:16])
        with m.Else():
            m.d.comb += abs_q.eq(self.sample_q[:16])
        m.d.comb += amp.eq(abs_i + abs_q)

        faults = Signal(8)

        with m.FSM(name="selftest_fsm"):
            with m.State("IDLE"):
                m.d.comb += [self.busy.eq(0), self.cal_drv.eq(0)]
                with m.If(self.start):
                    m.d.sync += [faults.eq(0), self.done.eq(0), self.passed.eq(0)]
                    m.next = "NOISE_CHECK"

            with m.State("NOISE_CHECK"):
                # Phase 1: CAL_DRV low -> verify each active channel stays below max_noise_amp
                m.d.comb += [self.busy.eq(1), self.cal_drv.eq(0)]
                with m.If(self.sample_valid):
                    with m.If(amp > self.max_noise_amp):
                        m.d.sync += faults.eq(faults + 1)
                    with m.If(self.sample_last):
                        m.next = "CAL_CHECK"

            with m.State("CAL_CHECK"):
                # Phase 2: CAL_DRV high -> verify each active channel sees >= min_cal_amp (continuity)
                m.d.comb += [self.busy.eq(1), self.cal_drv.eq(1)]
                with m.If(self.sample_valid):
                    fail_now = amp < self.min_cal_amp
                    next_faults = faults + fail_now
                    m.d.sync += faults.eq(next_faults)
                    with m.If(self.sample_last):
                        m.d.sync += [
                            self.fault_count.eq(next_faults),
                            self.passed.eq(next_faults == 0),
                            self.done.eq(1),
                        ]
                        m.next = "IDLE"

        return m
