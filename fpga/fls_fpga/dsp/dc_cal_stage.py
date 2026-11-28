"""Static DC offset subtractor & per-channel complex Q15 calibration multiplier."""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal, signed


def _saturate_q15(m: Module, wide: Signal, out: Signal) -> None:
    with m.If(wide > 32767):
        m.d.comb += out.eq(32767)
    with m.Elif(wide < -32768):
        m.d.comb += out.eq(-32768)
    with m.Else():
        m.d.comb += out.eq(wide[:16].as_signed())


class DcCalStage(Elaboratable):
    """Subtracts per-channel DC offset (replaces Global-Chop) and applies Q15 complex cal weight."""

    def __init__(self) -> None:
        self.in_valid = Signal(name="dc_in_valid")
        self.in_last = Signal(name="dc_in_last")
        self.in_ch = Signal(7, name="dc_in_ch")
        self.in_i = Signal(signed(16), name="dc_in_i")
        self.in_q = Signal(signed(16), name="dc_in_q")
        self.dc_i = Signal(signed(16), name="dc_off_i")
        self.dc_q = Signal(signed(16), name="dc_off_q")
        self.cal_i = Signal(signed(16), init=32767, name="cal_w_i")
        self.cal_q = Signal(signed(16), init=0, name="cal_w_q")

        self.out_valid = Signal(name="dc_out_valid")
        self.out_last = Signal(name="dc_out_last")
        self.out_ch = Signal(7, name="dc_out_ch")
        self.out_i = Signal(signed(16), name="dc_out_i")
        self.out_q = Signal(signed(16), name="dc_out_q")

    def elaborate(self, platform) -> Module:
        m = Module()
        diff_i = Signal(signed(17))
        diff_q = Signal(signed(17))
        sat_i = Signal(signed(16))
        sat_q = Signal(signed(16))
        m.d.comb += [diff_i.eq(self.in_i - self.dc_i), diff_q.eq(self.in_q - self.dc_q)]
        _saturate_q15(m, diff_i, sat_i)
        _saturate_q15(m, diff_q, sat_q)

        # Stage 1 registers: isolate subtraction from DSP18x18 complex multiply
        s1_valid = Signal()
        s1_last = Signal()
        s1_ch = Signal(7)
        s1_i = Signal(signed(16))
        s1_q = Signal(signed(16))
        s1_wi = Signal(signed(16))
        s1_wq = Signal(signed(16))
        m.d.sync += [
            s1_valid.eq(self.in_valid),
            s1_last.eq(self.in_last),
            s1_ch.eq(self.in_ch),
            s1_i.eq(sat_i),
            s1_q.eq(sat_q),
            s1_wi.eq(self.cal_i),
            s1_wq.eq(self.cal_q),
        ]

        re_wide = Signal(signed(34))
        im_wide = Signal(signed(34))
        re_sat = Signal(signed(16))
        im_sat = Signal(signed(16))
        m.d.comb += [
            re_wide.eq((s1_i * s1_wi - s1_q * s1_wq) >> 15),
            im_wide.eq((s1_i * s1_wq + s1_q * s1_wi) >> 15),
        ]
        _saturate_q15(m, re_wide, re_sat)
        _saturate_q15(m, im_wide, im_sat)

        m.d.sync += [
            self.out_valid.eq(s1_valid),
            self.out_last.eq(s1_last),
            self.out_ch.eq(s1_ch),
            self.out_i.eq(re_sat),
            self.out_q.eq(im_sat),
        ]
        return m
