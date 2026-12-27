"""Ping capture sequencer: TX burst -> blanking -> TGC switch -> N samples to
SDRAM -> FLS1 RAW_CHUNK UDP datagrams with seq/CRC + resend support.

Data path: Ads7046Bank.sample_data (64 x 12b) -> dense packer (768 b =
24 words/sample = 96 B) -> SDRAM write stream. Send path: SDRAM read ->
32 B chunk header + little-endian words in an FLS1 RAW_CHUNK frame.

Chunk payload layout (little-endian, 32 B header + n_words*4 B data):
  word0: chunk_idx u16 | chunk_count u16   word1: word_offset u32
  word2: n_words u16 | flags u16           word3: ping_seq u32
  word4: fs_hz u32                         word5: temp_raw u16 | hv_raw u16
  word6: n_samples u32                     word7: settings_id u32
  data : 768-bit little-endian bitstream/sample (word w = bits[32w..32w+31],
         lane i = bits[12i..12i+11]).

Capacity: writes never exceed CAP_WORDS; a sample crossing the top of
memory is dropped and `overflow` latched — addresses never wrap. Resend
re-reads the resident window from SDRAM (no replay RAM).
"""

from __future__ import annotations

from amaranth import Array, Elaboratable, Module, Signal
from amaranth.lib.fifo import SyncFIFO

from ..comms.fls1_framer import Fls1Framer

# Power of two so every chunk computation is a shift (a /340 constant
# divider was the 100 MHz critical path). 256 w = 1024 B data + 32 B
# header < 1400 B UDP payload target.
CHUNK_WORDS = 256
CHUNK_SHIFT = 8
WORDS_PER_SAMPLE = 24      # 64 lanes * 12 b = 768 b = 24 words, dense
META_WORDS = 8
CAP_WORDS = 1 << 21        # M12L64322A: 2M words = 8 MB


class PingCaptureSequencer(Elaboratable):
    """One ping = TX + blank + capture to SDRAM + chunked UDP send."""

    def __init__(self, cap_words: int = CAP_WORDS) -> None:
        self.cap_words = cap_words
        # Command
        self.cmd_start = Signal(name="cap_cmd_start")
        self.abort = Signal(name="cap_abort")
        self.n_samples = Signal(18, init=8192, name="cap_n_samples")
        self.blank_samples = Signal(18, init=2048, name="cap_blank")
        self.gain_sample = Signal(18, init=4096, name="cap_gain_sw")

        # ADC + TX hookup
        self.adc_enable = Signal(name="cap_adc_en")
        self.sample_valid = Signal(name="cap_sample_valid")
        self.sample_data = Signal(64 * 12, name="cap_sample_data")
        self.tx_fire = Signal(name="cap_tx_fire")
        # TX_EN high only during the TX burst; contract requires TX_EN low
        # >= 50 us before the first RX sample (blank_samples >= 120 @
        # 2.4 MSPS).
        self.tx_en = Signal(name="cap_tx_en")
        self.tx_active = Signal(name="cap_tx_active")
        self.safety_inhibit = Signal(name="cap_safety_inhibit")
        self.gain_hi = Signal(name="cap_gain_hi")

        # SDRAM streams
        self.sd_wr_start = Signal(name="cap_sd_wr_start")
        self.sd_wr_addr = Signal(21, name="cap_sd_wr_addr")
        self.sd_wr_valid = Signal(name="cap_sd_wr_valid")
        self.sd_wr_ready = Signal(name="cap_sd_wr_ready")
        self.sd_wr_data = Signal(32, name="cap_sd_wr_data")
        self.sd_wr_stop = Signal(name="cap_sd_wr_stop")
        self.sd_rd_start = Signal(name="cap_sd_rd_start")
        self.sd_rd_addr = Signal(21, name="cap_sd_rd_addr")
        self.sd_rd_len = Signal(21, name="cap_sd_rd_len")
        self.sd_rd_valid = Signal(name="cap_sd_rd_valid")
        self.sd_rd_ready = Signal(name="cap_sd_rd_ready")
        self.sd_rd_data = Signal(32, name="cap_sd_rd_data")
        self.sd_rd_done = Signal(name="cap_sd_rd_done")

        # FLS1 payload tap
        self.pl_valid = Signal(name="cap_pl_valid")
        self.pl_ready = Signal(name="cap_pl_ready")
        self.pl_byte = Signal(8, name="cap_pl_byte")

        # Resend + telemetry snapshot
        self.resend_req = Signal(name="cap_resend_req")
        self.resend_chunk = Signal(16, name="cap_resend_chunk")
        self.temp_raw = Signal(16, name="cap_temp_raw")
        self.sensor_valid = Signal(name="cap_sensor_valid")
        self.hv_raw = Signal(16, name="cap_hv_raw")
        self.hv_valid, self.hv_present, self.hv_ready = Signal(name="cap_hv_valid"), \
            Signal(name="cap_hv_present"), Signal(name="cap_hv_ready")
        self.fs_hz = Signal(32, init=2_162_162, name="cap_fs_hz")
        self.settings_id = Signal(32, name="cap_settings_id")

        # FLS1 framer (created here so the core can wire it before elaboration)
        self.framer = Fls1Framer()

        # Status
        self.busy = Signal(name="cap_busy")
        self.ping_seq = Signal(32, name="cap_ping_seq")
        self.overflow = Signal(name="cap_overflow")
        self.done = Signal(name="cap_done")
        self.state_code = Signal(4, name="cap_state")

    def elaborate(self, platform) -> Module:
        m = Module()
        framer = self.framer
        m.submodules.framer = framer
        m.d.comb += [
            framer.msg_type.eq(0x0009),
            self.pl_ready.eq(framer.payload_ready),
            framer.payload_valid.eq(self.pl_valid),
            framer.payload_byte.eq(self.pl_byte),
            framer.timestamp_us.eq(0),
        ]

        # ---------------- sample packer ----------------
        # Dense serializer: emits shiftr[0:32] then shifts right 32 — zero
        # mux logic; the old lane mux tree was the critical path.
        shiftr = Signal(64 * 12)
        packing = Signal()
        word_sel = Signal(5)   # 0..23
        sample_cnt = Signal(18)
        # 32 deep covers SDRAM refresh/row-wrap stalls at ~0.65 word/cycle in
        CAP_FIFO = 32
        fifo = SyncFIFO(width=32, depth=CAP_FIFO)
        m.submodules.cap_fifo = fifo
        words_pushed = Signal(21)   # words pushed into the write stream
        total_words = Signal(21)    # words stored for this ping
        n_stored = Signal(18)       # samples actually packed (== meta n_samples)

        pack_word = Signal(32)
        m.d.comb += pack_word.eq(shiftr[0:32])

        rxd_cnt = Signal(18)  # every ADC frame seen during ACQ (incl. dropped)
        acq_active = Signal()
        # registered ADC pulse: the ADS7046 frame-counter compare cone into
        # this FSM was the clk80 critical path
        sv_q = Signal()
        m.d.sync += sv_q.eq(self.sample_valid)
        # registered capacity flag: words_pushed moves >= 24 cycles before
        # the next sv_q, so a 1-cycle-lagged compare is cycle-equivalent
        cap_ok = Signal()
        m.d.sync += cap_ok.eq(
            words_pushed <= self.cap_words - WORDS_PER_SAMPLE)
        # wr stream is comb (fifo head): a registered copy double-popped it
        m.d.comb += [
            self.sd_wr_valid.eq(fifo.r_rdy),
            self.sd_wr_data.eq(fifo.r_data),
            fifo.r_en.eq(fifo.r_rdy & self.sd_wr_ready),
            fifo.w_data.eq(pack_word),
        ]
        with m.If(sv_q & acq_active):
            m.d.sync += rxd_cnt.eq(rxd_cnt + 1)
            with m.If(~packing & cap_ok):
                m.d.sync += [
                    shiftr.eq(self.sample_data),
                    packing.eq(1),
                    word_sel.eq(0),
                    n_stored.eq(n_stored + 1),
                ]
            with m.Else():
                # still packing, or the sample would cross the top of the
                # 8 MB window — drop it; addresses never wrap
                m.d.sync += self.overflow.eq(1)

        push_now = packing & fifo.w_rdy
        m.d.comb += fifo.w_en.eq(push_now)
        with m.If(push_now):
            m.d.sync += [
                shiftr.eq(shiftr >> 32),
                word_sel.eq(word_sel + 1),
                words_pushed.eq(words_pushed + 1),
            ]
            with m.If(word_sel == WORDS_PER_SAMPLE - 1):
                m.d.sync += packing.eq(0)

        # ---------------- chunk sender ----------------
        meta = Array(Signal(32, name=f"cmeta{i}") for i in range(META_WORDS))
        word_idx = Signal(10)      # 0..META_WORDS+CHUNK_WORDS
        byte_pos = Signal(2)
        rd_word = Signal(32)
        rd_have = Signal()
        chunk = Signal(16)
        chunk_count = Signal(16)
        resend_rem = Signal(21)
        cur_n_words = Signal(10)
        send_active = Signal()
        last_word = Signal(10)

        want_rd = send_active & (word_idx >= META_WORDS) & (byte_pos == 0) & ~rd_have
        m.d.comb += self.sd_rd_ready.eq(want_rd)
        with m.If(self.sd_rd_valid & want_rd):
            m.d.sync += [rd_word.eq(self.sd_rd_data), rd_have.eq(1)]

        cur_word = Signal(32)
        with m.If(word_idx < META_WORDS):
            m.d.comb += cur_word.eq(meta[word_idx[:3]])
        with m.Else():
            m.d.comb += cur_word.eq(rd_word)


        # Valid-first handshake: pl_valid must not depend on pl_ready —
        # downstream (framer -> udp -> mac) only asserts ready when it sees
        # valid, so gating valid on ready deadlocks.
        emit_ok = send_active & ((word_idx < META_WORDS) | rd_have)
        m.d.comb += [
            self.pl_valid.eq(emit_ok),
            self.pl_byte.eq(cur_word.word_select(byte_pos, 8)),
        ]
        with m.If(emit_ok & self.pl_ready):
            m.d.sync += byte_pos.eq(byte_pos + 1)
            with m.If(byte_pos == 3):
                m.d.sync += [rd_have.eq(0), word_idx.eq(word_idx + 1)]

        # All META+n_words words handed off once word_idx wraps to last_word;
        # framer trailer drains during CHUNK_GAP (waits on framer.busy).
        chunk_done = send_active & (word_idx == last_word)

        def start_chunk(idx_sig):
            return [
                send_active.eq(1), word_idx.eq(0), byte_pos.eq(0),
                rd_have.eq(0), self.sd_rd_start.eq(1),
                self.sd_rd_addr.eq(idx_sig << CHUNK_SHIFT),
                self.sd_rd_len.eq(cur_n_words), framer.start.eq(1),
                framer.sequence.eq((self.ping_seq << 16) | idx_sig),
                framer.payload_len.eq(META_WORDS * 4 + cur_n_words * 4),
            ]

        def latch_meta(idx_sig):
            return [
                meta[0].eq((chunk_count << 16) | idx_sig),
                meta[1].eq(idx_sig << CHUNK_SHIFT), meta[7].eq(self.settings_id),
                meta[2].eq((self.overflow << 17) | (self.gain_hi << 16)
                           | (self.sensor_valid << 18) | (self.hv_valid << 19)
                           | (self.hv_present << 20) | (self.hv_ready << 21)
                           | cur_n_words),
                meta[3].eq(self.ping_seq), meta[4].eq(self.fs_hz),
                meta[6].eq(n_stored),
                meta[5].eq((self.hv_raw << 16) | self.temp_raw),
            ]

        # Wide config compares precomputed into flags: the 18-bit carry
        # chains into the FSM were the clk80 critical path. Counters only
        # move on sv_q, so a flag a clk earlier is cycle-equivalent.
        blank_done = Signal()
        acq_done = Signal()
        chunk_last = Signal()
        m.d.sync += [
            blank_done.eq(sample_cnt >= self.blank_samples - 1),
            acq_done.eq(rxd_cnt == self.n_samples),
            chunk_last.eq(chunk + 1 == chunk_count),
        ]

        m.d.sync += [self.sd_wr_start.eq(0), self.sd_wr_stop.eq(0),
                     self.sd_rd_start.eq(0), self.tx_fire.eq(0),
                     framer.start.eq(0), self.done.eq(0)]

        with m.FSM(name="capture_fsm"):
            with m.State("IDLE"):
                m.d.comb += self.state_code.eq(0)
                with m.If(self.cmd_start & ~self.safety_inhibit):
                    m.d.sync += [
                        sample_cnt.eq(0), packing.eq(0), rxd_cnt.eq(0),
                        word_sel.eq(0), words_pushed.eq(0), chunk.eq(0),
                        n_stored.eq(0), self.gain_hi.eq(0),
                        self.overflow.eq(0), self.tx_fire.eq(1),
                        self.ping_seq.eq(self.ping_seq + 1),
                    ]
                    m.next = "TX"
                with m.Elif(self.resend_req & (chunk_count != 0)):
                    m.next = "RESEND"

            with m.State("TX"):
                m.d.comb += [self.state_code.eq(1), self.tx_en.eq(1)]
                with m.If(self.safety_inhibit | self.abort):
                    m.next = "ABORT"
                with m.Elif(~self.tx_active):
                    m.d.sync += sample_cnt.eq(0)
                    m.next = "BLANK"

            with m.State("BLANK"):
                # ADC runs so blank_samples counts real sample periods; packer
                # stays idle until ACQ (acq_active gates FIFO fill)
                m.d.comb += [self.state_code.eq(2), self.adc_enable.eq(1)]
                with m.If(self.safety_inhibit | self.abort):
                    m.next = "ABORT"
                with m.Elif(sv_q):
                    with m.If(blank_done):
                        m.d.sync += [
                            sample_cnt.eq(0), acq_active.eq(1),
                            self.sd_wr_start.eq(1), self.sd_wr_addr.eq(0),
                        ]
                        m.next = "ACQ"
                    with m.Else():
                        m.d.sync += sample_cnt.eq(sample_cnt + 1)

            with m.State("ACQ"):
                m.d.comb += [self.state_code.eq(3), self.adc_enable.eq(1)]
                with m.If(self.safety_inhibit | self.abort):
                    m.next = "ABORT"
                with m.Elif(acq_done):
                    m.d.sync += acq_active.eq(0)
                    m.next = "FINISH"

            with m.State("FINISH"):
                m.d.comb += self.state_code.eq(4)
                with m.If(~packing & ~fifo.r_rdy):
                    # wr_stop only after the packer FIFO drains — the ctrl
                    # drops queued words on stop_seen
                    m.d.sync += [
                        self.sd_wr_stop.eq(1),
                        total_words.eq(words_pushed),
                        chunk_count.eq(words_pushed[8:] + (words_pushed[:8] != 0)),
                        chunk.eq(0),
                    ]
                    m.next = "NEXT_CHUNK"

            with m.State("NEXT_CHUNK"):
                m.d.comb += self.state_code.eq(5)
                rem = Signal(21)
                m.d.comb += rem.eq(total_words - (chunk << CHUNK_SHIFT))
                with m.If(rem >= CHUNK_WORDS):
                    m.d.sync += [cur_n_words.eq(CHUNK_WORDS), last_word.eq(META_WORDS + CHUNK_WORDS)]
                with m.Else():
                    m.d.sync += [cur_n_words.eq(rem[:10]), last_word.eq(META_WORDS + rem[:10])]
                m.next = "SEND"

            with m.State("SEND"):
                m.d.comb += self.state_code.eq(6)
                with m.If(~send_active):
                    # latch_meta here: cur_n_words lands one state earlier
                    m.d.sync += [*latch_meta(chunk)]
                    m.d.sync += start_chunk(chunk)
                with m.Elif(chunk_done):
                    m.d.sync += send_active.eq(0)
                    m.next = "CHUNK_GAP"

            with m.State("CHUNK_GAP"):
                m.d.comb += self.state_code.eq(7)
                with m.If(~framer.busy):
                    with m.If(chunk_last):
                        m.d.sync += self.done.eq(1)
                        m.next = "IDLE"
                    with m.Else():
                        m.d.sync += chunk.eq(chunk + 1)
                        m.next = "NEXT_CHUNK"

            with m.State("RESEND"):
                m.d.comb += self.state_code.eq(8)
                # registered remainder: the 21-bit subtract + compare was
                # the clk80 critical path
                m.d.sync += resend_rem.eq(
                    total_words - (self.resend_chunk << CHUNK_SHIFT))
                with m.If(self.resend_chunk < chunk_count):
                    m.next = "RESEND_CALC"
                with m.Else():
                    m.next = "IDLE"

            with m.State("RESEND_CALC"):
                m.d.comb += self.state_code.eq(12)
                with m.If(resend_rem >= CHUNK_WORDS):
                    m.d.sync += [cur_n_words.eq(CHUNK_WORDS),
                                 last_word.eq(META_WORDS + CHUNK_WORDS)]
                with m.Else():
                    m.d.sync += [cur_n_words.eq(resend_rem[:10]),
                                 last_word.eq(META_WORDS + resend_rem[:10])]
                m.next = "SEND_RESEND"

            with m.State("SEND_RESEND"):
                m.d.comb += self.state_code.eq(9)
                with m.If(~send_active):
                    m.d.sync += [*latch_meta(self.resend_chunk)]
                    m.d.sync += start_chunk(self.resend_chunk)
                with m.Elif(chunk_done):
                    m.d.sync += send_active.eq(0)
                    m.next = "IDLE"

            with m.State("ABORT"):
                m.d.comb += self.state_code.eq(10)
                m.d.sync += [
                    acq_active.eq(0), packing.eq(0),
                    self.sd_wr_stop.eq(1), self.gain_hi.eq(0),
                ]
                m.next = "FLUSH"

            with m.State("FLUSH"):
                # drain any words queued before the abort so they cannot
                # leak into the next ping's write stream
                m.d.comb += self.state_code.eq(11)
                m.d.comb += fifo.r_en.eq(fifo.r_rdy)
                with m.If(~fifo.r_rdy):
                    m.next = "IDLE"

        m.d.comb += self.busy.eq(self.state_code != 0)

        # stepped-TGC: switch at the n_stored-th packed sample
        with m.If(self.adc_enable & sv_q & (n_stored == self.gain_sample)):
            m.d.sync += self.gain_hi.eq(1)

        return m
