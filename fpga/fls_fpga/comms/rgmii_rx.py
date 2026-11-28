"""Broadcom B50612D RGMII RX -> Ethernet/IPv4/UDP -> FLS1 binary frame parser & CRC32 verifier."""

from __future__ import annotations

from amaranth import Elaboratable, Module, Signal

from .fls1_framer import _crc32_next_byte

_ETH_UDP_HDR_LEN = 42  # 14 Ethernet + 20 IPv4 + 8 UDP
_FLS1_HDR_LEN = 24
_OTA_META_LEN = 13


class RgmiiUdpReceiver(Elaboratable):
    """Receives RGMII nibble frames, validates FLS1 header & CRC32, and extracts OTA/CONTROL payloads."""

    def __init__(self) -> None:
        # RGMII RX pins (Colorlight i9 ETH2 / U30)
        self.rx_ctl = Signal(name="eth_rx_ctl")
        self.rxd = Signal(4, name="eth_rxd")

        # Streaming payload tap (for OTA page data after 13-byte OTA metadata)
        self.pl_valid = Signal(name="rx_pl_valid")
        self.pl_byte = Signal(8, name="rx_pl_byte")
        self.pl_index = Signal(11, name="rx_pl_index")

        # Decoded FLS1 frame outputs (latched when frame_ok pulses)
        self.frame_ok = Signal(name="rx_frame_ok")
        self.frame_bad_crc = Signal(name="rx_frame_bad_crc")
        self.msg_type = Signal(16, name="rx_msg_type")
        self.sequence = Signal(32, name="rx_sequence")
        self.payload_len = Signal(16, name="rx_payload_len")

        # Decoded OTA_CMD metadata (payload bytes 0..12 when msg_type == 0x0008)
        self.ota_opcode = Signal(8, name="rx_ota_opcode")
        self.ota_addr = Signal(32, name="rx_ota_addr")
        self.ota_len = Signal(32, name="rx_ota_len")
        self.ota_crc32 = Signal(32, name="rx_ota_crc32")

    def elaborate(self, platform) -> Module:
        m = Module()
        nib_hi = Signal()
        lo_nib = Signal(4)
        byte_valid = Signal()
        rx_byte = Signal(8)

        # Reassemble low nibble then high nibble while rx_ctl is asserted
        with m.If(self.rx_ctl):
            with m.If(~nib_hi):
                m.d.sync += [lo_nib.eq(self.rxd), nib_hi.eq(1), byte_valid.eq(0)]
            with m.Else():
                m.d.sync += [rx_byte.eq((self.rxd << 4) | lo_nib), nib_hi.eq(0), byte_valid.eq(1)]
        with m.Else():
            m.d.sync += [nib_hi.eq(0), byte_valid.eq(0)]

        cnt = Signal(12)
        magic_ok = Signal(init=1)
        crc = Signal(32, init=0xFFFFFFFF)
        rx_crc = Signal(32)
        m.d.sync += [self.frame_ok.eq(0), self.frame_bad_crc.eq(0)]
        m.d.comb += [self.pl_valid.eq(0), self.pl_byte.eq(rx_byte)]

        with m.FSM(name="rgmii_rx_fsm"):
            with m.State("WAIT_SFD"):
                with m.If(byte_valid & (rx_byte == 0xD5)):
                    m.d.sync += [cnt.eq(0), magic_ok.eq(1), crc.eq(0xFFFFFFFF)]
                    m.next = "SKIP_ETH_UDP"

            with m.State("SKIP_ETH_UDP"):
                with m.If(~self.rx_ctl):
                    m.next = "WAIT_SFD"
                with m.Elif(byte_valid):
                    with m.If(cnt == _ETH_UDP_HDR_LEN - 1):
                        m.d.sync += cnt.eq(0)
                        m.next = "FLS_HDR"
                    with m.Else():
                        m.d.sync += cnt.eq(cnt + 1)

            with m.State("FLS_HDR"):
                with m.If(~self.rx_ctl):
                    m.next = "WAIT_SFD"
                with m.Elif(byte_valid):
                    m.d.sync += crc.eq(_crc32_next_byte(crc, rx_byte))
                    with m.Switch(cnt):
                        with m.Case(0):
                            m.d.sync += magic_ok.eq(magic_ok & (rx_byte == ord("F")))
                        with m.Case(1):
                            m.d.sync += magic_ok.eq(magic_ok & (rx_byte == ord("L")))
                        with m.Case(2):
                            m.d.sync += magic_ok.eq(magic_ok & (rx_byte == ord("S")))
                        with m.Case(3):
                            m.d.sync += magic_ok.eq(magic_ok & (rx_byte == ord("1")))
                        with m.Case(5):
                            # Protocol major version must be 1 (additive minor ignored)
                            m.d.sync += magic_ok.eq(magic_ok & (rx_byte == 1))
                        with m.Case(6):
                            m.d.sync += self.msg_type[0:8].eq(rx_byte)
                        with m.Case(7):
                            m.d.sync += self.msg_type[8:16].eq(rx_byte)
                        with m.Case(8):
                            m.d.sync += self.sequence[0:8].eq(rx_byte)
                        with m.Case(9):
                            m.d.sync += self.sequence[8:16].eq(rx_byte)
                        with m.Case(10):
                            m.d.sync += self.sequence[16:24].eq(rx_byte)
                        with m.Case(11):
                            m.d.sync += self.sequence[24:32].eq(rx_byte)
                        with m.Case(20):
                            m.d.sync += self.payload_len[0:8].eq(rx_byte)
                        with m.Case(21):
                            m.d.sync += self.payload_len[8:16].eq(rx_byte)
                    with m.If(cnt == _FLS1_HDR_LEN - 1):
                        m.d.sync += cnt.eq(0)
                        with m.If(self.payload_len == 0):
                            m.next = "FLS_CRC"
                        with m.Else():
                            m.next = "FLS_PAYLOAD"
                    with m.Else():
                        m.d.sync += cnt.eq(cnt + 1)

            with m.State("FLS_PAYLOAD"):
                with m.If(~self.rx_ctl):
                    m.next = "WAIT_SFD"
                with m.Elif(byte_valid):
                    m.d.sync += crc.eq(_crc32_next_byte(crc, rx_byte))
                    m.d.comb += [self.pl_valid.eq(1), self.pl_index.eq(cnt[:11])]
                    # Latch 13-byte OTA metadata in parallel for zero-latency command dispatch
                    with m.Switch(cnt):
                        with m.Case(0):
                            m.d.sync += self.ota_opcode.eq(rx_byte)
                        with m.Case(1):
                            m.d.sync += self.ota_addr[0:8].eq(rx_byte)
                        with m.Case(2):
                            m.d.sync += self.ota_addr[8:16].eq(rx_byte)
                        with m.Case(3):
                            m.d.sync += self.ota_addr[16:24].eq(rx_byte)
                        with m.Case(4):
                            m.d.sync += self.ota_addr[24:32].eq(rx_byte)
                        with m.Case(5):
                            m.d.sync += self.ota_len[0:8].eq(rx_byte)
                        with m.Case(6):
                            m.d.sync += self.ota_len[8:16].eq(rx_byte)
                        with m.Case(7):
                            m.d.sync += self.ota_len[16:24].eq(rx_byte)
                        with m.Case(8):
                            m.d.sync += self.ota_len[24:32].eq(rx_byte)
                        with m.Case(9):
                            m.d.sync += self.ota_crc32[0:8].eq(rx_byte)
                        with m.Case(10):
                            m.d.sync += self.ota_crc32[8:16].eq(rx_byte)
                        with m.Case(11):
                            m.d.sync += self.ota_crc32[16:24].eq(rx_byte)
                        with m.Case(12):
                            m.d.sync += self.ota_crc32[24:32].eq(rx_byte)
                    with m.If(cnt == self.payload_len - 1):
                        m.d.sync += cnt.eq(0)
                        m.next = "FLS_CRC"
                    with m.Else():
                        m.d.sync += cnt.eq(cnt + 1)

            with m.State("FLS_CRC"):
                with m.If(~self.rx_ctl & ~byte_valid):
                    m.next = "WAIT_SFD"
                with m.Elif(byte_valid):
                    next_crc_w = Signal(32)
                    m.d.comb += next_crc_w.eq(rx_crc | (rx_byte << (cnt[:2] * 8)))
                    with m.If(cnt == 0):
                        m.d.sync += rx_crc.eq(rx_byte)
                    with m.Else():
                        m.d.sync += rx_crc.eq(next_crc_w)
                    with m.If(cnt == 3):
                        with m.If(magic_ok & (next_crc_w == (~crc & 0xFFFFFFFF))):
                            m.d.sync += self.frame_ok.eq(1)
                        with m.Else():
                            m.d.sync += self.frame_bad_crc.eq(1)
                        m.next = "WAIT_SFD"
                    with m.Else():
                        m.d.sync += cnt.eq(cnt + 1)

        return m
