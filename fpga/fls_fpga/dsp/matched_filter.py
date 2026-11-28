"""Programmable Q15 complex CHIRP/CW matched-filter FIR (bit-exact with C++20 dsp/)."""

from __future__ import annotations

from amaranth import Array, Elaboratable, Module, Signal, signed


class MatchedFilterFir(Elaboratable):
    """Time-shared complex Q15 FIR matched filter reusing 1 complex MULT18X18D unit across N taps."""

    def __init__(self, taps: int = 8) -> None:
        if taps < 1 or taps > 64:
            raise ValueError("taps must be in 1..64")
        self.taps = taps

        self.tap_wr_en = Signal(name="fir_tap_wr_en")
        self.tap_wr_addr = Signal(range(max(2, taps)), name="fir_tap_wr_addr")
        self.tap_wr_i = Signal(signed(16), name="fir_tap_wr_i")
        self.tap_wr_q = Signal(signed(16), name="fir_tap_wr_q")
        self.clear_history = Signal(name="fir_clear")

        self.in_valid = Signal(name="fir_in_valid")
        self.in_ready = Signal(name="fir_in_ready")
        self.in_i = Signal(signed(16), name="fir_in_i")
        self.in_q = Signal(signed(16), name="fir_in_q")

        self.out_valid = Signal(name="fir_out_valid")
        self.out_i = Signal(signed(16), name="fir_out_i")
        self.out_q = Signal(signed(16), name="fir_out_q")

    def elaborate(self, platform) -> Module:
        m = Module()
        h_i = Array(Signal(signed(16), init=32767 if k == 0 else 0, name=f"hi_{k}") for k in range(self.taps))
        h_q = Array(Signal(signed(16), init=0, name=f"hq_{k}") for k in range(self.taps))
        d_i = Array(Signal(signed(16), name=f"di_{k}") for k in range(self.taps))
        d_q = Array(Signal(signed(16), name=f"dq_{k}") for k in range(self.taps))

        with m.If(self.tap_wr_en):
            m.d.sync += [h_i[self.tap_wr_addr].eq(self.tap_wr_i), h_q[self.tap_wr_addr].eq(self.tap_wr_q)]

        with m.If(self.clear_history):
            for k in range(self.taps):
                m.d.sync += [d_i[k].eq(0), d_q[k].eq(0)]

        tap_idx = Signal(range(max(2, self.taps)))
        acc_i = Signal(signed(40))
        acc_q = Signal(signed(40))
        m.d.sync += self.out_valid.eq(0)

        with m.FSM(name="fir_fsm"):
            with m.State("IDLE"):
                m.d.comb += self.in_ready.eq(1)
                with m.If(self.in_valid):
                    m.d.sync += [d_i[0].eq(self.in_i), d_q[0].eq(self.in_q)]
                    for k in range(1, self.taps):
                        m.d.sync += [d_i[k].eq(d_i[k - 1]), d_q[k].eq(d_q[k - 1])]
                    m.d.sync += [tap_idx.eq(0), acc_i.eq(0), acc_q.eq(0)]
                    m.next = "MAC"

            with m.State("MAC"):
                xi = d_i[tap_idx]
                xq = d_q[tap_idx]
                ci = h_i[tap_idx]
                cq = h_q[tap_idx]
                re_term = Signal(signed(34))
                im_term = Signal(signed(34))
                next_i = Signal(signed(40))
                next_q = Signal(signed(40))
                m.d.comb += [
                    re_term.eq(xi * ci - xq * cq),
                    im_term.eq(xi * cq + xq * ci),
                    next_i.eq(acc_i + re_term),
                    next_q.eq(acc_q + im_term),
                ]
                m.d.sync += [acc_i.eq(next_i), acc_q.eq(next_q)]
                with m.If(tap_idx == self.taps - 1):
                    shifted_i = next_i >> 15
                    shifted_q = next_q >> 15
                    with m.If(shifted_i > 32767):
                        m.d.sync += self.out_i.eq(32767)
                    with m.Elif(shifted_i < -32768):
                        m.d.sync += self.out_i.eq(-32768)
                    with m.Else():
                        m.d.sync += self.out_i.eq(shifted_i[:16].as_signed())

                    with m.If(shifted_q > 32767):
                        m.d.sync += self.out_q.eq(32767)
                    with m.Elif(shifted_q < -32768):
                        m.d.sync += self.out_q.eq(-32768)
                    with m.Else():
                        m.d.sync += self.out_q.eq(shifted_q[:16].as_signed())
                    m.d.sync += self.out_valid.eq(1)
                    m.next = "IDLE"
                with m.Else():
                    m.d.sync += tap_idx.eq(tap_idx + 1)

        return m
