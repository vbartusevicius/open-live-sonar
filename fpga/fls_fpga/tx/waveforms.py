"""Pluggable TX waveform strategies: phase-locked CW burst and LFM CHIRP (ADR-0021)."""

from __future__ import annotations

from amaranth import Module, Signal

from ..domain.interfaces import IWaveformStrategy


class CwBurstStrategy(IWaveformStrategy):
    """Generates a 512 kHz CW square-wave burst (half-period = 16 cycles @ 16.384 MHz)."""

    def __init__(self, half_period_cycles: int = 16) -> None:
        if half_period_cycles < 2:
            raise ValueError("half_period_cycles must be >= 2")
        self.half_period_cycles = half_period_cycles
        self._start = Signal(name="cw_start")
        self._abort = Signal(name="cw_abort")
        self._burst_cycles = Signal(16, init=1024, name="cw_burst_cycles")
        self._tx_a_req = Signal(name="cw_tx_a")
        self._tx_b_req = Signal(name="cw_tx_b")
        self._active = Signal(name="cw_active")
        self._done = Signal(name="cw_done")

    @property
    def start(self) -> Signal:
        return self._start

    @property
    def abort(self) -> Signal:
        return self._abort

    @property
    def burst_cycles(self) -> Signal:
        return self._burst_cycles

    @property
    def tx_a_req(self) -> Signal:
        return self._tx_a_req

    @property
    def tx_b_req(self) -> Signal:
        return self._tx_b_req

    @property
    def active(self) -> Signal:
        return self._active

    @property
    def done(self) -> Signal:
        return self._done

    def elaborate(self, platform) -> Module:
        m = Module()
        rem = Signal(16)
        half_cnt = Signal(range(self.half_period_cycles))
        phase = Signal()

        m.d.sync += self._done.eq(0)
        with m.If(self._abort):
            m.d.sync += [self._active.eq(0), rem.eq(0), half_cnt.eq(0), phase.eq(0)]
        with m.Elif(~self._active):
            with m.If(self._start & (self._burst_cycles != 0)):
                m.d.sync += [
                    self._active.eq(1),
                    rem.eq(self._burst_cycles - 1),
                    half_cnt.eq(0),
                    phase.eq(0),
                ]
        with m.Else():
            with m.If(rem == 0):
                m.d.sync += [self._active.eq(0), self._done.eq(1)]
            with m.Else():
                m.d.sync += rem.eq(rem - 1)
                with m.If(half_cnt == self.half_period_cycles - 1):
                    m.d.sync += [half_cnt.eq(0), phase.eq(~phase)]
                with m.Else():
                    m.d.sync += half_cnt.eq(half_cnt + 1)

        m.d.comb += [
            self._tx_a_req.eq(self._active & ~phase),
            self._tx_b_req.eq(self._active & phase),
        ]
        return m


class LfmChirpStrategy(IWaveformStrategy):
    """NCO-synthesized LFM CHIRP (504 -> 520 kHz @ 16.384 MHz, 16 kHz BW within ADS131M08 passband)."""

    def __init__(self, fcw_start: int = 516_096, fcw_step: int = 1, step_div: int = 2) -> None:
        # 24-bit NCO at 16.384 MHz: FCW = f * 2^24 / 16.384e6 = f_Hz * 1.024 -> 504 kHz = 516096
        self.fcw_start = fcw_start
        self.fcw_step = fcw_step
        self.step_div = max(1, step_div)
        self._start = Signal(name="chirp_start")
        self._abort = Signal(name="chirp_abort")
        self._burst_cycles = Signal(16, init=16384, name="chirp_burst_cycles")
        self._tx_a_req = Signal(name="chirp_tx_a")
        self._tx_b_req = Signal(name="chirp_tx_b")
        self._active = Signal(name="chirp_active")
        self._done = Signal(name="chirp_done")

    @property
    def start(self) -> Signal:
        return self._start

    @property
    def abort(self) -> Signal:
        return self._abort

    @property
    def burst_cycles(self) -> Signal:
        return self._burst_cycles

    @property
    def tx_a_req(self) -> Signal:
        return self._tx_a_req

    @property
    def tx_b_req(self) -> Signal:
        return self._tx_b_req

    @property
    def active(self) -> Signal:
        return self._active

    @property
    def done(self) -> Signal:
        return self._done

    def elaborate(self, platform) -> Module:
        m = Module()
        rem = Signal(16)
        nco_phase = Signal(24)
        fcw = Signal(24)
        div_cnt = Signal(range(self.step_div))

        m.d.sync += self._done.eq(0)
        with m.If(self._abort):
            m.d.sync += [self._active.eq(0), rem.eq(0), nco_phase.eq(0), fcw.eq(self.fcw_start)]
        with m.Elif(~self._active):
            with m.If(self._start & (self._burst_cycles != 0)):
                m.d.sync += [
                    self._active.eq(1),
                    rem.eq(self._burst_cycles - 1),
                    nco_phase.eq(0),
                    fcw.eq(self.fcw_start),
                    div_cnt.eq(0),
                ]
        with m.Else():
            m.d.sync += nco_phase.eq(nco_phase + fcw)
            with m.If(div_cnt == self.step_div - 1):
                m.d.sync += [div_cnt.eq(0), fcw.eq(fcw + self.fcw_step)]
            with m.Else():
                m.d.sync += div_cnt.eq(div_cnt + 1)
            with m.If(rem == 0):
                m.d.sync += [self._active.eq(0), self._done.eq(1)]
            with m.Else():
                m.d.sync += rem.eq(rem - 1)

        msb = nco_phase[23]
        m.d.comb += [
            self._tx_a_req.eq(self._active & ~msb),
            self._tx_b_req.eq(self._active & msb),
        ]
        return m
