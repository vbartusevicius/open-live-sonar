"""Streaming SDR SDRAM controller for the Colorlight i9 onboard M12L64322A (U18).

M12L64322A (ESMT): 4 banks x 512K x 32 bit = 8 MB. Row = 11 bits
(A0..A10 => 2048 rows/bank), column = 8 bits (A0..A7 => 256 words/row),
4 banks, CL2, BL4. Auto-precharge via A10. Refresh: 8192 rows / 64 ms
-> AUTO REFRESH every <= 7.8 us (8192 autorefreshes per 64 ms; banks
interleave).

Word-address decode (21-bit, 2M words = full 8 MB):
  col  = addr[7:0]    (256 words/row, BL4 bursts on aligned boundaries)
  bank = addr[9:8]    (4)
  row  = addr[20:10]  (2048)  -> 2048 x 4 x 256 = 2M words.

SDR SDRAM bursts cannot stall: this controller prefetches 4 words into
local buffers before issuing WR, and captures all 4 read beats into a
buffer before draining to the client -- wr_ready/rd_ready back-pressure
only applies BETWEEN bursts. Write stream requires word addresses aligned
to 4 (guaranteed by the capture sequencer starting at 0).

Refresh is serviced between bursts (ref_pending); capture never loses
samples because the client-side packer FIFO covers refresh gaps.
Timing constants are conservative for <= 125 MHz sys clock.
"""

from __future__ import annotations

from amaranth import Array, Elaboratable, Module, Signal
from amaranth.lib.fifo import SyncFIFO

NOP = 0b0111  # RAS CAS WE
ACT = 0b0011
RD = 0b0101
WR = 0b0100
PRE = 0b0010
REF = 0b0001
LMR = 0b0000


class SdramStreamCtrl(Elaboratable):
    """Init + refresh + same-row-chained BL4 write/read streams."""

    def __init__(self, clk_hz: int = 80_000_000) -> None:
        self.clk_hz = clk_hz
        self.init_wait = clk_hz // 5000               # 200 us
        self.refresh_cycles = clk_hz * 78 // 10_000   # ~7.8 us
        self.t_rcd = 3
        self.t_rp = 3
        self.t_cl = 3        # CL2 + 1 register margin
        self.t_mrd = 3
        self.t_rfc = 10
        self.t_wr = 3        # write recovery before autoprecharge completes

        # Write stream (capture): word granularity, 4-aligned addresses
        self.wr_valid = Signal(name="sd_wr_valid")
        self.wr_ready = Signal(name="sd_wr_ready")
        self.wr_data = Signal(32, name="sd_wr_data")
        self.wr_addr = Signal(21, name="sd_wr_addr")   # word addr of FIRST word
        self.wr_start = Signal(name="sd_wr_start")
        self.wr_stop = Signal(name="sd_wr_stop")

        # Read stream (send): rd_len words from rd_addr
        self.rd_start_req = Signal(name="sd_rd_start")
        self.rd_addr = Signal(21, name="sd_rd_addr")
        self.rd_len = Signal(21, name="sd_rd_len")
        self.rd_valid = Signal(name="sd_rd_valid")
        self.rd_ready = Signal(init=1, name="sd_rd_ready")
        self.rd_data = Signal(32, name="sd_rd_data")
        self.rd_done = Signal(name="sd_rd_done")

        # SDRAM pins
        self.sd_ras_n = Signal(init=1, name="sd_ras_n")
        self.sd_cas_n = Signal(init=1, name="sd_cas_n")
        self.sd_we_n = Signal(init=1, name="sd_we_n")
        self.sd_ba = Signal(2, name="sd_ba")
        self.sd_a = Signal(11, name="sd_a")
        self.sd_dq_o = Signal(32, name="sd_dq_o")
        self.sd_dq_i = Signal(32, name="sd_dq_i")
        self.sd_dq_oe = Signal(name="sd_dq_oe")
        self.ready = Signal(name="sd_ready")
        self.fault = Signal(name="sd_fault")
        self.writing = Signal(name="sd_writing")
        self.reading = Signal(name="sd_reading")

    def elaborate(self, platform) -> Module:
        m = Module()
        wait = Signal(range(self.init_wait))
        ref_cnt = Signal(range(self.refresh_cycles))
        ref_pending = Signal()
        n = Signal(10)
        ref_seq = Signal(4)

        cur_addr = Signal(21)
        burst_addr = Signal(21)
        stop_seen = Signal()
        beat = Signal(3)
        drain = Signal(3)
        # 16-word write FIFO: chained BL4 bursts (WR_ISSUE+WR_BEATS = 4 cyc /
        # 4 words = ~78 Mw/s @ 80 MHz) cover 64ch x 24w x 2.16 MSPS =
        # 51.9 Mw/s with margin for refresh (~22 cyc / 624) and row-wrap gaps.
        # SyncFIFO (LUT-RAM w/ independent pointers) replaces the previous
        # shift-register wbuf: its dynamic tail-decode + shift cone was a
        # 100 MHz critical path.
        WF = 16
        wfifo = SyncFIFO(width=32, depth=WF)
        m.submodules.wfifo = wfifo
        last_w = Signal(32)          # for the multi-of-4 tail pad
        rbuf = Array(Signal(32, name=f"rbuf{i}") for i in range(4))
        rd_left = Signal(21)
        last_in_row = Signal()
        rd_ap = Signal()             # burst in flight carried autoprecharge
        wr_ap = Signal()             # write burst in flight carried A10

        def issue(cmd, ba=0, a=0):
            return [self.sd_ras_n.eq((cmd >> 2) & 1), self.sd_cas_n.eq((cmd >> 1) & 1),
                    self.sd_we_n.eq(cmd & 1), self.sd_ba.eq(ba), self.sd_a.eq(a)]

        # col of current burst; last burst in row when col >= 252
        col = burst_addr[0:8]
        m.d.comb += last_in_row.eq(col[2:8] == 0x3F)

        m.d.sync += [issue(NOP), self.rd_done.eq(0)]
        m.d.comb += self.rd_valid.eq(0)

        # ---- write prefetch FIFO (head = wfifo.r_data, FWFT) ----
        pop_t = Signal()
        flush_w = Signal()   # drain residue in IDLE (defensive; normal stops empty it)
        m.d.comb += [
            # wr_ready is only legal inside the write stream: pushes outside
            # it are ignored so no stale word can enter a later stream
            self.wr_ready.eq(0),
            self.sd_dq_o.eq(wfifo.r_data),
            self.sd_dq_oe.eq(0),
            wfifo.w_data.eq(self.wr_data),
            wfifo.w_en.eq(self.wr_valid & self.wr_ready & wfifo.w_rdy),
            wfifo.r_en.eq(wfifo.r_rdy & (pop_t | flush_w)),
        ]
        with m.If(wfifo.w_en & wfifo.w_rdy):
            m.d.sync += last_w.eq(self.wr_data)

        with m.If(ref_cnt == self.refresh_cycles - 1):
            m.d.sync += [ref_cnt.eq(0), ref_pending.eq(1)]
        with m.Else():
            m.d.sync += ref_cnt.eq(ref_cnt + 1)
        with m.If(self.wr_stop):
            m.d.sync += stop_seen.eq(1)

        # Request latch: seq pulses wr_start/rd_start_req for 1 tick; if the
        # ctrl is mid-burst (WR_WRAP/refresh/...) the pulse would be lost.
        wr_pending = Signal()
        rd_pending = Signal()
        rd_addr_l = Signal(21)
        rd_len_l = Signal(21)
        wr_addr_l = Signal(21)
        with m.If(self.wr_start):
            m.d.sync += [wr_pending.eq(1), wr_addr_l.eq(self.wr_addr)]
        with m.If(self.rd_start_req):
            m.d.sync += [rd_pending.eq(1), rd_addr_l.eq(self.rd_addr),
                         rd_len_l.eq(self.rd_len)]

        with m.FSM(name="sdram_fsm"):
            with m.State("INIT_WAIT"):
                with m.If(wait == self.init_wait - 1):
                    m.d.sync += [issue(PRE, 0, 1 << 10), n.eq(self.t_rp), ref_seq.eq(0)]
                    m.next = "INIT"
                with m.Else():
                    m.d.sync += wait.eq(wait + 1)

            with m.State("INIT"):
                with m.If(n == 0):
                    with m.If(ref_seq < 8):
                        m.d.sync += [issue(REF), n.eq(self.t_rfc), ref_seq.eq(ref_seq + 1)]
                    with m.Else():
                        m.d.sync += [issue(LMR, 0, 0x022), n.eq(self.t_mrd)]  # CL2 BL4
                        m.next = "INIT_LMR"
                with m.Else():
                    m.d.sync += n.eq(n - 1)

            with m.State("INIT_LMR"):
                with m.If(n == 0):
                    m.d.sync += self.ready.eq(1)
                    m.next = "IDLE"
                with m.Else():
                    m.d.sync += n.eq(n - 1)

            with m.State("IDLE"):
                # drain any residue so a new write stream always starts empty
                m.d.comb += flush_w.eq(1)
                with m.If(ref_pending):
                    m.d.sync += [issue(REF), n.eq(self.t_rfc), ref_pending.eq(0)]
                    m.next = "WAIT_N"
                with m.Elif(wr_pending):
                    m.d.sync += [
                        cur_addr.eq(wr_addr_l), burst_addr.eq(wr_addr_l),
                        issue(ACT, wr_addr_l[8:10], wr_addr_l[10:21]),
                        n.eq(self.t_rcd), self.writing.eq(1), stop_seen.eq(0),
                        wr_pending.eq(0),
                    ]
                    m.next = "WAIT_N_FILL"
                with m.Elif(rd_pending):
                    m.d.sync += [
                        cur_addr.eq(rd_addr_l), burst_addr.eq(rd_addr_l),
                        rd_left.eq(rd_len_l),
                        issue(ACT, rd_addr_l[8:10], rd_addr_l[10:21]),
                        n.eq(self.t_rcd), self.reading.eq(1), rd_pending.eq(0),
                    ]
                    m.next = "WAIT_N_RD"

            with m.State("WAIT_N"):
                with m.If(n == 0):
                    m.next = "IDLE"
                with m.Else():
                    m.d.sync += n.eq(n - 1)

            # ---------- write stream ----------
            with m.State("WAIT_N_FILL"):
                with m.If(n == 0):
                    m.next = "WR_FILL"
                with m.Else():
                    m.d.sync += n.eq(n - 1)

            with m.State("WR_FILL"):
                # Row open; wait for >=4 words (or the padded tail) before the
                # next chained burst. Refresh preempts: close the row, service
                # REF in WR_WRAP, then re-ACT and resume filling.
                m.d.comb += self.wr_ready.eq(wfifo.w_rdy)
                with m.If(wfifo.level >= 4):
                    m.next = "WR_ISSUE"
                with m.Elif(stop_seen & (wfifo.level == 0)):
                    m.next = "WR_PRE_CLOSE"
                with m.Elif(stop_seen & (wfifo.level[:2] != 0)):
                    # tail pad to a multiple of 4 (producer writes 24-word
                    # samples — already burst-aligned — so this only covers
                    # a truncated final burst)
                    m.d.comb += [wfifo.w_data.eq(last_w),
                                 wfifo.w_en.eq(wfifo.w_rdy)]
                with m.Elif(ref_pending):
                    m.next = "WR_PRE_CLOSE"

            with m.State("WR_ISSUE"):
                # issue(WR) is registered: the command (and its A10 flag)
                # lands on the pins next cycle, i.e. during WR_BEATS beat 0.
                # Head word must stay wbuf[0] through that cycle, so popping
                # only happens in WR_BEATS (one pop per data beat).
                m.d.comb += self.wr_ready.eq(wfifo.w_rdy)
                m.d.sync += [
                    issue(WR, burst_addr[8:10],
                          (last_in_row << 10) | burst_addr[0:8]),
                    wr_ap.eq(last_in_row),
                    beat.eq(0),
                    cur_addr.eq(burst_addr + 4),
                    burst_addr.eq(burst_addr + 4),
                ]
                m.next = "WR_BEATS"

            with m.State("WR_BEATS"):
                # 4 data beats: beat k drives wbuf head = word k of the burst,
                # captured by the model while the WR command is on the pins.
                m.d.comb += [pop_t.eq(1), self.wr_ready.eq(wfifo.w_rdy),
                             self.sd_dq_oe.eq(1)]
                m.d.sync += beat.eq(beat + 1)
                with m.If(beat == 3):
                    with m.If(wr_ap):
                        # auto-precharge fired; wait tWR+tRP then refresh/ACT
                        m.d.sync += n.eq(self.t_wr + self.t_rp)
                        m.next = "WR_WRAP"
                    with m.Elif(wfifo.level >= 4):
                        # chained: next WR cmd registers this cycle and lands
                        # on the pins right after the last beat — no DQ gap
                        m.d.sync += [
                            issue(WR, burst_addr[8:10],
                                  (last_in_row << 10) | burst_addr[0:8]),
                            wr_ap.eq(last_in_row),
                            beat.eq(0),
                            cur_addr.eq(burst_addr + 4),
                            burst_addr.eq(burst_addr + 4),
                        ]
                    with m.Elif(stop_seen & (wfifo.level == 0)):
                        m.next = "WR_PRE_CLOSE"
                    with m.Elif(ref_pending):
                        m.next = "WR_PRE_CLOSE"
                    with m.Else():
                        m.next = "WR_FILL"

            with m.State("WR_PRE_CLOSE"):
                # close the open row before REF/stop (row-wrap uses WR's A10)
                m.d.sync += [issue(PRE, 0, 1 << 10), n.eq(self.t_rp)]
                m.next = "WR_WRAP"

            with m.State("WR_WRAP"):
                with m.If(n == 0):
                    with m.If(ref_pending):
                        m.d.sync += [issue(REF), n.eq(self.t_rfc), ref_pending.eq(0)]
                    with m.Elif(stop_seen):
                        m.d.sync += [self.writing.eq(0), issue(PRE, 0, 1 << 10),
                                     n.eq(self.t_rp)]
                        m.next = "WAIT_N"
                    with m.Else():
                        m.d.sync += [
                            issue(ACT, burst_addr[8:10], burst_addr[10:21]),
                            n.eq(self.t_rcd),
                        ]
                        m.next = "WAIT_N_FILL"
                with m.Else():
                    m.d.sync += n.eq(n - 1)

            # ---------- read stream ----------
            with m.State("WAIT_N_RD"):
                with m.If(n == 0):
                    m.d.sync += [
                        issue(RD, burst_addr[8:10],
                              (last_in_row << 10) | burst_addr[0:8]),
                        n.eq(self.t_cl + 4),  # CL + burst beats, then capture
                        beat.eq(0),
                        rd_ap.eq(last_in_row),
                    ]
                    m.next = "RD_WAIT_DATA"
                with m.Else():
                    m.d.sync += n.eq(n - 1)

            with m.State("RD_WAIT_DATA"):
                # capture the 4 burst beats unconditionally (CL offset = t_cl)
                with m.If(n <= 3):
                    m.d.sync += [rbuf[beat[:2]].eq(self.sd_dq_i), beat.eq(beat + 1)]
                    with m.If(beat == 3):
                        m.d.sync += [
                            drain.eq(0),
                            rd_left.eq(rd_left - 4),
                            burst_addr.eq(burst_addr + 4),
                            cur_addr.eq(burst_addr + 4),
                        ]
                        m.next = "RD_DRAIN"
                with m.Else():
                    m.d.sync += n.eq(n - 1)

            with m.State("RD_DRAIN"):
                # rd_valid is combinational with rd_data so the consumer sees
                # valid+data in the same cycle it asserts rd_ready; drain only
                # advances on the shared handshake edge (no dropped beats).
                m.d.comb += [self.rd_valid.eq(1),
                             self.rd_data.eq(rbuf[drain[:2]])]
                with m.If(self.rd_ready):
                    with m.If(drain == 3):
                        with m.If(rd_left == 0):
                            m.d.sync += [self.reading.eq(0), self.rd_done.eq(1),
                                         issue(PRE, 0, 1 << 10), n.eq(self.t_rp)]
                            m.next = "WAIT_N"
                        with m.Elif(rd_ap):
                            # autoprecharged row: wait, refresh if due, ACT
                            m.d.sync += n.eq(self.t_cl + self.t_rp)
                            m.next = "RD_WRAP"
                        with m.Else():
                            m.next = "WAIT_N_RD2"
                    with m.Else():
                        m.d.sync += drain.eq(drain + 1)

            with m.State("WAIT_N_RD2"):
                # same row still open (no autoprecharge) -> next RD directly
                m.d.sync += [
                    issue(RD, burst_addr[8:10], burst_addr[0:8]),
                    n.eq(self.t_cl + 4), beat.eq(0), rd_ap.eq(0),
                ]
                m.next = "RD_WAIT_DATA"

            with m.State("RD_WRAP"):
                # previous burst used autoprecharge; refresh if due, then ACT
                with m.If(n == 0):
                    with m.If(ref_pending):
                        m.d.sync += [issue(REF), n.eq(self.t_rfc), ref_pending.eq(0)]
                    with m.Else():
                        m.d.sync += [
                            issue(ACT, burst_addr[8:10], burst_addr[10:21]),
                            n.eq(self.t_rcd),
                        ]
                        m.next = "WAIT_N_RD"
                with m.Else():
                    m.d.sync += n.eq(n - 1)

        return m
