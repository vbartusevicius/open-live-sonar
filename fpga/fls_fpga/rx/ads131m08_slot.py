"""Single 32-ch RX slot SPI capture engine (8x ADS131M08, 8 parallel DOUT lanes, Global-Chop OFF)."""

from __future__ import annotations

from amaranth import Array, Elaboratable, Module, Signal, signed

# ADS131M08 WREG opcode to CFG (reg 0x06, 1 reg): 0110_0001_1000_0000 = 0x6180;
# CFG value 0x0600 keeps GC_EN (bit 8) = 0 (Global-Chop strictly disabled per ADR-0021)
_ADS_WREG_CFG_CMD = 0x618000
_ADS_CFG_NO_GCHOP = 0x060000


class Ads131m08SlotCapture(Elaboratable):
    """Captures 8 parallel ADS131M08 DOUT lanes (32 complex I/Q pairs) on DRDY falling edge."""

    def __init__(self, slot_id: int = 0) -> None:
        self.slot_id = slot_id
        self.slot_enable = Signal(name=f"s{slot_id}_enable")
        self.capture_arm = Signal(name=f"s{slot_id}_arm")
        self.init_cfg_req = Signal(name=f"s{slot_id}_init_req")

        # Hardware SPI pins (SPI Mode 1: CPOL=0, CPHA=1)
        self.drdy_n = Signal(init=1, name=f"s{slot_id}_drdy_n")
        self.dout = Signal(8, name=f"s{slot_id}_dout")
        self.cs_n = Signal(init=1, name=f"s{slot_id}_cs_n")
        self.sclk = Signal(init=0, name=f"s{slot_id}_sclk")
        self.din = Signal(init=0, name=f"s{slot_id}_din")

        # Streaming complex Q15 output (32 channels per DRDY frame)
        self.out_valid = Signal(name=f"s{slot_id}_out_valid")
        self.out_ready = Signal(init=1, name=f"s{slot_id}_out_ready")
        self.out_last = Signal(name=f"s{slot_id}_out_last")
        self.out_ch = Signal(5, name=f"s{slot_id}_out_ch")
        self.out_i = Signal(signed(16), name=f"s{slot_id}_out_i")
        self.out_q = Signal(signed(16), name=f"s{slot_id}_out_q")
        self.frame_done = Signal(name=f"s{slot_id}_frame_done")
        self.cfg_sent = Signal(name=f"s{slot_id}_cfg_sent")

    def elaborate(self, platform) -> Module:
        m = Module()
        # 64 x 16-bit sample storage: 8 ADCs x 8 words (4 I/Q pairs per ADC)
        buf_i = Array(Signal(signed(16), name=f"s{self.slot_id}_bi_{k}") for k in range(32))
        buf_q = Array(Signal(signed(16), name=f"s{self.slot_id}_bq_{k}") for k in range(32))
        shifters = Array(Signal(24, name=f"s{self.slot_id}_sh_{k}") for k in range(8))

        drdy_d1 = Signal(init=1)
        drdy_d2 = Signal(init=1)
        m.d.sync += [drdy_d1.eq(self.drdy_n), drdy_d2.eq(drdy_d1)]
        drdy_fall = drdy_d2 & ~drdy_d1

        bit_idx = Signal(5)    # 0..23 within each 24-bit word
        word_idx = Signal(4)   # 0=status, 1..8=CH0..7, 9=CRC
        tx_word = Signal(24)
        sending_cfg = Signal()
        emit_idx = Signal(5)

        m.d.sync += self.frame_done.eq(0)

        with m.FSM(name=f"slot{self.slot_id}_fsm"):
            with m.State("IDLE"):
                m.d.sync += [self.cs_n.eq(1), self.sclk.eq(0), self.din.eq(0)]
                with m.If(self.slot_enable & self.init_cfg_req):
                    m.d.sync += [
                        self.cs_n.eq(0),
                        sending_cfg.eq(1),
                        word_idx.eq(0),
                        bit_idx.eq(0),
                        tx_word.eq(_ADS_WREG_CFG_CMD),
                    ]
                    m.next = "SHIFT_RISE"
                with m.Elif(self.slot_enable & self.capture_arm & drdy_fall):
                    m.d.sync += [
                        self.cs_n.eq(0),
                        sending_cfg.eq(0),
                        word_idx.eq(0),
                        bit_idx.eq(0),
                        tx_word.eq(0),
                    ]
                    m.next = "SHIFT_RISE"

            with m.State("SHIFT_RISE"):
                # SPI Mode 1: drive DIN on SCLK rising edge
                m.d.sync += [self.sclk.eq(1), self.din.eq(tx_word[23])]
                m.next = "SHIFT_FALL"

            with m.State("SHIFT_FALL"):
                # SPI Mode 1: sample all 8 parallel DOUT lanes on SCLK falling edge
                m.d.sync += [self.sclk.eq(0), tx_word.eq(tx_word << 1)]
                for lane in range(8):
                    m.d.sync += shifters[lane].eq((shifters[lane][:23] << 1) | self.dout[lane])

                with m.If(bit_idx == 23):
                    m.d.sync += bit_idx.eq(0)
                    # Commit completed channel words (words 1..8 -> 4 complex I/Q pairs per ADC)
                    with m.If(~sending_cfg & (word_idx >= 1) & (word_idx <= 8)):
                        ch_sub = (word_idx - 1) >> 1
                        is_q = (word_idx - 1)[0]
                        for lane in range(8):
                            val16 = ((shifters[lane][:23] << 1) | self.dout[lane])[8:24].as_signed()
                            target_idx = (lane << 2) | ch_sub[:2]
                            with m.If(is_q):
                                m.d.sync += buf_q[target_idx].eq(val16)
                            with m.Else():
                                m.d.sync += buf_i[target_idx].eq(val16)

                    with m.If(sending_cfg):
                        with m.If(word_idx == 0):
                            m.d.sync += [word_idx.eq(1), tx_word.eq(_ADS_CFG_NO_GCHOP)]
                            m.next = "SHIFT_RISE"
                        with m.Else():
                            m.d.sync += [self.cs_n.eq(1), self.cfg_sent.eq(1), sending_cfg.eq(0)]
                            m.next = "IDLE"
                    with m.Else():
                        with m.If(word_idx == 9):
                            m.d.sync += [self.cs_n.eq(1), emit_idx.eq(0), self.frame_done.eq(1)]
                            m.next = "EMIT"
                        with m.Else():
                            m.d.sync += [word_idx.eq(word_idx + 1), tx_word.eq(0)]
                            m.next = "SHIFT_RISE"
                with m.Else():
                    m.d.sync += bit_idx.eq(bit_idx + 1)
                    m.next = "SHIFT_RISE"

            with m.State("EMIT"):
                m.d.comb += [
                    self.out_valid.eq(1),
                    self.out_ch.eq(emit_idx),
                    self.out_i.eq(buf_i[emit_idx]),
                    self.out_q.eq(buf_q[emit_idx]),
                    self.out_last.eq(emit_idx == 31),
                ]
                with m.If(self.out_ready):
                    with m.If(emit_idx == 31):
                        m.next = "IDLE"
                    with m.Else():
                        m.d.sync += emit_idx.eq(emit_idx + 1)

        return m
