"""Broadcom B50612D RGMII RX -> Ethernet/IPv4/UDP -> FLS1 binary frame parser & CRC32 verifier."""

from __future__ import annotations

from amaranth import Cat, Elaboratable, Module, Signal

from .fls1_framer import _crc32_next_byte

_ETH_UDP_HDR_LEN = 42  # 14 Ethernet + 20 IPv4 + 8 UDP
_FLS1_HDR_LEN = 24
_OTA_META_LEN = 13


class RgmiiUdpReceiver(Elaboratable):
    """Parses MAC byte-stream frames, validates FLS1 header & CRC32, extracts CONTROL/OTA payloads."""

    def __init__(self) -> None:
        # Byte stream from RgmiiPacketMac (sync domain)
        self.rx_valid = Signal(name="rx_valid")
        self.rx_byte_in = Signal(8, name="rx_byte_in")
        self.rx_last = Signal(name="rx_last")  # frame-end marker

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
        byte_valid = Signal()
        rx_byte = Signal(8)
        m.d.comb += [byte_valid.eq(self.rx_valid), rx_byte.eq(self.rx_byte_in)]

        cnt = Signal(12)
        magic_ok = Signal(init=1)
        crc = Signal(32, init=0xFFFFFFFF)
        crc_ok = Signal()
        # payload_len-1 is subtracted once when the header byte lands (the
        # 16-bit subtract straight into the FSM next-state cone was a 100 MHz
        # critical path); cnt==plen_m1 is then a cheap equality compare.
        plen_m1 = Signal(16)
        m.d.sync += [self.frame_ok.eq(0), self.frame_bad_crc.eq(0)]
        m.d.comb += [self.pl_valid.eq(0), self.pl_byte.eq(rx_byte)]

        with m.FSM(name="rgmii_rx_fsm"):
            with m.State("WAIT_SFD"):
                # B50612D strips the preamble: first byte = dst MAC. If a PHY
                # passes preamble (0x55/0xD5) skip those bytes instead.
                with m.If(byte_valid):
                    with m.If((rx_byte == 0x55) | (rx_byte == 0xD5)):
                        pass  # preamble/SFD byte, ignore
                    with m.Else():
                        m.d.sync += [cnt.eq(1), magic_ok.eq(1), crc.eq(0xFFFFFFFF)]
                        m.next = "SKIP_ETH_UDP"

            with m.State("SKIP_ETH_UDP"):
                with m.If(self.rx_last):
                    m.next = "WAIT_SFD"
                with m.Elif(byte_valid):
                    with m.If(cnt == _ETH_UDP_HDR_LEN - 1):
                        m.d.sync += cnt.eq(0)
                        m.next = "FLS_HDR"
                    with m.Else():
                        m.d.sync += cnt.eq(cnt + 1)

            with m.State("FLS_HDR"):
                with m.If(self.rx_last):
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
                            m.d.sync += [
                                self.payload_len[8:16].eq(rx_byte),
                                plen_m1.eq(
                                    Cat(self.payload_len[0:8], rx_byte) - 1),
                            ]
                    with m.If(cnt == _FLS1_HDR_LEN - 1):
                        m.d.sync += cnt.eq(0)
                        with m.If(self.payload_len == 0):
                            m.next = "FLS_CRC"
                        with m.Else():
                            m.next = "FLS_PAYLOAD"
                    with m.Else():
                        m.d.sync += cnt.eq(cnt + 1)

            with m.State("FLS_PAYLOAD"):
                with m.If(self.rx_last):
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
                    with m.If(cnt == plen_m1):
                        m.d.sync += cnt.eq(0)
                        m.next = "FLS_CRC"
                    with m.Else():
                        m.d.sync += cnt.eq(cnt + 1)

            with m.State("FLS_CRC"):
                # rx_last rides with the final CRC byte: it must still be
                # processed, otherwise no frame can ever validate.
                # Byte-wise compare against the running CRC's complement —
                # the previous 32-bit next_crc_w equality + magic_ok cone was
                # a 100 MHz critical path; 8-bit compares per byte are cheap.
                with m.If(byte_valid):
                    exp_b = Signal(8)
                    m.d.comb += exp_b.eq((~crc >> (cnt[:2] * 8))[0:8])
                    with m.If(cnt == 0):
                        m.d.sync += crc_ok.eq(rx_byte == exp_b)
                    with m.Else():
                        m.d.sync += crc_ok.eq(crc_ok & (rx_byte == exp_b))
                    with m.If(cnt == 3):
                        with m.If(magic_ok & crc_ok & (rx_byte == exp_b)):
                            m.d.sync += self.frame_ok.eq(1)
                        with m.Else():
                            m.d.sync += self.frame_bad_crc.eq(1)
                        m.next = "WAIT_SFD"
                    with m.Else():
                        m.d.sync += cnt.eq(cnt + 1)
                        with m.If(self.rx_last):
                            # truncated frame (<4 CRC bytes)
                            m.next = "WAIT_SFD"
                with m.Elif(self.rx_last):
                    m.next = "WAIT_SFD"

        return m
