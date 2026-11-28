"""Broadcom B50612D RGMII Ethernet/IPv4/UDP transmitter wrapping FLS1 frames (ETH2 PHY1)."""

from __future__ import annotations

from amaranth import Array, Elaboratable, Module, Signal

from .fls1_framer import _crc32_next_byte


class RgmiiUdpTransmitter(Elaboratable):
    """Wraps FLS1 datagrams in Ethernet II + IPv4 + UDP headers + FCS and drives RGMII TX nibbles."""

    def __init__(self, udp_port: int = 5120) -> None:
        self.udp_port = udp_port

        self.in_valid = Signal(name="eth_in_valid")
        self.in_ready = Signal(name="eth_in_ready")
        self.in_last = Signal(name="eth_in_last")
        self.in_byte = Signal(8, name="eth_in_byte")
        self.udp_payload_len = Signal(16, init=28, name="eth_udp_len")

        # Broadcom B50612D RGMII TX interface (Colorlight i9 ETH2 / U30)
        self.phy_rst_n = Signal(init=0, name="eth_phy_rst_n")
        self.tx_ctl = Signal(name="eth_tx_ctl")
        self.txd = Signal(4, name="eth_txd")
        self.frame_sent = Signal(name="eth_frame_sent")

    def elaborate(self, platform) -> Module:
        m = Module()
        # Hold PHY reset low for 64 cycles after FPGA config before releasing
        rst_cnt = Signal(7)
        with m.If(rst_cnt != 64):
            m.d.sync += [rst_cnt.eq(rst_cnt + 1), self.phy_rst_n.eq(0)]
        with m.Else():
            m.d.sync += self.phy_rst_n.eq(1)

        # Dynamic IPv4 total length (28 + udp_payload_len), RFC 1071 IPv4 header checksum, and UDP length (8 + len)
        ip_total_len = Signal(16)
        udp_len = Signal(16)
        ip_sum_raw = Signal(20)
        ip_cksum = Signal(16)
        # Sum of constant 16-bit IPv4 header words: 0x4500 + 0x0000 + 0x4000 + 0x4011 + 0x0A33 + 0x020A + 0x0A33 + 0x02FF
        const_ip_sum = 0x4500 + 0x4000 + 0x4011 + 0x0A33 + 0x020A + 0x0A33 + 0x02FF
        m.d.comb += [
            ip_total_len.eq(self.udp_payload_len + 28),
            udp_len.eq(self.udp_payload_len + 8),
            ip_sum_raw.eq(const_ip_sum + ip_total_len),
            ip_cksum.eq(~((ip_sum_raw[:16] + ip_sum_raw[16:20])[:16])),
        ]

        # 42-byte Ethernet(14) + IPv4(20) + UDP(8) header template (10.51.2.10 -> 10.51.2.255)
        hdr_init = [
            0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF,  # Dst MAC broadcast (wader-pocket AP bridge)
            0x02, 0x46, 0x4C, 0x53, 0x00, 0x01,  # Src MAC locally administered FLS
            0x08, 0x00,                          # EtherType IPv4
            0x45, 0x00, 0x00, 0x38,              # [16..17] patched dynamically with ip_total_len
            0x00, 0x00, 0x40, 0x00,              # ID, DF
            0x40, 0x11, 0x00, 0x00,              # [24..25] patched dynamically with ip_cksum
            10, 51, 2, 10,                       # Src IP 10.51.2.10
            10, 51, 2, 255,                      # Dst IP 10.51.2.255
            (self.udp_port >> 8) & 0xFF, self.udp_port & 0xFF,
            (self.udp_port >> 8) & 0xFF, self.udp_port & 0xFF,
            0x00, 0x24, 0x00, 0x00,              # [38..39] patched dynamically with udp_len
        ]
        hdr_rom = Array(Signal(8, init=b, name=f"eh_{i}") for i, b in enumerate(hdr_init))

        idx = Signal(6)
        nib_hi = Signal()
        cur_byte = Signal(8)
        fcs = Signal(32, init=0xFFFFFFFF)
        final_fcs = Signal(32)
        m.d.sync += self.frame_sent.eq(0)

        with m.FSM(name="rgmii_tx_fsm"):
            with m.State("IDLE"):
                m.d.sync += [self.tx_ctl.eq(0), self.txd.eq(0)]
                with m.If(self.phy_rst_n & self.in_valid):
                    m.d.sync += [idx.eq(0), nib_hi.eq(0), fcs.eq(0xFFFFFFFF)]
                    m.next = "PREAMBLE"

            with m.State("PREAMBLE"):
                byte_out = Signal(8)
                with m.If(idx == 7):
                    m.d.comb += byte_out.eq(0xD5)
                with m.Else():
                    m.d.comb += byte_out.eq(0x55)
                m.d.sync += self.tx_ctl.eq(1)
                with m.If(nib_hi):
                    m.d.sync += [self.txd.eq(byte_out[4:8]), nib_hi.eq(0)]
                    with m.If(idx == 7):
                        m.d.sync += idx.eq(0)
                        m.next = "ETH_HDR"
                    with m.Else():
                        m.d.sync += idx.eq(idx + 1)
                with m.Else():
                    m.d.sync += [self.txd.eq(byte_out[:4]), nib_hi.eq(1)]

            with m.State("ETH_HDR"):
                hb = Signal(8)
                with m.Switch(idx):
                    with m.Case(16):
                        m.d.comb += hb.eq(ip_total_len[8:16])
                    with m.Case(17):
                        m.d.comb += hb.eq(ip_total_len[0:8])
                    with m.Case(24):
                        m.d.comb += hb.eq(ip_cksum[8:16])
                    with m.Case(25):
                        m.d.comb += hb.eq(ip_cksum[0:8])
                    with m.Case(38):
                        m.d.comb += hb.eq(udp_len[8:16])
                    with m.Case(39):
                        m.d.comb += hb.eq(udp_len[0:8])
                    with m.Default():
                        m.d.comb += hb.eq(hdr_rom[idx])
                m.d.sync += self.tx_ctl.eq(1)
                with m.If(~nib_hi):
                    m.d.sync += [self.txd.eq(hb[:4]), cur_byte.eq(hb), nib_hi.eq(1)]
                with m.Else():
                    m.d.sync += [
                        self.txd.eq(cur_byte[4:8]),
                        fcs.eq(_crc32_next_byte(fcs, cur_byte)),
                        nib_hi.eq(0),
                    ]
                    with m.If(idx == 41):
                        m.next = "PAYLOAD"
                    with m.Else():
                        m.d.sync += idx.eq(idx + 1)

            with m.State("PAYLOAD"):
                m.d.sync += self.tx_ctl.eq(1)
                with m.If(~nib_hi):
                    with m.If(self.in_valid):
                        m.d.comb += self.in_ready.eq(1)
                        m.d.sync += [
                            self.txd.eq(self.in_byte[:4]),
                            cur_byte.eq(self.in_byte),
                            nib_hi.eq(1),
                        ]
                        with m.If(self.in_last):
                            m.d.sync += idx.eq(1)  # Mark last byte latched
                        with m.Else():
                            m.d.sync += idx.eq(0)
                with m.Else():
                    next_fcs = _crc32_next_byte(fcs, cur_byte)
                    m.d.sync += [self.txd.eq(cur_byte[4:8]), fcs.eq(next_fcs), nib_hi.eq(0)]
                    with m.If(idx == 1):
                        m.d.sync += [final_fcs.eq(~next_fcs), idx.eq(0)]
                        m.next = "FCS"

            with m.State("FCS"):
                fb = (final_fcs >> (idx[:2] * 8))[:8]
                m.d.sync += self.tx_ctl.eq(1)
                with m.If(~nib_hi):
                    m.d.sync += [self.txd.eq(fb[:4]), nib_hi.eq(1)]
                with m.Else():
                    m.d.sync += [self.txd.eq(fb[4:8]), nib_hi.eq(0)]
                    with m.If(idx == 3):
                        m.d.sync += [self.tx_ctl.eq(0), self.frame_sent.eq(1)]
                        m.next = "IDLE"
                    with m.Else():
                        m.d.sync += idx.eq(idx + 1)

        return m
