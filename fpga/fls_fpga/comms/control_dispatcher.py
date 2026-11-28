"""Runtime FLS1 CONTROL (0x0005) packet parser updating sonar settings & emitting ACK."""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal

_MSG_CONTROL = 0x0005


class ControlDispatcher(Elaboratable):
    """Parses FLS1 ControlPayload (<IHHBBB = 11 bytes) from RgmiiUdpReceiver into live control registers."""

    def __init__(self) -> None:
        self.rx_frame_ok = Signal(name="ctrl_rx_ok")
        self.rx_msg_type = Signal(16, name="ctrl_rx_type")
        self.rx_seq = Signal(32, name="ctrl_rx_seq")
        self.rx_pl_valid = Signal(name="ctrl_pl_valid")
        self.rx_pl_byte = Signal(8, name="ctrl_pl_byte")
        self.rx_pl_index = Signal(11, name="ctrl_pl_idx")

        # Live runtime sonar settings (matching tools/protocol/fls1.py ControlPayload v1.0 + additive v1.1)
        self.settings_id = Signal(32, init=0, name="ctrl_settings_id")
        self.range_m_x10 = Signal(16, init=200, name="ctrl_range_m_x10")
        self.tx_vpp = Signal(9, init=100, name="ctrl_tx_vpp")
        self.waveform_mode = Signal(name="ctrl_waveform_mode")  # 0=CW, 1=LFM CHIRP
        self.raw_iq_enable = Signal(name="ctrl_raw_iq_enable")
        self.rearm_hv_pulse = Signal(name="ctrl_rearm_hv_pulse")
        self.rx_pga_code = Signal(3, init=0, name="ctrl_rx_pga_code")
        self.burst_cycles = Signal(8, init=16, name="ctrl_burst_cycles")
        self.blanking_dm = Signal(8, init=6, name="ctrl_blanking_dm")
        self.cf_exponent_x10 = Signal(8, init=0, name="ctrl_cf_exp_x10")
        self.window_mode = Signal(2, init=1, name="ctrl_window_mode")
        self.jitter_enable = Signal(init=1, name="ctrl_jitter_enable")

        self.ack_pulse = Signal(name="ctrl_ack_pulse")
        self.resp_seq = Signal(32, name="ctrl_resp_seq")

    def elaborate(self, platform) -> Module:
        m = Module()
        # Staging registers filled as payload bytes arrive; committed atomically only on frame_ok (valid CRC32)
        st_sid = Signal(32)
        st_rng = Signal(16)
        st_vpp = Signal(16)
        st_wf = Signal(8)
        st_raw = Signal(8)
        st_rearm = Signal(8)
        st_pga = Signal(3, init=0)
        st_burst = Signal(8, init=16)
        st_blank = Signal(8, init=6)
        st_cf = Signal(8, init=5)
        st_win = Signal(2, init=1)
        st_jit = Signal(init=1)
        st_has_ext = Signal()

        with m.If(self.rx_pl_valid):
            with m.Switch(self.rx_pl_index):
                with m.Case(0):
                    m.d.sync += [st_sid[0:8].eq(self.rx_pl_byte), st_has_ext.eq(0)]
                with m.Case(1):
                    m.d.sync += st_sid[8:16].eq(self.rx_pl_byte)
                with m.Case(2):
                    m.d.sync += st_sid[16:24].eq(self.rx_pl_byte)
                with m.Case(3):
                    m.d.sync += st_sid[24:32].eq(self.rx_pl_byte)
                with m.Case(4):
                    m.d.sync += st_rng[0:8].eq(self.rx_pl_byte)
                with m.Case(5):
                    m.d.sync += st_rng[8:16].eq(self.rx_pl_byte)
                with m.Case(6):
                    m.d.sync += st_vpp[0:8].eq(self.rx_pl_byte)
                with m.Case(7):
                    m.d.sync += st_vpp[8:16].eq(self.rx_pl_byte)
                with m.Case(8):
                    m.d.sync += st_wf.eq(self.rx_pl_byte)
                with m.Case(9):
                    m.d.sync += st_raw.eq(self.rx_pl_byte)
                with m.Case(10):
                    m.d.sync += st_rearm.eq(self.rx_pl_byte)
                with m.Case(11):
                    m.d.sync += st_pga.eq(self.rx_pl_byte[:3])
                with m.Case(12):
                    m.d.sync += st_burst.eq(self.rx_pl_byte)
                with m.Case(13):
                    m.d.sync += st_blank.eq(self.rx_pl_byte)
                with m.Case(14):
                    m.d.sync += st_cf.eq(self.rx_pl_byte)
                with m.Case(15):
                    m.d.sync += st_win.eq(self.rx_pl_byte[:2])
                with m.Case(16):
                    m.d.sync += [st_jit.eq(self.rx_pl_byte[0]), st_has_ext.eq(1)]

        m.d.sync += [self.ack_pulse.eq(0), self.rearm_hv_pulse.eq(0)]
        with m.If(self.rx_frame_ok & (self.rx_msg_type == _MSG_CONTROL)):
            m.d.sync += [
                self.settings_id.eq(st_sid),
                self.range_m_x10.eq(st_rng),
                self.tx_vpp.eq(st_vpp[:9]),
                self.waveform_mode.eq(st_wf[0]),
                self.raw_iq_enable.eq(st_raw[0]),
                self.rearm_hv_pulse.eq(st_rearm[0]),
                self.resp_seq.eq(self.rx_seq),
                self.ack_pulse.eq(1),
            ]
            with m.If(st_has_ext):
                m.d.sync += [
                    self.rx_pga_code.eq(st_pga),
                    self.burst_cycles.eq(st_burst),
                    self.blanking_dm.eq(st_blank),
                    self.cf_exponent_x10.eq(st_cf),
                    self.window_mode.eq(st_win),
                    self.jitter_enable.eq(st_jit),
                ]
        return m
