"""TX pulser controller: strategy dispatch, non-overlapping dead-time, blanking, and ping jitter."""

from __future__ import annotations

from typing import Sequence

from amaranth import Elaboratable, Module, Signal

from ..domain.interfaces import IWaveformStrategy
from ..domain.value_objects import TxLimits


class TxPulserController(Elaboratable):
    """Coordinates pluggable IWaveformStrategy generators with hard shoot-through protection."""

    def __init__(
        self,
        strategies: Sequence[IWaveformStrategy],
        limits: TxLimits | None = None,
        lfsr_seed: int = 0xACE1,
    ) -> None:
        if not strategies:
            raise ValueError("TxPulserController requires at least one waveform strategy")
        self.strategies = tuple(strategies)
        self.limits = limits or TxLimits()
        self.lfsr_seed = lfsr_seed & 0xFFFF or 0xACE1

        self.start = Signal(name="tx_start")
        self.safety_inhibit = Signal(name="safety_inhibit")
        self.waveform_sel = Signal(range(max(2, len(self.strategies))), name="waveform_sel")
        self.burst_cycles = Signal(16, init=self.limits.default_cw_cycles, name="burst_cycles")
        self.blanking_cycles = Signal(16, init=1638, name="blanking_cycles")
        self.jitter_step = Signal(name="jitter_step")

        self.tx_ina = Signal(name="tx_ina")
        self.tx_inb = Signal(name="tx_inb")
        self.rx_blanking = Signal(name="rx_blanking")
        self.active = Signal(name="tx_active")
        self.done = Signal(name="tx_done")
        self.jitter_cycles = Signal(10, name="jitter_cycles")

    def elaborate(self, platform) -> Module:
        m = Module()
        req_a = Signal()
        req_b = Signal()
        strat_active = Signal()
        strat_done = Signal()

        clamped_burst = Signal(16)
        with m.If(self.burst_cycles > self.limits.max_chirp_cycles):
            m.d.comb += clamped_burst.eq(self.limits.max_chirp_cycles)
        with m.Else():
            m.d.comb += clamped_burst.eq(self.burst_cycles)

        for idx, strat in enumerate(self.strategies):
            m.submodules[f"wf_{idx}"] = strat
            selected = self.waveform_sel == idx
            m.d.comb += [
                strat.start.eq(self.start & ~self.safety_inhibit & selected),
                strat.abort.eq(self.safety_inhibit),
                strat.burst_cycles.eq(clamped_burst),
            ]
            with m.If(selected):
                m.d.comb += [
                    req_a.eq(strat.tx_a_req),
                    req_b.eq(strat.tx_b_req),
                    strat_active.eq(strat.active),
                    strat_done.eq(strat.done),
                ]

        # Hardware shoot-through dead-time guard between Q1 (TX_INA) and Q2 (TX_INB)
        dt = self.limits.dead_time_cycles
        dt_cnt = Signal(range(dt + 1))
        last_side = Signal(2)  # 0=none, 1=A, 2=B
        req_side = Signal(2)
        with m.If(self.safety_inhibit | ~(req_a ^ req_b)):
            m.d.comb += req_side.eq(0)
        with m.Elif(req_a):
            m.d.comb += req_side.eq(1)
        with m.Else():
            m.d.comb += req_side.eq(2)

        switching = (req_side != 0) & (last_side != 0) & (req_side != last_side)
        with m.If(self.safety_inhibit | (req_side == 0)):
            m.d.sync += [self.tx_ina.eq(0), self.tx_inb.eq(0), dt_cnt.eq(0), last_side.eq(0)]
        with m.Elif(switching):
            m.d.sync += [self.tx_ina.eq(0), self.tx_inb.eq(0), dt_cnt.eq(dt), last_side.eq(req_side)]
        with m.Elif(dt_cnt != 0):
            m.d.sync += [self.tx_ina.eq(0), self.tx_inb.eq(0), dt_cnt.eq(dt_cnt - 1)]
        with m.Else():
            m.d.sync += [
                self.tx_ina.eq(req_side == 1),
                self.tx_inb.eq(req_side == 2),
                last_side.eq(req_side),
            ]

        # Blanking window covers TX burst + post-TX ringdown recovery
        blank_cnt = Signal(16)
        with m.If(strat_active):
            m.d.sync += blank_cnt.eq(self.blanking_cycles)
        with m.Elif(blank_cnt != 0):
            m.d.sync += blank_cnt.eq(blank_cnt - 1)

        m.d.comb += [
            self.active.eq(strat_active),
            self.done.eq(strat_done),
            self.rx_blanking.eq(strat_active | (blank_cnt != 0)),
        ]

        # 16-bit Galois LFSR for per-ping random jitter (IMG-12 foreign sonar rejection)
        lfsr = Signal(16, init=self.lfsr_seed)
        with m.If(self.jitter_step):
            fb = lfsr[0]
            m.d.sync += lfsr.eq((lfsr >> 1) ^ (fb * 0xB400))
        m.d.comb += self.jitter_cycles.eq(lfsr[:10])
        return m
