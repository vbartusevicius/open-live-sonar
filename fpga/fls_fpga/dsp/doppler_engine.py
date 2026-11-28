"""Slow-Time Doppler & 2-pulse MTI clutter canceller separating moving fish from static boulders (TRK-1)."""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal, signed


class SlowTimeDopplerEngine(Elaboratable):
    """Computes MTI moving power |z_n - z_{n-1}|^2 and signed phase-difference Doppler Im(z_n * conj(z_{n-1}))."""

    def __init__(self) -> None:
        self.in_valid = Signal(name="dop_in_valid")
        self.cur_i = Signal(signed(16), name="dop_cur_i")
        self.cur_q = Signal(signed(16), name="dop_cur_q")
        self.prev_i = Signal(signed(16), name="dop_prev_i")
        self.prev_q = Signal(signed(16), name="dop_prev_q")
        self.motion_thresh = Signal(32, init=1024, name="dop_motion_thresh")

        self.out_valid = Signal(name="dop_out_valid")
        self.mti_power = Signal(34, name="dop_mti_power")
        self.vel_signed = Signal(signed(33), name="dop_vel_signed")
        self.is_moving = Signal(name="dop_is_moving")

    def elaborate(self, platform) -> Module:
        m = Module()
        # Stage 1: MTI difference + slow-time cross terms
        di = Signal(signed(17))
        dq = Signal(signed(17))
        s1_valid = Signal()
        s1_di = Signal(signed(17))
        s1_dq = Signal(signed(17))
        s1_ci = Signal(signed(16))
        s1_cq = Signal(signed(16))
        s1_pi = Signal(signed(16))
        s1_pq = Signal(signed(16))
        m.d.comb += [di.eq(self.cur_i - self.prev_i), dq.eq(self.cur_q - self.prev_q)]
        m.d.sync += [
            s1_valid.eq(self.in_valid),
            s1_di.eq(di),
            s1_dq.eq(dq),
            s1_ci.eq(self.cur_i),
            s1_cq.eq(self.cur_q),
            s1_pi.eq(self.prev_i),
            s1_pq.eq(self.prev_q),
        ]

        # Stage 2: MTI power (0 for stationary boulders!) & Im(cur * conj(prev)) = prev_i*cur_q - prev_q*cur_i
        pwr = Signal(34)
        cross = Signal(signed(33))
        m.d.comb += [
            pwr.eq(s1_di * s1_di + s1_dq * s1_dq),
            cross.eq(s1_pi * s1_cq - s1_pq * s1_ci),
        ]
        m.d.sync += [
            self.out_valid.eq(s1_valid),
            self.mti_power.eq(pwr),
            self.vel_signed.eq(cross),
            self.is_moving.eq(pwr >= self.motion_thresh),
        ]
        return m
