"""FLS1 CONTROL parser for the raw-capture head + heartbeat kick + RESEND_REQ.

CONTROL payload (msg 0x0005, little-endian, v1.0 -> staged, committed on CRC):
  0  u32 settings_id
  4  u16 n_samples      (units of 1 ADC frame; hw clamps to SDRAM capacity)
  6  u16 blank_samples
  8  u16 gain_sample    (stepped-TGC switch point; 0 = never)
  10 u16 sample_period  (sys cycles per ADC frame)
  12 u8  sclk_half      (sys cycles per SCLK half period)
  13 u8  tx_mask        (bit m enables TX channel m)
  14 u8  cmd            (bit0=start capture, bit1=heartbeat, bit2=rearm safety)
  15 u8  aux            (bit0=CAL injection switch on the carrier)
 16..  per-channel TX: for ch m in 0..3:
        u32 ftw_start, i32 ftw_step, u32 burst_cycles, u8 amp_pwm, u8 pad
  (16 + 4*14 = 72 bytes total)
RESEND_REQ (msg 0x000A) payload: u16 chunk_idx.
"""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal

_MSG_CONTROL = 0x0005
_MSG_RESEND = 0x000A


class MimoControl(Elaboratable):
    """Parses CONTROL/RESEND FLS1 payloads into capture + TX registers."""

    def __init__(self, tx_channels: int = 4) -> None:
        self.tx_channels = tx_channels
        self.rx_frame_ok = Signal(name="mc_rx_ok")
        self.rx_msg_type = Signal(16, name="mc_rx_type")
        self.rx_pl_valid = Signal(name="mc_pl_valid")
        self.rx_pl_byte = Signal(8, name="mc_pl_byte")
        self.rx_pl_index = Signal(11, name="mc_pl_idx")

        self.settings_id = Signal(32, name="mc_settings_id")
        self.n_samples = Signal(18, init=8192, name="mc_n_samples")
        self.blank_samples = Signal(18, init=2048, name="mc_blank")
        self.gain_sample = Signal(18, init=4096, name="mc_gain_sw")
        self.sample_period = Signal(20, init=37, name="mc_period")
        self.sclk_half = Signal(4, init=1, name="mc_sclk_half")
        self.tx_mask = Signal(4, init=0xF, name="mc_tx_mask")
        self.cal = Signal(name="mc_cal")

        self.cmd_start = Signal(name="mc_cmd_start")
        self.heartbeat = Signal(name="mc_heartbeat")
        self.rearm = Signal(name="mc_rearm")
        self.resend_req = Signal(name="mc_resend_req")
        self.resend_chunk = Signal(16, name="mc_resend_chunk")

        self.ftw_start = [Signal(32, name=f"mc_ftw{i}") for i in range(tx_channels)]
        self.ftw_step = [Signal(32, name=f"mc_stp{i}") for i in range(tx_channels)]
        self.burst_cycles = [Signal(20, name=f"mc_burst{i}") for i in range(tx_channels)]
        self.amp_pwm = [Signal(4, init=15, name=f"mc_amp{i}") for i in range(tx_channels)]

    def elaborate(self, platform) -> Module:
        m = Module()
        st = [Signal(8, name=f"mst{i}") for i in range(16)]
        tx_st = [
            [Signal(8, name=f"tx{c}b{i}") for i in range(14)]
            for c in range(self.tx_channels)
        ]

        with m.If(self.rx_pl_valid):
            idx = self.rx_pl_index
            with m.If(idx < 16):
                with m.Switch(idx):
                    for i in range(16):
                        with m.Case(i):
                            m.d.sync += st[i].eq(self.rx_pl_byte)
            with m.Else():
                # flat case decode: a dynamic //14 + %14 pair was the 100 MHz
                # critical path (combination divider + nested mux tree)
                with m.Switch(idx):
                    for c in range(self.tx_channels):
                        for i in range(14):
                            with m.Case(16 + 14 * c + i):
                                m.d.sync += tx_st[c][i].eq(self.rx_pl_byte)

        m.d.sync += [
            self.cmd_start.eq(0), self.heartbeat.eq(0), self.rearm.eq(0),
            self.resend_req.eq(0),
        ]
        with m.If(self.rx_frame_ok & (self.rx_msg_type == _MSG_CONTROL)):
            m.d.sync += [
                self.settings_id.eq(Cat(st[0], st[1], st[2], st[3])),
                self.n_samples.eq(Cat(st[4], st[5])),
                self.blank_samples.eq(Cat(st[6], st[7])),
                self.gain_sample.eq(Cat(st[8], st[9])),
                self.sample_period.eq(Cat(st[10], st[11])),
                self.sclk_half.eq(st[12][:4]),
                self.tx_mask.eq(st[13][:4]),
                self.cmd_start.eq(st[14][0]),
                self.heartbeat.eq(st[14][1]),
                self.rearm.eq(st[14][2]),
                self.cal.eq(st[15][0]),
            ]
            for c in range(self.tx_channels):
                w = tx_st[c]
                m.d.sync += [
                    self.ftw_start[c].eq(Cat(w[0], w[1], w[2], w[3])),
                    self.ftw_step[c].eq(Cat(w[4], w[5], w[6], w[7])),
                    self.burst_cycles[c].eq(Cat(w[8], w[9], w[10][:4])),
                    self.amp_pwm[c].eq(tx_st[c][12][:4]),
                ]
        with m.If(self.rx_frame_ok & (self.rx_msg_type == _MSG_RESEND)):
            m.d.sync += [
                self.resend_chunk.eq(Cat(st[0], st[1])),
                self.resend_req.eq(1),
            ]
        return m


from amaranth import Cat  # noqa: E402
