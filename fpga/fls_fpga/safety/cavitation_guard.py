"""TX cavitation guard (ADR-0021): steps drive back 20 V when echo stops scaling with TX Vpp."""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal


class CavitationGuard(Elaboratable):
    """Detects TX cavitation saturation when Vpp increases (>= +20 V) without proportional echo growth."""

    def __init__(self, step_back_v: int = 20, min_vpp: int = 50) -> None:
        self.step_back_v = step_back_v
        self.min_vpp = min_vpp

        self.ping_eval = Signal(name="cav_ping_eval")
        self.active_vpp = Signal(9, name="cav_active_vpp")
        self.echo_energy = Signal(32, name="cav_echo_energy")
        self.clear_flag = Signal(name="cav_clear")

        self.cavitation_detected = Signal(name="cav_detected")
        self.recommended_vpp = Signal(9, init=100, name="cav_rec_vpp")

    def elaborate(self, platform) -> Module:
        m = Module()
        has_prev = Signal()
        prev_vpp = Signal(9)
        prev_energy = Signal(32)

        with m.If(self.clear_flag):
            m.d.sync += [self.cavitation_detected.eq(0), has_prev.eq(0)]

        with m.If(self.ping_eval):
            vpp_rose = has_prev & (self.active_vpp >= prev_vpp + self.step_back_v)
            # Expect >= +25% energy rise when Vpp increases by >= 20 V; stagnation indicates cavitation
            expected_min = prev_energy + (prev_energy >> 2)
            stagnated = (prev_energy != 0) & (self.echo_energy < expected_min)

            with m.If(vpp_rose & stagnated):
                m.d.sync += self.cavitation_detected.eq(1)
                with m.If(self.active_vpp > self.min_vpp + self.step_back_v):
                    m.d.sync += self.recommended_vpp.eq(self.active_vpp - self.step_back_v)
                with m.Else():
                    m.d.sync += self.recommended_vpp.eq(self.min_vpp)
            with m.Else():
                m.d.sync += self.recommended_vpp.eq(self.active_vpp)

            m.d.sync += [has_prev.eq(1), prev_vpp.eq(self.active_vpp), prev_energy.eq(self.echo_energy)]

        return m
