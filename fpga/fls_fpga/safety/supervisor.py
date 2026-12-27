"""CompositeSafetySupervisor aggregating ISafetyInterlock policies and TX Vpp slew limiting."""

from __future__ import annotations

from typing import Sequence

from amaranth import Elaboratable, Module, Signal

from ..domain.interfaces import ISafetyInterlock
from ..domain.value_objects import TxLimits


class CompositeSafetySupervisor(Elaboratable):
    """Combines pluggable ISafetyInterlock modules and enforces 50-200 Vpp clamp & <=20 V/ping ramp."""

    def __init__(
        self,
        interlocks: Sequence[ISafetyInterlock],
        tx_limits: TxLimits | None = None,
    ) -> None:
        if not interlocks:
            raise ValueError("CompositeSafetySupervisor requires at least one interlock")
        bits = [il.bit_index for il in interlocks]
        if len(bits) != len(set(bits)):
            raise ValueError("Duplicate safety interlock bit_index")
        self.interlocks = tuple(interlocks)
        self.tx_limits = tx_limits or TxLimits()

        self.hv_bst_req = Signal(name="hv_bst_req")
        self.rearm = Signal(name="rearm")
        self.requested_vpp = Signal(9, init=self.tx_limits.default_vpp, name="requested_vpp")
        self.ping_strobe = Signal(name="ping_strobe")

        self.tx_inhibit = Signal(name="tx_inhibit")
        self.hv_bst_en_safe = Signal(name="hv_bst_en_safe")
        self.trip_flags = Signal(8, name="trip_flags")
        self.active_vpp = Signal(9, init=self.tx_limits.default_vpp, name="active_vpp")

    def elaborate(self, platform) -> Module:
        m = Module()
        any_trip = Signal()
        trip_expr = 0
        for idx, il in enumerate(self.interlocks):
            m.submodules[f"il_{idx}_{il.name}"] = il
            m.d.comb += [
                il.rearm.eq(self.rearm),
                self.trip_flags[il.bit_index].eq(il.tripped),
            ]
            trip_expr = trip_expr | il.tripped

        # tx_inhibit registered: interlocks already latch their tripped
        # flags, so one extra sync cycle costs no safety margin but keeps a
        # multi-input OR + gating cone out of every downstream FSM input.
        # hv_bst_en_safe stays combinational: it is the pin-level boost
        # gate and must fall in the same cycle a trip asserts (OTA lockout).
        m.d.comb += any_trip.eq(trip_expr)
        m.d.sync += self.tx_inhibit.eq(any_trip)
        m.d.comb += self.hv_bst_en_safe.eq(self.hv_bst_req & ~any_trip)

        # Clamp requested TX Vpp to [min_vpp, max_vpp] and ramp at <= max_ramp_v_per_ping (ADR-0021)
        clamped = Signal(9)
        with m.If(self.requested_vpp < self.tx_limits.min_vpp):
            m.d.comb += clamped.eq(self.tx_limits.min_vpp)
        with m.Elif(self.requested_vpp > self.tx_limits.max_vpp):
            m.d.comb += clamped.eq(self.tx_limits.max_vpp)
        with m.Else():
            m.d.comb += clamped.eq(self.requested_vpp)

        step = self.tx_limits.max_ramp_v_per_ping
        with m.If(any_trip):
            m.d.sync += self.active_vpp.eq(self.tx_limits.min_vpp)
        with m.Elif(self.ping_strobe):
            with m.If(clamped > self.active_vpp + step):
                m.d.sync += self.active_vpp.eq(self.active_vpp + step)
            with m.Elif(clamped + step < self.active_vpp):
                m.d.sync += self.active_vpp.eq(self.active_vpp - step)
            with m.Else():
                m.d.sync += self.active_vpp.eq(clamped)

        return m
