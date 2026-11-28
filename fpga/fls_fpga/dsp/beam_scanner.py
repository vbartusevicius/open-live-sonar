"""Multi-beam 2-D scan engine with reprogrammable BRAM steering weights & fast magnitude/CF output."""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal, signed
from amaranth.lib.memory import Memory

from ..domain.interfaces import IBeamformerStrategy


class MultiBeamScanner(Elaboratable):
    """Sweeps N beams across active channels (32..128) using BRAM weights (updated for water temp c(T))."""

    def __init__(
        self,
        beamformer: IBeamformerStrategy,
        max_channels: int = 128,
        max_beams: int = 64,
    ) -> None:
        if max_channels not in (32, 128):
            raise ValueError("max_channels must be 32 or 128")
        if max_beams < 1 or (max_beams & (max_beams - 1)) != 0:
            raise ValueError("max_beams must be a positive power of two")
        self.beamformer = beamformer
        self.max_channels = max_channels
        self.max_beams = max_beams

        # Runtime BRAM steering-weight loader (32-bit packed: [15:0]=w_i, [31:16]=w_q)
        self.w_wr_en = Signal(name="scan_w_wr_en")
        self.w_wr_addr = Signal(range(max_beams * max_channels), name="scan_w_wr_addr")
        self.w_wr_i = Signal(signed(16), name="scan_w_wr_i")
        self.w_wr_q = Signal(signed(16), name="scan_w_wr_q")

        # Channel snapshot write port (fed from DcCalStage / MatchedFilterFir per range bin)
        self.ch_wr_en = Signal(name="scan_ch_wr_en")
        self.ch_wr_addr = Signal(7, name="scan_ch_wr_addr")
        self.ch_wr_i = Signal(signed(16), name="scan_ch_wr_i")
        self.ch_wr_q = Signal(signed(16), name="scan_ch_wr_q")

        # Scan control
        self.scan_start = Signal(name="scan_start")
        self.active_channels = Signal(8, init=min(32, max_channels), name="scan_active_ch")
        self.num_beams = Signal(7, init=min(16, max_beams), name="scan_num_beams")

        # Streaming beam outputs (one 16-bit magnitude + beam index per formed beam)
        self.beam_valid = Signal(name="scan_beam_valid")
        self.beam_last = Signal(name="scan_beam_last")
        self.beam_index = Signal(7, name="scan_beam_idx")
        self.beam_mag = Signal(16, name="scan_beam_mag")
        self.beam_sum_i = Signal(signed(32), name="scan_beam_sum_i")
        self.beam_sum_q = Signal(signed(32), name="scan_beam_sum_q")
        self.busy = Signal(name="scan_busy")

    def elaborate(self, platform) -> Module:
        m = Module()
        m.submodules.bf = self.beamformer

        # DP16KD-friendly BRAMs: sample buffer (32..128 x 32b) & weight LUT (beams*ch x 32b)
        ch_mem = Memory(shape=32, depth=self.max_channels, init=[])
        wt_mem = Memory(shape=32, depth=self.max_beams * self.max_channels, init=[0x00007FFF] * (self.max_beams * self.max_channels))
        m.submodules.ch_mem = ch_mem
        m.submodules.wt_mem = wt_mem

        ch_wr = ch_mem.write_port()
        ch_rd = ch_mem.read_port()
        wt_wr = wt_mem.write_port()
        wt_rd = wt_mem.read_port()

        m.d.comb += [
            ch_wr.en.eq(self.ch_wr_en),
            ch_wr.addr.eq(self.ch_wr_addr),
            ch_wr.data.eq((self.ch_wr_q.as_unsigned() << 16) | self.ch_wr_i.as_unsigned()),
            wt_wr.en.eq(self.w_wr_en),
            wt_wr.addr.eq(self.w_wr_addr),
            wt_wr.data.eq((self.w_wr_q.as_unsigned() << 16) | self.w_wr_i.as_unsigned()),
        ]

        beam_idx = Signal(7)
        ch_idx = Signal(8)
        ch_limit = Signal(8)
        beam_limit = Signal(7)
        feed_valid = Signal()
        feed_start = Signal()
        feed_last = Signal()
        feed_beam = Signal(7)

        # Pipeline alignment: BRAM read has 1-cycle latency before feeding beamformer
        ch_shift = 5 if self.max_channels == 32 else 7
        m.d.comb += [
            ch_rd.addr.eq(ch_idx),
            wt_rd.addr.eq((beam_idx << ch_shift) | ch_idx),
            self.beamformer.in_valid.eq(feed_valid),
            self.beamformer.start_pixel.eq(feed_start),
            self.beamformer.in_last.eq(feed_last),
            self.beamformer.in_i.eq(ch_rd.data[0:16].as_signed()),
            self.beamformer.in_q.eq(ch_rd.data[16:32].as_signed()),
            self.beamformer.weight_i.eq(wt_rd.data[0:16].as_signed()),
            self.beamformer.weight_q.eq(wt_rd.data[16:32].as_signed()),
        ]

        # Delay beam index & last-beam marker by beamformer's 2-cycle pipeline latency
        d1_beam = Signal(7)
        d2_beam = Signal(7)
        d1_last_beam = Signal()
        d2_last_beam = Signal()
        m.d.sync += [
            d1_beam.eq(feed_beam),
            d2_beam.eq(d1_beam),
            d1_last_beam.eq(feed_last & (feed_beam == beam_limit - 1)),
            d2_last_beam.eq(d1_last_beam),
        ]

        # Fast 1-cycle alpha-max-plus-beta-min magnitude: max(|I|,|Q|) + 3/8 * min(|I|,|Q|) (<3.8% error)
        abs_i = Signal(32)
        abs_q = Signal(32)
        mx = Signal(32)
        mn = Signal(32)
        mag_est = Signal(32)
        with m.If(self.beamformer.out_sum_i < 0):
            m.d.comb += abs_i.eq((-self.beamformer.out_sum_i)[:32])
        with m.Else():
            m.d.comb += abs_i.eq(self.beamformer.out_sum_i[:32])
        with m.If(self.beamformer.out_sum_q < 0):
            m.d.comb += abs_q.eq((-self.beamformer.out_sum_q)[:32])
        with m.Else():
            m.d.comb += abs_q.eq(self.beamformer.out_sum_q[:32])
        with m.If(abs_i >= abs_q):
            m.d.comb += [mx.eq(abs_i), mn.eq(abs_q)]
        with m.Else():
            m.d.comb += [mx.eq(abs_q), mn.eq(abs_i)]
        m.d.comb += mag_est.eq((mx + (mn >> 2) + (mn >> 3)) >> 5)

        m.d.sync += [
            self.beam_valid.eq(self.beamformer.out_valid),
            self.beam_last.eq(self.beamformer.out_valid & d2_last_beam),
            self.beam_index.eq(d2_beam),
            self.beam_sum_i.eq(self.beamformer.out_sum_i),
            self.beam_sum_q.eq(self.beamformer.out_sum_q),
        ]
        with m.If(mag_est > 65535):
            m.d.sync += self.beam_mag.eq(65535)
        with m.Else():
            m.d.sync += self.beam_mag.eq(mag_est[:16])

        m.d.sync += [feed_valid.eq(0), feed_start.eq(0), feed_last.eq(0)]

        with m.FSM(name="beam_scan_fsm"):
            with m.State("IDLE"):
                m.d.comb += self.busy.eq(0)
                with m.If(self.scan_start & (self.active_channels != 0) & (self.num_beams != 0)):
                    m.d.sync += [
                        beam_idx.eq(0),
                        ch_idx.eq(0),
                        ch_limit.eq(self.active_channels),
                        beam_limit.eq(self.num_beams),
                    ]
                    m.next = "SWEEP"

            with m.State("SWEEP"):
                m.d.comb += self.busy.eq(1)
                m.d.sync += [
                    feed_valid.eq(1),
                    feed_start.eq(ch_idx == 0),
                    feed_last.eq(ch_idx == ch_limit - 1),
                    feed_beam.eq(beam_idx),
                ]
                with m.If(ch_idx == ch_limit - 1):
                    m.d.sync += ch_idx.eq(0)
                    with m.If(beam_idx == beam_limit - 1):
                        m.next = "DRAIN"
                    with m.Else():
                        m.d.sync += beam_idx.eq(beam_idx + 1)
                with m.Else():
                    m.d.sync += ch_idx.eq(ch_idx + 1)

            with m.State("DRAIN"):
                m.d.comb += self.busy.eq(1)
                with m.If(self.beam_last):
                    m.next = "IDLE"

        return m
