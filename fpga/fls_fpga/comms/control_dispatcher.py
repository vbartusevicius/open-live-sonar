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

        # Live runtime sonar settings (matching tools/protocol/fls1.py ControlPayload)
        self.settings_id = Signal(32, init=0, name="ctrl_settings_id")
        self.range_m_x10 = Signal(16, init=200, name="ctrl_range_m_x10")
        self.tx_vpp = Signal(9, init=100, name="ctrl_tx_vpp")
        self.waveform_mode = Signal(name="ctrl_waveform_mode")  # 0=CW, 1=LFM CHIRP
        self.raw_iq_enable = Signal(name="ctrl_raw_iq_enable")
        self.rearm_hv_pulse = Signal(name="ctrl_rearm_hv_pulse")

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

        with m.If(self.rx_pl_valid):
            with m.Switch(self.rx_pl_index):
                with m.Case(0):
                    m.d.sync += st_sid[0:8].eq(self.rx_pl_byte)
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
        return m
