"""Per-slot star-clock gating policies (32ch static vs 128ch active-low Hi-Z gating)."""

from __future__ import annotations

from amaranth import Module, Signal

from ..domain.interfaces import IClockGatePolicy


class StaticClockGate(IClockGatePolicy):
    """32-ch carrier policy: single populated slot is permanently clock-enabled."""

    def __init__(self) -> None:
        self._slot_enable_mask = Signal(1, init=1, name="slot_enable_mask")
        self._clk_en_n = Signal(1, init=0, name="clk_en_n")

    @property
    def slot_enable_mask(self) -> Signal:
        return self._slot_enable_mask

    @property
    def clk_en_n(self) -> Signal:
        return self._clk_en_n

    def elaborate(self, platform) -> Module:
        m = Module()
        m.d.comb += self._clk_en_n.eq(0)
        return m


class PerSlotClockGate(IClockGatePolicy):
    """128-ch carrier-128 policy: drives active-low S1..S4_CLK_EN_N so empty slots stay silent Hi-Z."""

    def __init__(self, slots: int = 4) -> None:
        if slots < 1 or slots > 4:
            raise ValueError("slots must be in 1..4")
        self.slots = slots
        self._slot_enable_mask = Signal(slots, init=0, name="slot_enable_mask")
        self._clk_en_n = Signal(slots, init=(1 << slots) - 1, name="clk_en_n")

    @property
    def slot_enable_mask(self) -> Signal:
        return self._slot_enable_mask

    @property
    def clk_en_n(self) -> Signal:
        return self._clk_en_n

    def elaborate(self, platform) -> Module:
        m = Module()
        m.d.sync += self._clk_en_n.eq(~self._slot_enable_mask)
        return m


class ClockGatePolicyFactory:
    @staticmethod
    def create(slots: int, has_per_slot_gate: bool) -> IClockGatePolicy:
        if has_per_slot_gate:
            return PerSlotClockGate(slots=slots)
        return StaticClockGate()
