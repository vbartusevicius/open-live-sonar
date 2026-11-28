"""Composable hardware safety interlocks (OCP / Liskov-substitutable ISafetyInterlock)."""

from __future__ import annotations

from amaranth import Module, Signal

from ..domain.interfaces import ISafetyInterlock
from ..domain.value_objects import SafetyThresholds


class HardwareOvpInterlock(ISafetyInterlock):
    """Sticky latch on active-low HV_TRIP_N (±110 V U62 hardware OVP); requires explicit rearm."""

    def __init__(self, bit_index: int = 0) -> None:
        self._bit_index = bit_index
        self.hv_trip_n = Signal(init=1, name="hv_trip_n")
        self._rearm = Signal(name="rearm")
        self._tripped = Signal(name="ovp_tripped")

    @property
    def name(self) -> str:
        return "hv_ovp"

    @property
    def bit_index(self) -> int:
        return self._bit_index

    @property
    def tripped(self) -> Signal:
        return self._tripped

    @property
    def rearm(self) -> Signal:
        return self._rearm

    def elaborate(self, platform) -> Module:
        m = Module()
        s0 = Signal(init=1)
        s1 = Signal(init=1)
        m.d.sync += [s0.eq(self.hv_trip_n), s1.eq(s0)]
        with m.If(~s1):
            m.d.sync += self._tripped.eq(1)
        with m.Elif(self._rearm):
            m.d.sync += self._tripped.eq(0)
        return m


class SubmersionInterlock(ISafetyInterlock):
    """Counts J8/U53 SUB_OSC edges per window: ~85 kHz submerged (OK), ~250 kHz air or 0 Hz fault -> inhibit."""

    def __init__(self, thresholds: SafetyThresholds | None = None, bit_index: int = 1) -> None:
        self.thresholds = thresholds or SafetyThresholds()
        self._bit_index = bit_index
        self.sub_osc = Signal(name="sub_osc")
        self._rearm = Signal(name="rearm")
        # Fail-safe init=1: TX remains inhibited until a full wet window is measured
        self._tripped = Signal(init=1, name="dry_tripped")
        self.measured_edges = Signal(16, name="measured_edges")

    @property
    def name(self) -> str:
        return "submersion"

    @property
    def bit_index(self) -> int:
        return self._bit_index

    @property
    def tripped(self) -> Signal:
        return self._tripped

    @property
    def rearm(self) -> Signal:
        return self._rearm

    def elaborate(self, platform) -> Module:
        m = Module()
        win_max = self.thresholds.submersion_window_cycles
        wet_max = self.thresholds.submersion_max_wet_edges

        s0 = Signal()
        s1 = Signal()
        s2 = Signal()
        m.d.sync += [s0.eq(self.sub_osc), s1.eq(s0), s2.eq(s1)]
        rising = s1 & ~s2

        win_cnt = Signal(range(win_max))
        edge_cnt = Signal(16)
        with m.If(win_cnt == win_max - 1):
            final_edges = edge_cnt + rising
            m.d.sync += [
                win_cnt.eq(0),
                edge_cnt.eq(0),
                self.measured_edges.eq(final_edges),
                # Zero edges indicates open/shorted U53 foil -> fail safe to inhibited
                self._tripped.eq((final_edges == 0) | (final_edges >= wet_max)),
            ]
        with m.Else():
            m.d.sync += win_cnt.eq(win_cnt + 1)
            with m.If(rising & (edge_cnt != 0xFFFF)):
                m.d.sync += edge_cnt.eq(edge_cnt + 1)
        return m


class OverTempInterlock(ISafetyInterlock):
    """Inhibits TX when pulser NTC ADC reading meets or exceeds max_pulser_temp_raw (PWR-3)."""

    def __init__(self, thresholds: SafetyThresholds | None = None, bit_index: int = 2) -> None:
        self.thresholds = thresholds or SafetyThresholds()
        self._bit_index = bit_index
        self.pulser_temp_raw = Signal(16, name="pulser_temp_raw")
        self._rearm = Signal(name="rearm")
        self._tripped = Signal(name="overtemp_tripped")

    @property
    def name(self) -> str:
        return "over_temp"

    @property
    def bit_index(self) -> int:
        return self._bit_index

    @property
    def tripped(self) -> Signal:
        return self._tripped

    @property
    def rearm(self) -> Signal:
        return self._rearm

    def elaborate(self, platform) -> Module:
        m = Module()
        m.d.sync += self._tripped.eq(self.pulser_temp_raw >= self.thresholds.max_pulser_temp_raw)
        return m


class LeakHumidityInterlock(ISafetyInterlock):
    """Latches internal housing leak/condensation alarm from U54 HDC2080 HUM_INT until rearm."""

    def __init__(self, bit_index: int = 3) -> None:
        self._bit_index = bit_index
        self.hum_int_n = Signal(init=1, name="hum_int_n")
        self._rearm = Signal(name="rearm")
        self._tripped = Signal(name="leak_tripped")

    @property
    def name(self) -> str:
        return "leak_humidity"

    @property
    def bit_index(self) -> int:
        return self._bit_index

    @property
    def tripped(self) -> Signal:
        return self._tripped

    @property
    def rearm(self) -> Signal:
        return self._rearm

    def elaborate(self, platform) -> Module:
        m = Module()
        s0 = Signal(init=1)
        s1 = Signal(init=1)
        m.d.sync += [s0.eq(self.hum_int_n), s1.eq(s0)]
        with m.If(~s1):
            m.d.sync += self._tripped.eq(1)
        with m.Elif(self._rearm):
            m.d.sync += self._tripped.eq(0)
        return m
