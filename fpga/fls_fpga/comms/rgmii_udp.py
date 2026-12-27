"""Broadcom B50612D RGMII Ethernet/IPv4/UDP transmitter wrapping FLS1 frames (ETH2 PHY1).

Emits a complete Ethernet frame (preamble .. FCS) as a byte stream at
1 byte/clk with back-pressure; RgmiiPacketMac stores it and serializes DDR.
"""

from __future__ import annotations

from amaranth import Array, Elaboratable, Module, Mux, Signal

from .fls1_framer import _crc32_next_byte


class RgmiiUdpTransmitter(Elaboratable):
    """Wraps FLS1 datagrams in Ethernet II + IPv4 + UDP headers + FCS."""

    def __init__(self, udp_port: int = 5120) -> None:
        self.udp_port = udp_port

        self.in_valid = Signal(name="eth_in_valid")
        self.in_ready = Signal(name="eth_in_ready")
        self.in_last = Signal(name="eth_in_last")
        self.in_byte = Signal(8, name="eth_in_byte")
        self.udp_payload_len = Signal(16, init=28, name="eth_udp_len")

        # Frame byte stream out (to RgmiiPacketMac.tx_w_*)
        self.out_valid = Signal(name="udp_out_valid")
        self.out_ready = Signal(name="udp_out_ready")
        self.out_byte = Signal(8, name="udp_out_byte")
        self.out_last = Signal(name="udp_out_last")
        self.busy = Signal(name="udp_busy")
        self.frame_sent = Signal(name="eth_frame_sent")

    def elaborate(self, platform) -> Module:
        m = Module()

        # Dynamic IPv4 total length / RFC 1071 checksum / UDP length, all
        # registered: udp_payload_len is latched at frame start and the
        # derived fields settle during the 8-byte preamble, keeping the
        # adder/complement chain out of the out_byte -> skid FF cone.
        plen = Signal(16)
        ip_total_len = Signal(16)
        udp_len = Signal(16)
        ip_cksum = Signal(16)
        # Sum of constant 16-bit IPv4 header words: 0x4500 + 0x0000 + 0x4000 + 0x4011 + 0x0A33 + 0x020A + 0x0A33 + 0x02FF
        const_ip_sum = 0x4500 + 0x4000 + 0x4011 + 0x0A33 + 0x020A + 0x0A33 + 0x02FF
        ip_sum_next = Signal(20)
        m.d.comb += ip_sum_next.eq(const_ip_sum + plen + 28)
        # two adder stages then a registered one's-complement fold
        m.d.sync += [
            ip_total_len.eq(plen + 28),
            udp_len.eq(plen + 8),
            ip_cksum.eq(~((ip_sum_next[:16] + ip_sum_next[16:20])[:16])),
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
        fcs = Signal(32, init=0xFFFFFFFF)
        final_fcs = Signal(32)
        last_seen = Signal()
        out_b = Signal(8)
        advance = Signal()
        # registered header-byte prefetch: hdr_rom[idx] is a 42-deep LUT
        # mux; a warm cycle + look-ahead read keeps it out of the
        # out_byte -> skid write cone.
        h_byte = Signal(8)
        warm = Signal()
        h_rd = Signal(6)   # hdr_rom read pointer (ahead of idx by one)
        # CRC pipeline: the emitted byte is registered one cycle ahead of the
        # fcs update — the idx -> patch-mux -> crc32 XOR chain in a single
        # cycle was the 100 MHz critical path.
        prev_b = Signal(8)
        prev_v = Signal()
        m.d.comb += [
            self.out_valid.eq(0),
            self.in_ready.eq(0),
            advance.eq(self.out_valid & self.out_ready),
            self.busy.eq(1),
        ]
        m.d.sync += [self.frame_sent.eq(0), prev_v.eq(0)]
        with m.If(prev_v):
            m.d.sync += fcs.eq(_crc32_next_byte(fcs, prev_b))

        with m.FSM(name="rgmii_tx_fsm"):
            with m.State("IDLE"):
                m.d.comb += self.busy.eq(0)
                with m.If(self.in_valid):
                    m.d.sync += [idx.eq(0), fcs.eq(0xFFFFFFFF), last_seen.eq(0),
                                 plen.eq(self.udp_payload_len)]
                    m.next = "PREAMBLE"

            with m.State("PREAMBLE"):
                m.d.comb += [
                    self.out_valid.eq(1),
                    out_b.eq(Mux(idx == 7, 0xD5, 0x55)),
                    self.out_byte.eq(out_b),
                ]
                with m.If(advance):
                    with m.If(idx == 7):
                        m.d.sync += [idx.eq(0), warm.eq(1)]
                        m.next = "ETH_HDR"
                    with m.Else():
                        m.d.sync += idx.eq(idx + 1)

            with m.State("ETH_HDR"):
                with m.Switch(idx):
                    with m.Case(16):
                        m.d.comb += out_b.eq(ip_total_len[8:16])
                    with m.Case(17):
                        m.d.comb += out_b.eq(ip_total_len[0:8])
                    with m.Case(24):
                        m.d.comb += out_b.eq(ip_cksum[8:16])
                    with m.Case(25):
                        m.d.comb += out_b.eq(ip_cksum[0:8])
                    with m.Case(38):
                        m.d.comb += out_b.eq(udp_len[8:16])
                    with m.Case(39):
                        m.d.comb += out_b.eq(udp_len[0:8])
                    with m.Default():
                        m.d.comb += out_b.eq(h_byte)
                m.d.comb += [self.out_valid.eq(~warm), self.out_byte.eq(out_b)]
                with m.If(warm):
                    m.d.sync += [warm.eq(0), h_byte.eq(hdr_rom[0]),
                                 h_rd.eq(1)]
                with m.Elif(advance):
                    m.d.sync += [prev_b.eq(out_b), prev_v.eq(1)]
                    with m.If(idx == 41):
                        m.next = "PAYLOAD"
                    with m.Else():
                        m.d.sync += idx.eq(idx + 1)
                        m.d.sync += [h_byte.eq(hdr_rom[h_rd]),
                                     h_rd.eq(h_rd + 1)]

            with m.State("PAYLOAD"):
                m.d.comb += [self.out_byte.eq(self.in_byte)]
                with m.If(~last_seen & self.in_valid & self.out_ready):
                    m.d.comb += [self.in_ready.eq(1), self.out_valid.eq(1)]
                    m.d.sync += [prev_b.eq(self.in_byte), prev_v.eq(1)]
                    with m.If(self.in_last):
                        m.d.sync += last_seen.eq(1)
                with m.If(last_seen):
                    m.d.sync += idx.eq(0)
                    m.next = "FCS_DRAIN"

            with m.State("FCS_DRAIN"):
                # the last payload byte's CRC lands this cycle (prev_v pipeline)
                m.d.sync += final_fcs.eq(~fcs)
                m.next = "FCS"

            with m.State("FCS"):
                fb = (final_fcs >> (idx[:2] * 8))[:8]
                m.d.comb += [
                    self.out_valid.eq(1),
                    self.out_byte.eq(fb),
                    self.out_last.eq(idx == 3),
                ]
                with m.If(advance):
                    with m.If(idx == 3):
                        m.d.sync += self.frame_sent.eq(1)
                        m.next = "IDLE"
                    with m.Else():
                        m.d.sync += idx.eq(idx + 1)

        return m
