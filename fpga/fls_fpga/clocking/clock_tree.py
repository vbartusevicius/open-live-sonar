"""Single-clock coherent timing generator locked to carrier 16.384 MHz TCXO (ADR-0021/0036)."""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal

from ..domain.value_objects import ClockPlan


class ClockTree(Elaboratable):
    """Generates coherent 2.048 MHz buck sync, 32.768 kHz IMU clk, 512 kHz Gray LO, and 1 MHz timestamp."""

    def __init__(self, plan: ClockPlan | None = None) -> None:
        self.plan = plan or ClockPlan()
        self.buck_sync_2m = Signal(name="buck_sync_2m")
        self.imu_clk32k = Signal(name="imu_clk32k")
        self.lo_s0 = Signal(name="lo_s0")
        self.lo_s1 = Signal(name="lo_s1")
        self.lo_phase = Signal(2, name="lo_phase")
        self.timestamp_us = Signal(64, name="timestamp_us")
        self.tick_1us = Signal(name="tick_1us")

    def elaborate(self, platform) -> Module:
        m = Module()
        buck_half = self.plan.buck_div // 2
        imu_half = self.plan.imu_div // 2
        lo_step = self.plan.lo_step_div

        buck_cnt = Signal(range(buck_half))
        with m.If(buck_cnt == buck_half - 1):
            m.d.sync += [buck_cnt.eq(0), self.buck_sync_2m.eq(~self.buck_sync_2m)]
        with m.Else():
            m.d.sync += buck_cnt.eq(buck_cnt + 1)

        imu_cnt = Signal(range(imu_half))
        with m.If(imu_cnt == imu_half - 1):
            m.d.sync += [imu_cnt.eq(0), self.imu_clk32k.eq(~self.imu_clk32k)]
        with m.Else():
            m.d.sync += imu_cnt.eq(imu_cnt + 1)

        # Gray-coded quadrature phases (00 -> 01 -> 11 -> 10) guarantee glitch-free CBT3253 switching
        lo_cnt = Signal(range(lo_step))
        with m.If(lo_cnt == lo_step - 1):
            m.d.sync += [lo_cnt.eq(0), self.lo_phase.eq(self.lo_phase + 1)]
        with m.Else():
            m.d.sync += lo_cnt.eq(lo_cnt + 1)

        with m.Switch(self.lo_phase):
            with m.Case(0):
                m.d.comb += [self.lo_s0.eq(0), self.lo_s1.eq(0)]
            with m.Case(1):
                m.d.comb += [self.lo_s0.eq(1), self.lo_s1.eq(0)]
            with m.Case(2):
                m.d.comb += [self.lo_s0.eq(1), self.lo_s1.eq(1)]
            with m.Case(3):
                m.d.comb += [self.lo_s0.eq(0), self.lo_s1.eq(1)]

        # Exact 1.000000 MHz Bresenham microsecond counter from 16.384 MHz (1000 / 16384 = 125 / 2048)
        us_acc = Signal(12)
        next_acc = Signal(13)
        m.d.comb += next_acc.eq(us_acc + 125)
        with m.If(next_acc >= 2048):
            m.d.comb += self.tick_1us.eq(1)
            m.d.sync += [us_acc.eq(next_acc - 2048), self.timestamp_us.eq(self.timestamp_us + 1)]
        with m.Else():
            m.d.comb += self.tick_1us.eq(0)
            m.d.sync += us_acc.eq(next_acc)

        return m
