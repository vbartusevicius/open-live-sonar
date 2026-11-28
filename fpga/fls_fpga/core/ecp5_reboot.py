"""Graceful ECP5 OTA reboot controller delaying reconfiguration until the final UDP ACK drains."""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal


class Ecp5RebootController(Elaboratable):
    """Waits ack_drain_cycles after verified OTA REBOOT before asserting reconfig_trigger."""

    def __init__(self, ack_drain_cycles: int = 256) -> None:
        self.ack_drain_cycles = max(2, ack_drain_cycles)
        self.reboot_req = Signal(name="rb_req")
        self.tx_busy = Signal(name="rb_tx_busy")

        self.reboot_pending = Signal(name="rb_pending")
        self.reconfig_trigger = Signal(name="rb_reconfig_trigger")

    def elaborate(self, platform) -> Module:
        m = Module()
        cnt = Signal(range(self.ack_drain_cycles + 1))

        with m.FSM(name="reboot_fsm"):
            with m.State("IDLE"):
                m.d.comb += [self.reboot_pending.eq(0), self.reconfig_trigger.eq(0)]
                with m.If(self.reboot_req):
                    m.d.sync += cnt.eq(self.ack_drain_cycles)
                    m.next = "DRAIN_ACK"

            with m.State("DRAIN_ACK"):
                m.d.comb += [self.reboot_pending.eq(1), self.reconfig_trigger.eq(0)]
                with m.If(~self.tx_busy):
                    with m.If(cnt == 0):
                        m.next = "TRIGGER"
                    with m.Else():
                        m.d.sync += cnt.eq(cnt - 1)

            with m.State("TRIGGER"):
                m.d.comb += [self.reboot_pending.eq(1), self.reconfig_trigger.eq(1)]

        return m
