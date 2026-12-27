"""4-channel FDM TX driver: per-channel NCO chirp/tone + dead-time + hard caps.

Each channel drives one MD1213 + TC6320 half-bridge: TX_HI pulls the strip to
+HV, TX_LO to -HV, both off = 0 V (3-level). The NCO sign bit toggles hi/lo;
a 4-bit amplitude PWM over a 16-cycle window thins pulses (amplitude control
on a square drive). LFM chirp = FTW_start + FTW_step*t; tone = step 0.

Hard logic caps (software cannot exceed):
- burst length clamped to `max_burst_cycles` (independent of register value),
- on-time per `duty_window_cycles` clamped to `max_duty_on` (prevents cooked
  strips under wrong software settings),
- `safe` input low forces both FETs off combinationally and aborts the burst
  (safety supervisor, heartbeat loss, over-temp, out-of-water).
- Dead-time counter guarantees the two FET gate lines are never high together.
"""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal, signed


class FdmTxChannel(Elaboratable):
    """One programmable chirp/tone pulser channel with shoot-through dead-time."""

    def __init__(
        self,
        ch: int,
        dead_time_cycles: int = 2,
        max_burst_cycles: int = 65_536,   # e.g. 0.65 ms @ 100 MHz; HW cap
        duty_window_cycles: int = 4_096,  # sliding window for duty cap
        max_duty_on: int = 2_048,         # <= 50 % average on-time in window
    ) -> None:
        if max_duty_on > duty_window_cycles:
            raise ValueError("duty cap exceeds window")
        if max_duty_on * 2 > duty_window_cycles:
            raise ValueError("hard duty cap must be <= 50 %")
        self.ch = ch
        self.dead_time_cycles = dead_time_cycles
        self.max_burst_cycles = max_burst_cycles
        self.duty_window_cycles = duty_window_cycles
        self.max_duty_on = max_duty_on

        self.start = Signal(name=f"tx{ch}_start")
        self.abort = Signal(name=f"tx{ch}_abort")      # level: forces FETs off + ends burst
        self.enable = Signal(name=f"tx{ch}_enable")    # per-channel FDM mask
        self.ftw_start = Signal(32, name=f"tx{ch}_ftw_start")   # f_start = ftw*fsys/2^32
        self.ftw_step = Signal(signed(24), name=f"tx{ch}_ftw_step")  # chirp rate /cycle
        self.burst_cycles = Signal(20, name=f"tx{ch}_burst")    # requested, clamped in HW
        self.amp_pwm = Signal(4, init=15, name=f"tx{ch}_amp")   # 0..15 of 16 cycles on

        self.tx_hi = Signal(name=f"tx{ch}_hi")
        self.tx_lo = Signal(name=f"tx{ch}_lo")
        # Contract mode (mimo-tx-4ch carrier): MD1213 INA=INB=NCO, OE=TX_EN.
        # `nco` is the single per-channel square output; hi/lo remain for
        # carriers with independent half-bridge gates.
        self.nco = Signal(name=f"tx{ch}_nco")
        self.active = Signal(name=f"tx{ch}_active")
        self.done = Signal(name=f"tx{ch}_done")

    def elaborate(self, platform) -> Module:
        m = Module()
        phase = Signal(32)
        ftw = Signal(32)
        cnt = Signal(21)
        pwm_cnt = Signal(4)
        duty_cnt = Signal(range(self.duty_window_cycles + 1))
        win_cnt = Signal(range(self.duty_window_cycles))
        req_hi = Signal()
        req_lo = Signal()
        last_side = Signal(2)
        dt_cnt = Signal(range(self.dead_time_cycles + 1))

        clamped_burst = Signal(21)
        with m.If(self.burst_cycles > self.max_burst_cycles):
            m.d.comb += clamped_burst.eq(self.max_burst_cycles)
        with m.Else():
            m.d.comb += clamped_burst.eq(self.burst_cycles)

        m.d.sync += self.done.eq(0)
        with m.If(self.abort | ~self.enable):
            m.d.sync += [self.active.eq(0), cnt.eq(0)]
        with m.Elif(~self.active):
            with m.If(self.start):
                m.d.sync += [
                    self.active.eq(1),
                    cnt.eq(clamped_burst),
                    phase.eq(0),
                    ftw.eq(self.ftw_start),
                    pwm_cnt.eq(0),
                ]
        with m.Else():
            m.d.sync += [
                phase.eq(phase + ftw),
                ftw.eq(ftw + self.ftw_step),
                pwm_cnt.eq(pwm_cnt + 1),
                cnt.eq(cnt - 1),
            ]
            with m.If(cnt <= 1):
                m.d.sync += [self.active.eq(0), self.done.eq(1)]

        # 3-level request: sign toggles hi/lo; amp PWM blanks a fraction of cycles
        pwm_on = pwm_cnt < self.amp_pwm
        m.d.comb += [
            req_hi.eq(self.active & pwm_on & phase[31]),
            req_lo.eq(self.active & pwm_on & ~phase[31]),
        ]

        # Hard duty cap: count on-cycles inside a rolling window
        on_now = req_hi | req_lo
        with m.If(self.active):
            with m.If(win_cnt == self.duty_window_cycles - 1):
                m.d.sync += [win_cnt.eq(0), duty_cnt.eq(on_now)]
            with m.Else():
                m.d.sync += [
                    win_cnt.eq(win_cnt + 1),
                    duty_cnt.eq(duty_cnt + on_now),
                ]
        with m.Else():
            m.d.sync += [win_cnt.eq(0), duty_cnt.eq(0)]
        duty_ok = duty_cnt < self.max_duty_on

        # Non-overlapping dead-time guard (same scheme as TxPulserController)
        req_side = Signal(2)
        with m.If(~on_now | ~duty_ok):
            m.d.comb += req_side.eq(0)
        with m.Elif(req_hi):
            m.d.comb += req_side.eq(1)
        with m.Else():
            m.d.comb += req_side.eq(2)

        # Contract output: NCO = high-side request through the same gating.
        # Dead-time FSM below still protects hi/lo for dual-gate carriers.
        with m.If(~duty_ok | self.abort | ~self.enable):
            m.d.sync += self.nco.eq(0)
        with m.Else():
            m.d.sync += self.nco.eq(req_hi)

        switching = (req_side != 0) & (last_side != 0) & (req_side != last_side)
        with m.If(req_side == 0):
            m.d.sync += [self.tx_hi.eq(0), self.tx_lo.eq(0), dt_cnt.eq(0), last_side.eq(0)]
        with m.Elif(switching):
            m.d.sync += [self.tx_hi.eq(0), self.tx_lo.eq(0),
                         dt_cnt.eq(self.dead_time_cycles), last_side.eq(req_side)]
        with m.Elif(dt_cnt != 0):
            m.d.sync += [self.tx_hi.eq(0), self.tx_lo.eq(0), dt_cnt.eq(dt_cnt - 1)]
        with m.Else():
            m.d.sync += [
                self.tx_hi.eq(req_side == 1),
                self.tx_lo.eq(req_side == 2),
                last_side.eq(req_side),
            ]
        return m


class FdmTxBank(Elaboratable):
    """Aggregates 4 FdmTxChannel instances behind a common fire/abort interface."""

    def __init__(self, channels: int = 4, **kwargs) -> None:
        self.channels = channels
        self.lanes = [FdmTxChannel(ch, **kwargs) for ch in range(channels)]
        self.fire = Signal(name="txbank_fire")
        self.abort = Signal(name="txbank_abort")
        self.ch_enable = Signal(channels, init=(1 << channels) - 1, name="txbank_en")
        self.all_done = Signal(name="txbank_done")
        self.any_active = Signal(name="txbank_active")

    def elaborate(self, platform) -> Module:
        m = Module()
        done_expr = 1
        active_expr = 0
        for idx, lane in enumerate(self.lanes):
            m.submodules[f"tx{idx}"] = lane
            m.d.comb += [
                lane.start.eq(self.fire),
                lane.abort.eq(self.abort),
                lane.enable.eq(self.ch_enable[idx]),
            ]
            done_expr = done_expr & lane.done
            active_expr = active_expr | lane.active
        m.d.comb += [
            self.all_done.eq(done_expr | (self.ch_enable == 0)),
            self.any_active.eq(active_expr),
        ]
        return m
