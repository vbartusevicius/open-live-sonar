"""Ethernet byte-stream MAC with CDC between `sync`, `eth_tx` (125 MHz) and
`eth_rx` (PHY RX clock) domains.

CDC strategy (nextpnr can't close Amaranth AsyncFIFO gray->bin pointer chains
at 125 MHz on ECP5-6):
  * TX (sync -> eth_tx): producer packs up to 16 tagged words into a register
    burst crossed by a toggle handshake; the eth_tx side drains it into a
    plain SyncFIFO.  Burst regs are quasi-static >16 cycles (MCP-style CDC);
    only fully buffered frames start streaming (desc fifo = frame length).
  * RX (eth_rx -> sync): line-rate capture into ping-pong DP16KD frame
    buffers; a depth-4 AsyncFIFO carries {buffer, err, length} descriptors
    (3-bit pointers close timing easily).  A frame is dropped if both
    buffers are still draining or it exceeds rx_depth.
"""

from __future__ import annotations

from amaranth import ClockSignal, Elaboratable, Module, Signal
from amaranth.hdl import Instance
from amaranth.lib.data import Array, unsigned
from amaranth.lib.memory import Memory
from amaranth.lib.cdc import FFSynchronizer
from amaranth.lib.fifo import AsyncFIFO, SyncFIFO
from amaranth.hdl import DomainRenamer

_RX_BUF_WORDS = 2048
_BURST = 16
_W_BYTE = 0x0000  # tag bit15=0: {last,byte}
_W_DESC = 0x8000  # tag bit15=1: frame length


class RgmiiPacketMac(Elaboratable):
    """Frame-buffered MAC glue for the B50612D RGMII interface.

    sync domain: tx_w_* frame byte stream in; rx_* decoded frame stream out.
    eth_tx: tx_en/tx_err/tx_byte -> RgmiiIoLogic.
    eth_rx: rx_dv_i/rx_err_i/rx_byte_i <- RgmiiIoLogic.
    """

    # desc_depth >= pkt_depth / 64: a frame on the wire is >= 64 B, so the
    # pkt fifo can never hold more frames than the desc fifo accepts.
    def __init__(self, pkt_depth: int = 2048, desc_depth: int = 64,
                 rx_depth: int = 2048, ifg_bytes: int = 12) -> None:
        assert rx_depth <= _RX_BUF_WORDS
        self.pkt_depth = pkt_depth
        self.desc_depth = desc_depth
        self.rx_depth = rx_depth
        self.ifg_bytes = ifg_bytes

        self.tx_w_data = Signal(8, name="mac_tx_w_data")
        self.tx_w_en = Signal(name="mac_tx_w_en")
        self.tx_w_last = Signal(name="mac_tx_w_last")
        self.tx_w_ready = Signal(name="mac_tx_w_ready")
        self.tx_w_overflow = Signal(name="mac_tx_w_ovf")

        self.tx_en = Signal(name="mac_tx_en")
        self.tx_err = Signal(name="mac_tx_err")
        self.tx_byte = Signal(8, name="mac_tx_byte")

        self.rx_dv_i = Signal(name="mac_rx_dv_i")
        self.rx_err_i = Signal(name="mac_rx_err_i")
        self.rx_byte_i = Signal(8, name="mac_rx_byte_i")

        self.rx_valid = Signal(name="mac_rx_valid")
        self.rx_byte = Signal(8, name="mac_rx_byte")
        self.rx_last = Signal(name="mac_rx_last")
        self.rx_err = Signal(name="mac_rx_err")

        self._ack_tog = Signal(name="cdc_ack_tog")

    # ---------------- TX path ----------------
    def _tx_path(self, m: Module, platform) -> None:
        # One 2048x9 DP16KD primitive, REGMODE_B=OUTREG: the read data comes
        # straight from the block's internal output register, so the
        # downstream path is routing-only — the Amaranth Memory wrapper's
        # width-adapter LUT between DOB and the read FF was the clk125
        # critical path (plain SyncFIFO -> 2048x9 LUT-RAM is worse).
        pk_produce = Signal(range(self.pkt_depth))
        pk_consume = Signal(range(self.pkt_depth))
        pk_level = Signal(range(self.pkt_depth + 1))
        pkt_w_en = Signal()
        pkt_w_data = Signal(9)
        pkt_r_en = Signal()
        w_ok = pkt_w_en & (pk_level != self.pkt_depth)
        if platform is None:
            # simulation model: identical 1-cycle registered-read latency
            mem = Memory(shape=unsigned(9), depth=self.pkt_depth, init=[])
            m.submodules.pkt_mem = mem
            mwp = mem.write_port(domain="eth_tx")
            mrp = mem.read_port(domain="eth_tx")
            m.d.comb += [
                mwp.addr.eq(pk_produce), mwp.data.eq(pkt_w_data),
                mwp.en.eq(w_ok),
                mrp.addr.eq(pk_consume), mrp.en.eq(pkt_r_en),
            ]
            rd_word = mrp.data
        else:
            # 2Kx9 DP16KD mode only; smaller depths (unit tests) take the
            # Amaranth Memory path above anyway
            assert self.pkt_depth == 2048
            dob = Signal(18)
            pk_clk = ClockSignal("eth_tx")
            m.submodules.pkt_bram = Instance(
                "DP16KD",
                p_DATA_WIDTH_A=9, p_DATA_WIDTH_B=9,
                p_REGMODE_A="NOREG", p_REGMODE_B="NOREG",
                p_RESETMODE="ASYNC", p_ASYNC_RESET_RELEASE="ASYNC",
                p_CSDECODE_A="0b000", p_CSDECODE_B="0b000",
                p_CLKAMUX="CLKA", p_CLKBMUX="CLKB",
                # READBEFOREWRITE: the only WRITEMODE enum the ECP5 chip db
                # maps on a raw DP16KD (NORMALWRITE aborts ecppack); produce
                # and consume pointers can never collide anyway.
                p_WRITEMODE_A="READBEFOREWRITE",
                p_WRITEMODE_B="READBEFOREWRITE",
                p_GSR="AUTO",
                i_CLKA=pk_clk, i_WEA=w_ok, i_CEA=1, i_OCEA=1,
                i_RSTA=0, i_CSA0=0, i_CSA1=0, i_CSA2=0,
                **{f"i_ADA{i}": pk_produce[i] if i < 11 else 0
                   for i in range(14)},
                **{f"i_DIA{i}": pkt_w_data[i] if i < 9 else 0
                   for i in range(18)},
                i_CLKB=pk_clk, i_WEB=0, i_CEB=1, i_OCEB=1,
                i_RSTB=0, i_CSB0=0, i_CSB1=0, i_CSB2=0,
                **{f"i_ADB{i}": pk_consume[i] if i < 11 else 0
                   for i in range(14)},
                **{f"i_DIB{i}": 0 for i in range(18)},
                **{f"o_DOB{i}": dob[i] for i in range(18)},
            )
            rd_word = dob[0:9]
        self.dbg_wok = Signal(32)
        self.dbg_wokw = Signal(16)
        m.d.eth_tx += [self.dbg_wok.eq(self.dbg_wok + w_ok), self.dbg_wokw.eq(pkt_w_data)]
        with m.If(w_ok):
            m.d.eth_tx += pk_produce.eq(pk_produce + 1)
        with m.If(pkt_r_en):
            m.d.eth_tx += pk_consume.eq(pk_consume + 1)
        with m.If(w_ok & ~pkt_r_en):
            m.d.eth_tx += pk_level.eq(pk_level + 1)
        with m.Elif(pkt_r_en & ~w_ok):
            m.d.eth_tx += pk_level.eq(pk_level - 1)

        desc = SyncFIFO(width=15, depth=self.desc_depth)
        m.submodules.desc = DomainRenamer("eth_tx")(desc)

        # Burst staging is a shift register (newest at cdc_buf[0]) so every
        # staging FF has a single fan-in — a dynamic-index write would build
        # a 16-way mux chain that fails 125 MHz timing closure.  The drain
        # side therefore iterates high index -> low (arrival order).
        cnt = Signal(5)
        w_len = Signal(15)
        cdc_buf = Array(Signal(16, name=f"cdb{i}") for i in range(_BURST))
        cdc_n = Signal(5)
        req_tog = Signal()
        commit_active = Signal()
        pend_desc = Signal()
        desc_word = Signal(15)

        # 1-deep skid register on the byte input: the producer's byte cone
        # (FLS1 -> UDP/IP headers -> rgmii FCS -> this port) landed on the
        # cdb shift-register D inputs in one cycle — the 100 MHz critical
        # path.  in_v drains into cdb in the cycle it is set, so the
        # interface still accepts one byte/cycle; it only stalls when a
        # pending desc word preempts the shift slot.
        in_v = Signal()
        in_byte = Signal(8)
        in_last = Signal()

        level_s = Signal.like(pk_level)
        m.submodules += FFSynchronizer(pk_level, level_s, o_domain="sync")
        # space_ok registered: keeps the 12-bit level comparator out of the
        # producer FF D-input cones (was the 100 MHz critical path)
        space_ok_r = Signal(init=0)
        m.d.sync += space_ok_r.eq(level_s < (self.pkt_depth - 4 * _BURST))
        ack_s = Signal()
        m.d.comb += self.tx_w_ready.eq(
            ~commit_active & ~pend_desc & space_ok_r)
        m.submodules += FFSynchronizer(self._ack_tog, ack_s, o_domain="sync")
        with m.If(commit_active & (ack_s == req_tog)):
            m.d.sync += commit_active.eq(0)

        # Append at index cnt (oldest lands at 0). The write side pays a
        # static CE decode in clk80 where there is slack; the eth_tx drain
        # side then needs no variable-index mux — the old cdc_buf[drain_i]
        # 16:1 mux was the clk125 critical path.
        def push_word(word):
            for i in range(_BURST):
                with m.If(cnt == i):
                    m.d.sync += cdc_buf[i].eq(word)

        def do_commit(n_words):
            return [cdc_n.eq(n_words), req_tog.eq(~req_tog),
                    commit_active.eq(1), cnt.eq(0)]

        with m.If(pend_desc & ~commit_active):
            # length word joins the open burst (newest slot) or commits alone
            push_word(_W_DESC | desc_word)
            m.d.sync += [pend_desc.eq(0)]
            m.d.sync += do_commit(cnt + 1)

        # a held in_v byte must not overwrite a burst while the eth_tx
        # side is still draining it (commit_active) — that corrupted the
        # frame mid-flight (dropped head byte + duplicated tail byte)
        with m.Elif(in_v & ~commit_active):
            push_word(_W_BYTE | (in_last << 8) | in_byte)
            self.dbg_push = getattr(self, 'dbg_push', Signal(32))
            self.dbg_pushw = getattr(self, 'dbg_pushw', Signal(16))
            m.d.sync += [self.dbg_push.eq(self.dbg_push + 1), self.dbg_pushw.eq(in_byte)]
            m.d.sync += in_v.eq(0)
            m.d.sync += w_len.eq(w_len + 1)
            with m.If(in_last):
                m.d.sync += [pend_desc.eq(1), desc_word.eq(w_len + 1),
                             w_len.eq(0)]
            with m.If(cnt == _BURST - 1):
                m.d.sync += do_commit(_BURST)
            with m.Else():
                m.d.sync += cnt.eq(cnt + 1)

        with m.If(self.tx_w_en & self.tx_w_ready):
            m.d.sync += [in_v.eq(1), in_byte.eq(self.tx_w_data),
                         in_last.eq(self.tx_w_last)]

        with m.If(self.tx_w_en & ~self.tx_w_ready):
            m.d.sync += self.tx_w_overflow.eq(1)

        # ---- eth_tx: burst drain + frame streaming ----
        req_s = Signal()
        m.submodules += FFSynchronizer(req_tog, req_s, o_domain="eth_tx")
        req_d = Signal()
        # req_d must only track req_s when the IDLE state actually consumes a
        # commit edge — updating it every cycle drops commits that land while
        # the FSM is draining/streaming, deadlocking commit_active in sync.
        n_left = Signal(5)
        # Drain-side copy, written only in eth_tx: cdc_buf is quasi-static
        # throughout a commit (the handshake keeps it stable >16 cycles),
        # so a bit-parallel copy is safe CDC; dsh then pops index 0 with a
        # pure shift — no mux at all on the 125 MHz side.
        dsh = Array(Signal(16, name=f"dsh{i}") for i in range(_BURST))
        e_r = Signal(16)  # registered burst word: keeps the mux out of
        # the fifo write-enable cone (was the 125 MHz critical path)
        m.d.comb += [
            desc.w_en.eq(0), pkt_w_en.eq(0),
        ]
        m.d.eth_tx += [self.tx_err.eq(0), self.tx_en.eq(0)]

        frame_len = Signal(16)
        ifg = Signal(5)
        remaining = Signal(16)
        level_ok = Signal()
        # Read pipeline: pkt.r_data is a DP16KD output (~5.8 ns tCO); the
        # comb tag->tx_byte/tag->r_en cone missed 137.5 MHz margin.  The
        # stream therefore reads a fixed word count (no over-read of the
        # next frame) through a registered stage.
        rd_v = Signal()
        rd_v2 = Signal()
        rd_byte = Signal(8)
        rd_last = Signal()
        with m.FSM(domain="eth_tx", name="mac_tx_fsm"):
            with m.State("IDLE"):
                with m.If(desc.r_rdy):
                    m.d.comb += desc.r_en.eq(1)
                    m.d.eth_tx += frame_len.eq(desc.r_data)
                    m.next = "WAIT_LEVEL"
                with m.Elif(req_s != req_d):
                    m.d.eth_tx += [n_left.eq(cdc_n), req_d.eq(req_s)]
                    m.next = "BURST_L"
            with m.State("BURST_L"):
                # parallel quasi-static copy, no mux
                m.d.eth_tx += [dsh[i].eq(cdc_buf[i]) for i in range(_BURST)]
                m.next = "BURST"
            with m.State("BURST"):
                # oldest at fixed index 0; pop it and shift down
                m.d.eth_tx += [e_r.eq(dsh[0]),
                               *[dsh[i].eq(dsh[i + 1])
                                 for i in range(_BURST - 1)]]
                m.next = "BURST_W"
            self.dbg_er = getattr(self, 'dbg_er', Signal(16))
            self.dbg_nl = getattr(self, 'dbg_nl', Signal(8))
            m.d.eth_tx += [self.dbg_er.eq(e_r), self.dbg_nl.eq(n_left)]
            with m.State("BURST_W"):
                with m.If(e_r[15]):
                    m.d.comb += [desc.w_en.eq(1), desc.w_data.eq(e_r[0:15])]
                with m.Else():
                    m.d.comb += [pkt_w_en.eq(1), pkt_w_data.eq(e_r[0:9])]
                m.d.eth_tx += n_left.eq(n_left - 1)
                with m.If(n_left == 1):
                    m.d.eth_tx += self._ack_tog.eq(~self._ack_tog)
                    m.next = "IDLE"
                with m.Else():
                    m.next = "BURST"
            with m.State("WAIT_LEVEL"):
                # registered level compare: the level adder + 16-bit
                # comparator in the next-state cone missed 125 MHz
                m.d.eth_tx += level_ok.eq(pk_level >= frame_len)
                with m.If(level_ok):
                    m.d.eth_tx += remaining.eq(frame_len)
                    m.next = "STREAM"
            with m.State("STREAM"):
                m.d.comb += pkt_r_en.eq(remaining != 0)
                with m.If(remaining != 0):
                    m.d.eth_tx += remaining.eq(remaining - 1)
                # two valid stages: DP16KD OUTREG data -> rd_byte -> tx
                # (rd_byte(t+1) = rd_word(t) = word for the read at t-1,
                # so tx_en pairs with rd_v2)
                m.d.eth_tx += [
                    rd_v.eq(pkt_r_en),
                    rd_v2.eq(rd_v),
                    rd_byte.eq(rd_word[0:8]),
                    rd_last.eq(rd_word[8]),
                    self.tx_en.eq(rd_v2),
                    self.tx_byte.eq(rd_byte),
                ]
                with m.If(rd_v2 & rd_last):
                    # rd_v* are only assigned in STREAM; stale 1s would
                    # emit phantom bytes on the next frame's first cycles
                    m.d.eth_tx += [ifg.eq(self.ifg_bytes - 1),
                                   rd_v.eq(0), rd_v2.eq(0)]
                    m.next = "IFG"
            with m.State("IFG"):
                with m.If(ifg == 0):
                    m.next = "IDLE"
                with m.Else():
                    m.d.eth_tx += ifg.eq(ifg - 1)

    # ---------------- RX path ----------------
    def _rx_path(self, m: Module) -> None:
        mem = Memory(shape=unsigned(9), depth=2 * _RX_BUF_WORDS, init=[])
        m.submodules.rx_mem = mem
        wp = mem.write_port(domain="eth_rx")
        rp = mem.read_port(domain="sync")
        # {sel[12], err[11], len[10:0]}
        d = AsyncFIFO(width=13, depth=4, w_domain="eth_rx", r_domain="sync")
        m.submodules.desc_rx = d

        w_sel = Signal()
        w_idx = Signal(range(_RX_BUF_WORDS))
        w_err = Signal()
        drop = Signal()
        m.d.eth_rx += d.w_en.eq(0)
        m.d.comb += wp.en.eq(0)
        with m.If(self.rx_dv_i & ~drop):
            m.d.comb += [
                wp.addr.eq((w_sel << 11) | w_idx),
                wp.data.eq((self.rx_err_i << 8) | self.rx_byte_i),
                wp.en.eq(1),
            ]
            m.d.eth_rx += [w_idx.eq(w_idx + 1),
                           w_err.eq(w_err | self.rx_err_i)]
            with m.If(w_idx >= self.rx_depth - 1):
                m.d.eth_rx += drop.eq(1)
        with m.Elif(w_idx != 0):
            # end of frame: commit descriptor (or drop)
            with m.If(~drop & d.w_rdy):
                m.d.eth_rx += [
                    d.w_en.eq(1),
                    d.w_data.eq((w_sel << 12) | (w_err << 11) | w_idx),
                ]
            m.d.eth_rx += [w_sel.eq(~w_sel), w_idx.eq(0), w_err.eq(0),
                           drop.eq(0)]

        base = Signal(12)
        r_len = Signal(11)
        err_l = Signal()
        issue = Signal(11)
        out_i = Signal(11)
        issued = Signal()
        m.d.comb += [rp.addr.eq(base + issue), rp.en.eq(issue < r_len)]
        m.d.sync += [
            issued.eq(issue < r_len),
            self.rx_valid.eq(0), self.rx_last.eq(0), self.rx_err.eq(0),
        ]
        with m.If(issued):
            m.d.sync += [
                self.rx_valid.eq(1),
                self.rx_byte.eq(rp.data[0:8]),
                self.rx_err.eq(rp.data[8] | err_l),
                out_i.eq(out_i + 1),
            ]
            with m.If(out_i + 1 == r_len):
                m.d.sync += self.rx_last.eq(1)
        with m.FSM(name="mac_rx_rd"):
            with m.State("IDLE"):
                with m.If(d.r_rdy):
                    m.d.comb += d.r_en.eq(1)
                    m.d.sync += [
                        base.eq(d.r_data[12] << 11),
                        r_len.eq(d.r_data[0:11]),
                        err_l.eq(d.r_data[11]),
                        issue.eq(0), out_i.eq(0),
                    ]
                    m.next = "STREAM"
            with m.State("STREAM"):
                with m.If(issue < r_len):
                    m.d.sync += issue.eq(issue + 1)
                with m.If(issued & (out_i == r_len - 1)):
                    m.next = "IDLE"

    def elaborate(self, platform) -> Module:
        m = Module()
        self._tx_path(m, platform)
        self._rx_path(m)
        return m
