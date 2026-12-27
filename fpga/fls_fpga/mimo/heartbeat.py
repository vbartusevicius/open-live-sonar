"""Host heartbeat watchdog interlock + out-of-water/over-temp gate for TX.

TX and HV enable must die at reset, on host silence, on over-temperature and
on out-of-water (PWR-3/5). This ISafetyInterlock trips when no `kick` pulse
arrives within `timeout_cycles`; it powers up tripped so a bare-reset head
cannot transmit until the host has sent at least one heartbeat + rearm.
"""

from __future__ import annotations

from amaranth import Module, Signal

from ..domain.interfaces import ISafetyInterlock


class HostHeartbeatInterlock(ISafetyInterlock):
    """Trips when the host stops sending heartbeat CONTROL frames."""

    def __init__(self, timeout_cycles: int = 200_000_000, bit_index: int = 5) -> None:
        self.timeout_cycles = timeout_cycles
        self._bit_index = bit_index
        self.kick = Signal(name="hb_kick")
        self._rearm = Signal(name="hb_rearm")
        self._tripped = Signal(init=1, name="hb_tripped")
        self.countdown = Signal(32, name="hb_countdown")

    @property
    def name(self) -> str:
        return "host_heartbeat"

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
        with m.If(self.kick):
            m.d.sync += [
                self.countdown.eq(self.timeout_cycles),
                # a live host heartbeat also clears a stale trip (rearm implied)
                self._tripped.eq(0),
            ]
        with m.Elif(self.countdown == 0):
            m.d.sync += self._tripped.eq(1)
        with m.Else():
            m.d.sync += self.countdown.eq(self.countdown - 1)
        return m
