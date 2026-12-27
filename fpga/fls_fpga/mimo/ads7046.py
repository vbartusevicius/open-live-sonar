"""64-lane ADS7046 capture bank: 2 CS_N/SCLK groups, shared timing, coherent samples.

ADS7046 (TI 12-bit 3 MSPS single-ended SPI SAR, SBAS785):
- tCLK min 16.66 ns -> fSCLK max 60 MHz; tCONV = 15 x tSCLK; tACQ min 80 ns;
  tph_CS min 15 ns; tsu_CSCK 7 ns; td_CKDO max 10 ns (data launched on SCLK
  rising edge), tht_CKDO 2.5 ns -> host samples each SDO bit mid-bit on the
  SCLK falling edge.
- Frame: leading 0 on CS_N falling edge, then D11..D0 launched on successive
  SCLK rising edges; device enters ACQ after 15 clocks. We emit frame_sclks
  SCLKs and capture on falling edges sdo_shift+1 .. sdo_shift+12.
- Two identical CS/SCLK groups (32 lanes each) keep SDO fanout bounded; both
  groups are driven by one FSM so all 64 channels convert on the same CS edge
  (coherence requirement, AGENTS.md "Coherence first").
- SDO inputs get a 1-FF guard stage; sampling happens half an SCLK period
  after the ADC launches each bit (SCLK = sys/2, so margin = tCLK/2
  - td_CKDO - skew: at SCLK=40 MHz ~12.5-10-2 = 0.5 ns — thin but the
  SCLK/SDO board flight times are matched, partial cancellation; BENCH CHECK).
  sdo_shift shifts the capture edge later within the frame — it selects
  WHICH falling edges carry data, so it also shifts which bits are captured;
  use only with a model/datasheet launch offset.
"""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal


class Ads7046Bank(Elaboratable):
    """Captures `channels` parallel ADS7046 SDO lanes at a programmable coherent rate.

    cs_n[g]/sclk[g] drive group g. `sdo` bit i is lane i (lane = 32*g + n).
    On each completed frame `sample_valid` pulses for one cycle with all lanes
    packed into `sample_data` (lane i occupies bits [12*i .. 12*i+11], D11 MSB).
    """

    def __init__(self, channels: int = 64, groups: int = 2, frame_sclks: int = 15,
                 sdo_shift: int = 0, cs_high_ns: int = 80, sys_mhz: int = 80) -> None:
        if channels % groups:
            raise ValueError("channels must split evenly into CS/SCLK groups")
        if frame_sclks < 13 + sdo_shift:
            raise ValueError(
                "ADS7046 frame needs >= 13+sdo_shift SCLKs (tCONV = 15 x tSCLK)")
        self.channels = channels
        self.groups = groups
        self.lanes_per_group = channels // groups
        self.frame_sclks = frame_sclks
        # Capture edges sdo_shift+1 .. sdo_shift+12 of frame_sclks
        # (see module docstring: this is an edge SELECT, not added margin).
        self.sdo_shift = sdo_shift
        # ADS7046 tACQ/tCSH: CS_N must stay high >= 80 ns between frames so
        # the SAR acquisition completes (SBAS785). Enforced in sys cycles —
        # a host-programmed period that violates it is clamped up, never
        # allowed to starve the acquisition window.
        self.cs_high_cycles = (cs_high_ns * sys_mhz + 999) // 1000

        # Control registers (host-writable via control dispatcher)
        self.enable = Signal(name="ads_en")
        # sys-clock cycles per SCLK half period: 1 -> SCLK = sys/2
        self.sclk_half_cycles = Signal(4, init=1, name="ads_sclk_half")
        # sys-clock cycles per full sample period (CS high included)
        self.sample_period_cycles = Signal(20, init=37, name="ads_period")

        # Physical pins
        self.cs_n = [Signal(init=1, name=f"ads_cs_n_g{g}") for g in range(groups)]
        self.sclk = [Signal(init=0, name=f"ads_sclk_g{g}") for g in range(groups)]
        self.sdo = Signal(channels, name="ads_sdo")

        # Streaming output
        self.sample_valid = Signal(name="ads_sample_valid")
        self.sample_data = Signal(channels * 12, name="ads_sample_data")
        self.sample_index = Signal(32, name="ads_sample_index")
        self.busy = Signal(name="ads_busy")

    def elaborate(self, platform) -> Module:
        m = Module()
        lanes = [Signal(12, name=f"ads_lane{ch}") for ch in range(self.channels)]

        sdo_guard = Signal(self.channels, name="ads_sdo_guard")
        m.d.sync += sdo_guard.eq(self.sdo)

        half = Signal(4)
        sclk_cnt = Signal(6)  # falling edges seen, 0..frame_sclks
        period_cnt = Signal(20)
        sclk_lvl = Signal()
        fall = Signal()

        m.d.sync += [self.sample_valid.eq(0), fall.eq(0)]

        frame_active = Signal()
        # Registered derived timing: host writes to sclk_half_cycles /
        # sample_period_cycles take effect one cycle later, which is
        # irrelevant at control-write rates but keeps the multiply + clamp
        # off the sample-period counter's reload path (was the clk80
        # critical path, ~15 ns combinational).
        frame_cycles = Signal(
            20, init=self.frame_sclks * int(self.sclk_half_cycles.init) * 2)
        m.d.sync += frame_cycles.eq(self.frame_sclks * self.sclk_half_cycles * 2)

        # Effective period never lets CS-high shrink below cs_high_cycles:
        # period >= frame_cycles + cs_high_cycles (SBAS785 tACQ >= 80 ns).
        min_period = Signal(
            20, init=int(frame_cycles.init) + self.cs_high_cycles)
        m.d.sync += min_period.eq(frame_cycles + self.cs_high_cycles)
        period_floor = Signal(
            20, init=max(int(self.sample_period_cycles.init),
                         int(min_period.init)))
        with m.If(self.sample_period_cycles < min_period):
            m.d.sync += period_floor.eq(min_period)
        with m.Else():
            m.d.sync += period_floor.eq(self.sample_period_cycles)

        # ADS7046 offset calibration runs on the first conversion after
        # power-up: that frame's data is invalid, so the first frame after
        # enable is suppressed (no sample_valid).
        primed = Signal()

        # Free-running sample-period counter; a new frame starts each period.
        with m.If(~self.enable):
            m.d.sync += [period_cnt.eq(0), primed.eq(0)]
        with m.Elif(period_cnt == 0):
            m.d.sync += period_cnt.eq(period_floor - 1)
        with m.Else():
            m.d.sync += period_cnt.eq(period_cnt - 1)

        start_frame = self.enable & (period_cnt == 0)

        # Frame sequencer: CS low while emitting frame_sclks SCLK periods.
        with m.If(~frame_active):
            with m.If(start_frame):
                m.d.sync += [
                    frame_active.eq(1),
                    sclk_lvl.eq(0),
                    sclk_cnt.eq(0),
                    half.eq(self.sclk_half_cycles - 1),
                ]
        with m.Else():
            with m.If(half == 0):
                m.d.sync += [half.eq(self.sclk_half_cycles - 1), sclk_lvl.eq(~sclk_lvl)]
                with m.If(sclk_lvl):
                    # currently high -> toggling to low = falling edge, sample now
                    m.d.sync += [fall.eq(1), sclk_cnt.eq(sclk_cnt + 1)]
                    with m.If(sclk_cnt + 1 == self.frame_sclks):
                        m.d.sync += [
                            frame_active.eq(0),
                            primed.eq(1),
                        ]
                        # suppress the first frame after enable (power-up
                        # offset-cal conversion is not valid data)
                        with m.If(primed):
                            m.d.sync += [
                                self.sample_valid.eq(1),
                                self.sample_index.eq(self.sample_index + 1),
                            ]
                        for ch in range(self.channels):
                            # lanes[ch] already holds D11..D0 after 12 shifts
                            m.d.sync += self.sample_data[12 * ch : 12 * ch + 12].eq(lanes[ch])
            with m.Else():
                m.d.sync += half.eq(half - 1)

        # Shift every lane on falling edges `sdo_shift+1 .. 12+sdo_shift`
        # (sclk_cnt is already incremented when `fall` pulses; edge k samples
        # the bit launched sdo_shift half-periods earlier).
        lo = self.sdo_shift + 1
        hi = 12 + self.sdo_shift
        with m.If(fall & (sclk_cnt >= lo) & (sclk_cnt <= hi)):
            for ch in range(self.channels):
                m.d.sync += lanes[ch].eq((lanes[ch] << 1)[0:12] | sdo_guard[ch])

        for g in range(self.groups):
            m.d.comb += [
                self.cs_n[g].eq(~frame_active),
                self.sclk[g].eq(sclk_lvl & frame_active),
            ]
        m.d.comb += self.busy.eq(frame_active)
        return m
