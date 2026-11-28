"""Pluggable IBeamformerStrategy implementations: Bistatic DAS+CF and Raw I/Q passthrough."""

from __future__ import annotations

from amaranth import Module, Signal, signed

from ..domain.interfaces import IBeamformerStrategy


class BistaticDasBeamformerRtl(IBeamformerStrategy):
    """Pipelined Q15 complex MAC + Coherence Factor denominator matching C++20 dsp/ bit-for-bit."""

    def __init__(self) -> None:
        self._start_pixel = Signal(name="bf_start_pixel")
        self._in_valid = Signal(name="bf_in_valid")
        self._in_last = Signal(name="bf_in_last")
        self._in_i = Signal(signed(16), name="bf_in_i")
        self._in_q = Signal(signed(16), name="bf_in_q")
        self._weight_i = Signal(signed(16), name="bf_w_i")
        self._weight_q = Signal(signed(16), name="bf_w_q")

        self._out_valid = Signal(name="bf_out_valid")
        self._out_sum_i = Signal(signed(32), name="bf_sum_i")
        self._out_sum_q = Signal(signed(32), name="bf_sum_q")
        self._out_incoh_pwr = Signal(48, name="bf_incoh_pwr")

    @property
    def start_pixel(self) -> Signal:
        return self._start_pixel

    @property
    def in_valid(self) -> Signal:
        return self._in_valid

    @property
    def in_last(self) -> Signal:
        return self._in_last

    @property
    def in_i(self) -> Signal:
        return self._in_i

    @property
    def in_q(self) -> Signal:
        return self._in_q

    @property
    def weight_i(self) -> Signal:
        return self._weight_i

    @property
    def weight_q(self) -> Signal:
        return self._weight_q

    @property
    def out_valid(self) -> Signal:
        return self._out_valid

    @property
    def out_sum_i(self) -> Signal:
        return self._out_sum_i

    @property
    def out_sum_q(self) -> Signal:
        return self._out_sum_q

    @property
    def out_incoh_pwr(self) -> Signal:
        return self._out_incoh_pwr

    def elaborate(self, platform) -> Module:
        m = Module()
        # Stage 1: Q15 complex multiply (matches fls::dsp::cmul_q15)
        re_raw = Signal(signed(34))
        im_raw = Signal(signed(34))
        m.d.comb += [
            re_raw.eq((self._in_i * self._weight_i - self._in_q * self._weight_q) >> 15),
            im_raw.eq((self._in_i * self._weight_q + self._in_q * self._weight_i) >> 15),
        ]

        p1_valid = Signal()
        p1_last = Signal()
        p1_start = Signal()
        p1_re = Signal(signed(16))
        p1_im = Signal(signed(16))
        m.d.sync += [p1_valid.eq(self._in_valid), p1_last.eq(self._in_last), p1_start.eq(self._start_pixel)]
        with m.If(re_raw > 32767):
            m.d.sync += p1_re.eq(32767)
        with m.Elif(re_raw < -32768):
            m.d.sync += p1_re.eq(-32768)
        with m.Else():
            m.d.sync += p1_re.eq(re_raw[:16].as_signed())

        with m.If(im_raw > 32767):
            m.d.sync += p1_im.eq(32767)
        with m.Elif(im_raw < -32768):
            m.d.sync += p1_im.eq(-32768)
        with m.Else():
            m.d.sync += p1_im.eq(im_raw[:16].as_signed())

        # Stage 2: coherent sum + incoherent energy accumulator for Coherence Factor (CF)
        acc_i = Signal(signed(32))
        acc_q = Signal(signed(32))
        acc_pwr = Signal(48)
        pwr_term = Signal(34)
        m.d.comb += pwr_term.eq(p1_re * p1_re + p1_im * p1_im)

        m.d.sync += self._out_valid.eq(0)
        with m.If(p1_valid):
            next_i = Signal(signed(32))
            next_q = Signal(signed(32))
            next_p = Signal(48)
            with m.If(p1_start):
                m.d.comb += [next_i.eq(p1_re), next_q.eq(p1_im), next_p.eq(pwr_term)]
            with m.Else():
                m.d.comb += [next_i.eq(acc_i + p1_re), next_q.eq(acc_q + p1_im), next_p.eq(acc_pwr + pwr_term)]
            m.d.sync += [acc_i.eq(next_i), acc_q.eq(next_q), acc_pwr.eq(next_p)]
            with m.If(p1_last):
                m.d.sync += [
                    self._out_sum_i.eq(next_i),
                    self._out_sum_q.eq(next_q),
                    self._out_incoh_pwr.eq(next_p),
                    self._out_valid.eq(1),
                ]
        return m


class RawIqPassthroughStrategy(IBeamformerStrategy):
    """Liskov-substitutable bypass strategy emitting un-summed I/Q samples for raw debug capture."""

    def __init__(self) -> None:
        self._start_pixel = Signal(name="raw_start")
        self._in_valid = Signal(name="raw_in_valid")
        self._in_last = Signal(name="raw_in_last")
        self._in_i = Signal(signed(16), name="raw_in_i")
        self._in_q = Signal(signed(16), name="raw_in_q")
        self._weight_i = Signal(signed(16), name="raw_w_i")
        self._weight_q = Signal(signed(16), name="raw_w_q")

        self._out_valid = Signal(name="raw_out_valid")
        self._out_sum_i = Signal(signed(32), name="raw_sum_i")
        self._out_sum_q = Signal(signed(32), name="raw_sum_q")
        self._out_incoh_pwr = Signal(48, name="raw_incoh_pwr")

    @property
    def start_pixel(self) -> Signal:
        return self._start_pixel

    @property
    def in_valid(self) -> Signal:
        return self._in_valid

    @property
    def in_last(self) -> Signal:
        return self._in_last

    @property
    def in_i(self) -> Signal:
        return self._in_i

    @property
    def in_q(self) -> Signal:
        return self._in_q

    @property
    def weight_i(self) -> Signal:
        return self._weight_i

    @property
    def weight_q(self) -> Signal:
        return self._weight_q

    @property
    def out_valid(self) -> Signal:
        return self._out_valid

    @property
    def out_sum_i(self) -> Signal:
        return self._out_sum_i

    @property
    def out_sum_q(self) -> Signal:
        return self._out_sum_q

    @property
    def out_incoh_pwr(self) -> Signal:
        return self._out_incoh_pwr

    def elaborate(self, platform) -> Module:
        m = Module()
        m.d.sync += [
            self._out_valid.eq(self._in_valid),
            self._out_sum_i.eq(self._in_i),
            self._out_sum_q.eq(self._in_q),
            self._out_incoh_pwr.eq(0),
        ]
        return m
