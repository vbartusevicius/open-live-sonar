"""Modular 1..4-slot RX bank supporting 32ch (carrier) and 32/64/96/128ch (carrier-128)."""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal, signed

from .ads131m08_slot import Ads131m08SlotCapture


class RxSlotBank(Elaboratable):
    """Composes 1..4 Ads131m08SlotCapture units and serializes populated slots into one DSP stream."""

    def __init__(self, slots: int = 1) -> None:
        if slots not in (1, 4):
            raise ValueError("RxSlotBank supports 1 slot (32ch) or 4 slots (128ch modular)")
        self.slots = slots
        self.slot_enable_mask = Signal(slots, init=1, name="bank_slot_enable_mask")
        self.capture_arm = Signal(name="bank_capture_arm")
        self.init_cfg_req = Signal(name="bank_init_cfg_req")

        # Per-slot external SPI pins
        self.drdy_n = Signal(slots, init=(1 << slots) - 1, name="bank_drdy_n")
        self.dout_lanes = [Signal(8, name=f"bank_s{s}_dout") for s in range(slots)]
        self.cs_n = Signal(slots, init=(1 << slots) - 1, name="bank_cs_n")
        self.sclk = Signal(name="bank_sclk")
        self.din = Signal(name="bank_din")

        # Unified multi-slot stream (channel index 0..31 or 0..127)
        self.out_valid = Signal(name="bank_out_valid")
        self.out_ready = Signal(init=1, name="bank_out_ready")
        self.out_last = Signal(name="bank_out_last")
        self.out_ch = Signal(7, name="bank_out_ch")
        self.out_i = Signal(signed(16), name="bank_out_i")
        self.out_q = Signal(signed(16), name="bank_out_q")
        self.active_channel_count = Signal(8, name="active_channel_count")

        self.slot_units = [Ads131m08SlotCapture(slot_id=s) for s in range(slots)]

    def elaborate(self, platform) -> Module:
        m = Module()
        sclk_or = 0
        din_or = 0
        ch_count = 0

        for idx, unit in enumerate(self.slot_units):
            m.submodules[f"slot_{idx}"] = unit
            m.d.comb += [
                unit.slot_enable.eq(self.slot_enable_mask[idx]),
                unit.capture_arm.eq(self.capture_arm),
                unit.init_cfg_req.eq(self.init_cfg_req),
                unit.drdy_n.eq(self.drdy_n[idx]),
                unit.dout.eq(self.dout_lanes[idx]),
                self.cs_n[idx].eq(unit.cs_n),
            ]
            sclk_or = sclk_or | unit.sclk
            din_or = din_or | unit.din
            ch_count = ch_count + (unit.slot_enable * 32)

        m.d.comb += [
            self.sclk.eq(sclk_or),
            self.din.eq(din_or),
            self.active_channel_count.eq(ch_count),
        ]

        # Deterministic slot-order arbitration across populated slots
        cur_slot = Signal(range(max(2, self.slots)))
        highest_enabled = Signal(range(max(2, self.slots)))
        for idx in range(self.slots):
            with m.If(self.slot_enable_mask[idx]):
                m.d.comb += highest_enabled.eq(idx)

        for idx, unit in enumerate(self.slot_units):
            is_sel = cur_slot == idx
            m.d.comb += unit.out_ready.eq(is_sel & self.out_ready)
            with m.If(is_sel):
                m.d.comb += [
                    self.out_valid.eq(unit.out_valid),
                    self.out_ch.eq((idx << 5) | unit.out_ch),
                    self.out_i.eq(unit.out_i),
                    self.out_q.eq(unit.out_q),
                    self.out_last.eq(unit.out_last & (idx == highest_enabled)),
                ]

        # Advance active slot pointer when current slot is disabled or finishes its 32-ch burst
        cur_disabled = Signal()
        cur_done = Signal()
        for idx, unit in enumerate(self.slot_units):
            with m.If(cur_slot == idx):
                m.d.comb += [
                    cur_disabled.eq(~self.slot_enable_mask[idx]),
                    cur_done.eq(unit.out_valid & self.out_ready & unit.out_last),
                ]

        if self.slots > 1:
            with m.If((self.slot_enable_mask != 0) & (cur_disabled | cur_done)):
                with m.If(cur_slot == self.slots - 1):
                    m.d.sync += cur_slot.eq(0)
                with m.Else():
                    m.d.sync += cur_slot.eq(cur_slot + 1)

        return m
