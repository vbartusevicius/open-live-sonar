"""Link services on the i9's B50612D PHY: ARP responder, ICMP echo.

The datapath keeps the existing broadcast-UDP model (no connection state):
- RgmiiUdpReceiver already parses inbound UDP/FLS1 frames.
- This module snoops the same MAC byte stream (B50612D strips the preamble on
  RX, passes dst-MAC .. FCS) for (a) ARP requests for our fixed IP and
  (b) ICMP echo requests, and emits reply frames (incl. preamble) as a byte
  stream into the packet MAC's TX FIFO.
- Discovery is beacon-based: the core emits a periodic broadcast STATUS
  datagram carrying the board ID; hosts discover heads by listening.

Fixed L2/L3 identity (matches comms/rgmii_udp.py):
  MAC 02:46:4c:53:00:01, IP 10.51.2.10, UDP port 5120.
"""

from __future__ import annotations

from amaranth import Array, Elaboratable, Module, Mux, Signal
from amaranth.lib.memory import Memory

from ..comms.fls1_framer import _crc32_next_byte

OUR_MAC = (0x02, 0x46, 0x4C, 0x53, 0x00, 0x01)
OUR_IP = (10, 51, 2, 10)
ICMP_ECHO_BUF = 64


class EthServices(Elaboratable):
    """ARP + ICMP echo responder feeding the packet MAC (frame-granularity mux)."""

    def __init__(self) -> None:
        # RX byte stream from RgmiiPacketMac (preamble stripped)
        self.rx_valid = Signal(name="svc_rx_valid")
        self.rx_byte = Signal(8, name="svc_rx_byte")
        self.rx_last = Signal(name="svc_rx_last")

        # TX byte stream to RgmiiPacketMac
        self.out_valid = Signal(name="svc_out_valid")
        self.out_ready = Signal(name="svc_out_ready")
        self.out_byte = Signal(8, name="svc_out_byte")
        self.out_last = Signal(name="svc_out_last")
        self.tx_req = Signal(name="svc_tx_req")     # wants the bus
        self.tx_grant = Signal(name="svc_tx_grant")
        self.busy = Signal(name="svc_busy")

    def elaborate(self, platform) -> Module:
        m = Module()

        # ---- RX: count bytes inside a frame (dst MAC .. FCS) ----
        in_frame = Signal()
        b_valid = Signal()
        b = Signal(8)
        m.d.comb += [b_valid.eq(self.rx_valid), b.eq(self.rx_byte)]
        with m.If(self.rx_last):
            m.d.sync += in_frame.eq(0)
        with m.Elif(b_valid):
            m.d.sync += in_frame.eq(1)

        cnt = Signal(12)
        their_mac = Array(Signal(8, name=f"tmac{i}") for i in range(6))
        their_ip = Array(Signal(8, name=f"tip{i}") for i in range(4))
        arp_spa = Array(Signal(8, name=f"aspa{i}") for i in range(4))
        ethertype = Signal(16)
        arp_op = Signal(8)
        arp_for_us = Signal()
        ip_proto = Signal(8)
        ip_len = Signal(16)
        icmp_type = Signal(8)
        icmp_id = Signal(16)
        icmp_seq = Signal(16)
        icmp_rx_ck = Signal(16)
        echo_len = Signal(10)
        # echo buffer + reply template live in distributed RAM (Memory read
        # port is a RAMW primitive ~3 ns, not a 106:1 PFUMX tree — the old
        # template[idx] LUT mux was the 100 MHz critical path).
        self._emem = emem = Memory(shape=8, depth=ICMP_ECHO_BUF,
                                   init=[0] * ICMP_ECHO_BUF)
        self._tmem = tmem = Memory(shape=8, depth=42 + ICMP_ECHO_BUF,
                                   init=[0] * (42 + ICMP_ECHO_BUF))
        eb_wp = emem.write_port()
        tmem_rp = tmem.read_port(domain="comb")
        tmem_wp = tmem.write_port()
        emem_rp = emem.read_port(domain="comb")
        m.submodules += [emem, tmem]
        want_arp = Signal()
        want_ping = Signal()
        # latched once per frame -> keeps (ethertype/ip_proto/cnt compares)
        # out of the echo_buf write-enable cone (was the 100 MHz crit path)
        echo_ok = Signal()
        eb_wr = Signal(6)   # next echo_buf index (bytes 42..)

        # split hi/lo accumulators: one 20-bit add of an 8-bit byte per
        # cycle, combined once at frame end (was a 16-bit barrel add/cycle);
        # 20-bit regs keep carries like the original 32-bit accumulate.
        icmp_hi = Signal(20)
        icmp_lo = Signal(20)
        icmp_sum = Signal(32)
        m.d.comb += icmp_sum.eq((icmp_hi << 8) | icmp_lo)
        self._icmp_sum_sig = icmp_sum
        with m.If(b_valid):
            with m.If(~in_frame):
                m.d.sync += cnt.eq(1)
            with m.Else():
                m.d.sync += cnt.eq(cnt + 1)
            with m.Switch(cnt):
                for i in range(6):
                    with m.Case(6 + i):               # src MAC = reply dst
                        m.d.sync += their_mac[i].eq(b)
                with m.Case(12):
                    m.d.sync += ethertype[8:16].eq(b)
                with m.Case(13):
                    m.d.sync += ethertype[0:8].eq(b)
                with m.Case(16):
                    m.d.sync += ip_len[8:16].eq(b)
                with m.Case(17):
                    m.d.sync += ip_len[0:8].eq(b)
                with m.Case(23):
                    m.d.sync += ip_proto.eq(b)
                for i in range(2):
                    with m.Case(26 + i):              # IPv4 src IP[0:1]
                        m.d.sync += their_ip[i].eq(b)
                for i in range(2):                  # cnt 28/29: IPv4 src IP[2:3]
                    with m.Case(28 + i):              #   AND ARP SPA[0:1]
                        m.d.sync += [their_ip[2 + i].eq(b),
                                     arp_spa[i].eq(b)]
                for i in range(2):
                    with m.Case(30 + i):              # ARP SPA[2:3]
                        m.d.sync += arp_spa[2 + i].eq(b)
                # --- ARP (EtherType 0x0806): OPER low byte at 21, TPA at 38..41 ---
                with m.Case(21):
                    m.d.sync += arp_op.eq(b)
                # --- IPv4/ICMP (34..41) + ARP TPA check shares bytes 38..41 ---
                with m.Case(34):
                    m.d.sync += icmp_type.eq(b)
                with m.Case(36):
                    m.d.sync += icmp_rx_ck[0:8].eq(b)
                with m.Case(37):
                    m.d.sync += icmp_rx_ck[8:16].eq(b)
                with m.Case(38):
                    m.d.sync += [icmp_id[8:16].eq(b),
                                 arp_for_us.eq(arp_for_us & (b == OUR_IP[0]))]
                with m.Case(39):
                    m.d.sync += [icmp_id[0:8].eq(b),
                                 arp_for_us.eq(arp_for_us & (b == OUR_IP[1]))]
                with m.Case(40):
                    m.d.sync += [icmp_seq[8:16].eq(b),
                                 arp_for_us.eq(arp_for_us & (b == OUR_IP[2]))]
                with m.Case(41):
                    m.d.sync += [icmp_seq[0:8].eq(b),
                                 arp_for_us.eq(arp_for_us & (b == OUR_IP[3]))]
                with m.Default():
                    with m.If(echo_ok & (cnt > 41) & (eb_wr < ICMP_ECHO_BUF)):
                        m.d.comb += [
                            eb_wp.addr.eq(eb_wr),
                            eb_wp.data.eq(b),
                            eb_wp.en.eq(1),
                        ]
                        m.d.sync += eb_wr.eq(eb_wr + 1)
            # running ICMP checksum over bytes 34..end: even cnt (34,36,..)
            # is the word high byte -> icmp_hi, odd cnt -> icmp_lo.
            with m.If((cnt >= 34) & (cnt <= 41 + ICMP_ECHO_BUF + 2)):
                with m.If(cnt[0]):
                    m.d.sync += icmp_lo.eq(icmp_lo + b)
                with m.Else():
                    m.d.sync += icmp_hi.eq(icmp_hi + b)
        with m.If(self.rx_last):
            m.d.sync += cnt.eq(0)

        # IPv4+ICMP classification, latched once when enough fields are in
        with m.If(b_valid & (cnt == 34) & (ethertype == 0x0800)
                  & (ip_proto == 1)):
            m.d.sync += echo_ok.eq(1)

        # first byte of each frame (cnt==0) resets flags
        with m.If(b_valid & ~in_frame):
            m.d.sync += [arp_for_us.eq(1), icmp_hi.eq(0), icmp_lo.eq(0),
                         want_arp.eq(0), want_ping.eq(0),
                         echo_ok.eq(0), eb_wr.eq(0)]

        with m.If(b_valid & (cnt == 41) & (ethertype == 0x0800) & (ip_proto == 1)
                  & (icmp_type == 8)):
            # template RAM is 106 B deep; cap echo payload to the buffer
            m.d.sync += [want_ping.eq(1),
                         echo_len.eq(Mux((ip_len - 28) > ICMP_ECHO_BUF,
                                         ICMP_ECHO_BUF, ip_len - 28))]
        with m.If(b_valid & (cnt == 22) & (ethertype == 0x0806) & (arp_op == 1)):
            m.d.sync += want_arp.eq(1)
        with m.If(b_valid & (cnt == 45) & (ethertype == 0x0806)):
            # all 4 TPA bytes (38..41) are latched by now
            m.d.sync += want_arp.eq(want_arp & arp_for_us)

        # ---- TX: emit reply frame bytes (preamble + template + FCS) ----
        frame_len = Signal(12)
        idx = Signal(12)
        fcs = Signal(32, init=0xFFFFFFFF)
        fcs_final = Signal(32)
        kind = Signal(2)   # 1=ARP reply, 2=ICMP echo
        fidx = Signal(7)   # template fill pointer (LOAD state)

        # RFC 1071 IPv4 + ICMP header checksums; constant words folded once,
        # keep operands few/wide — the carry chain is on the critical path,
        # so register the folded result once per request.
        tip_hi = (their_ip[0] << 8) | their_ip[1]
        tip_lo = (their_ip[2] << 8) | their_ip[3]
        ip_sum = Signal(20)
        ip_sum_q = Signal(20)
        icmp_f = Signal(20)
        icmp_f_q = Signal(20)
        ip_ck_q = Signal(16)
        icmp_ck_q = Signal(16)
        m.d.comb += [
            ip_sum.eq(0xD13E + ip_len + tip_hi + tip_lo),
            icmp_f.eq(icmp_sum - (8 + icmp_rx_ck)),
        ]
        m.d.sync += [
            ip_sum_q.eq(ip_sum), icmp_f_q.eq(icmp_f),
            ip_ck_q.eq(~((ip_sum_q[:16] + ip_sum_q[16:20])[:16])),
            icmp_ck_q.eq(~((icmp_f_q[:16] + icmp_f_q[16:20])[:16])),
        ]

        # per-position template byte, evaluated comb during the LOAD pass
        fb = Signal(8)
        m.d.comb += emem_rp.addr.eq(fidx - 42)
        with m.If(kind == 1):                      # ARP reply, 42 bytes
            with m.Switch(fidx):
                for i in range(6):
                    with m.Case(i):
                        m.d.comb += fb.eq(their_mac[i])
                    with m.Case(6 + i):
                        m.d.comb += fb.eq(OUR_MAC[i])
                    with m.Case(22 + i):
                        m.d.comb += fb.eq(OUR_MAC[i])
                    with m.Case(32 + i):
                        m.d.comb += fb.eq(their_mac[i])
                for i in range(4):
                    with m.Case(28 + i):
                        m.d.comb += fb.eq(OUR_IP[i])
                    with m.Case(38 + i):
                        m.d.comb += fb.eq(arp_spa[i])
                with m.Case(12):
                    m.d.comb += fb.eq(0x08)
                with m.Case(13):
                    m.d.comb += fb.eq(0x06)
                for i, v in enumerate((0, 1, 0x08, 0, 6, 4, 0, 2)):
                    with m.Case(14 + i):
                        m.d.comb += fb.eq(v)
        with m.Else():                             # ICMP echo reply
            with m.Switch(fidx):
                for i in range(6):
                    with m.Case(i):
                        m.d.comb += fb.eq(their_mac[i])
                    with m.Case(6 + i):
                        m.d.comb += fb.eq(OUR_MAC[i])
                for i in range(4):
                    with m.Case(26 + i):
                        m.d.comb += fb.eq(OUR_IP[i])
                    with m.Case(30 + i):
                        m.d.comb += fb.eq(their_ip[i])
                with m.Case(12):
                    m.d.comb += fb.eq(0x08)
                with m.Case(14):
                    m.d.comb += fb.eq(0x45)
                with m.Case(16):
                    m.d.comb += fb.eq(ip_len[8:16])
                with m.Case(17):
                    m.d.comb += fb.eq(ip_len[0:8])
                with m.Case(20):
                    m.d.comb += fb.eq(0x40)
                with m.Case(22):
                    m.d.comb += fb.eq(0x40)
                with m.Case(23):
                    m.d.comb += fb.eq(1)
                with m.Case(24):
                    m.d.comb += fb.eq(ip_ck_q[8:16])
                with m.Case(25):
                    m.d.comb += fb.eq(ip_ck_q[0:8])
                with m.Case(36):
                    m.d.comb += fb.eq(icmp_ck_q[0:8])
                with m.Case(37):
                    m.d.comb += fb.eq(icmp_ck_q[8:16])
                with m.Case(38):
                    m.d.comb += fb.eq(icmp_id[8:16])
                with m.Case(39):
                    m.d.comb += fb.eq(icmp_id[0:8])
                with m.Case(40):
                    m.d.comb += fb.eq(icmp_seq[8:16])
                with m.Case(41):
                    m.d.comb += fb.eq(icmp_seq[0:8])
                with m.Default():
                    m.d.comb += fb.eq(emem_rp.data)

        out_b = Signal(8)
        byte_q = Signal(8)    # last emitted DATA byte, feeds trailing CRC
        crc_go = Signal()
        advance = Signal()
        m.d.sync += crc_go.eq(0)
        with m.If(crc_go):
            m.d.sync += fcs.eq(_crc32_next_byte(fcs, byte_q))
        m.d.comb += [
            self.out_valid.eq(0),
            self.out_last.eq(0),
            self.out_byte.eq(out_b),
            advance.eq(self.out_valid & self.out_ready),
        ]

        # phase_rem: registered down-counter per phase; all "last byte"
        # compares hit one constant-compare net instead of an idx/frame_len
        # subtract+compare cone (was a 100 MHz critical path through the
        # FCS out_last -> idx LSR merge).
        phase_rem = Signal(12)

        with m.FSM(name="svc_tx_fsm"):
            with m.State("IDLE"):
                m.d.sync += self.busy.eq(0)
                with m.If(self.tx_req & self.tx_grant):
                    m.d.sync += [
                        idx.eq(0), fcs.eq(0xFFFFFFFF), self.busy.eq(1),
                        phase_rem.eq(8), fidx.eq(0),
                    ]
                    with m.If(kind == 1):
                        m.d.sync += [frame_len.eq(14 + 28), phase_rem.eq(42)]
                    with m.Else():
                        m.d.sync += [frame_len.eq(14 + 20 + 8 + echo_len),
                                     phase_rem.eq(42 + echo_len)]
                    m.next = "LOAD"

            with m.State("LOAD"):
                # one template byte per cycle; write-port inputs registered
                # so the fb mux/adder cone never reaches the RAMW port
                m.d.sync += [
                    tmem_wp.addr.eq(fidx),
                    tmem_wp.data.eq(fb),
                    tmem_wp.en.eq(1),
                ]
                with m.If(fidx == phase_rem - 1):
                    m.d.sync += [fidx.eq(0), phase_rem.eq(8)]
                    m.next = "LOAD_TAIL"
                with m.Else():
                    m.d.sync += fidx.eq(fidx + 1)

            with m.State("LOAD_TAIL"):
                # let the last registered write commit before preamble
                m.d.sync += tmem_wp.en.eq(0)
                m.next = "PREAMBLE"

            with m.State("PREAMBLE"):
                m.d.comb += [self.out_valid.eq(1),
                             out_b.eq(Mux(idx == 7, 0xD5, 0x55))]
                with m.If(advance):
                    m.d.sync += phase_rem.eq(phase_rem - 1)
                    with m.If(phase_rem == 1):
                        m.d.sync += [idx.eq(0), phase_rem.eq(frame_len)]
                        m.next = "DATA"
                    with m.Else():
                        m.d.sync += idx.eq(idx + 1)

            with m.State("DATA"):
                # byte + crc_go registered: RAM-read -> out_byte -> CRC -> fcs
                # all in one cycle was the clk critical path
                m.d.comb += [self.out_valid.eq(1), out_b.eq(tmem_rp.data),
                             tmem_rp.addr.eq(idx)]
                with m.If(advance):
                    m.d.sync += [byte_q.eq(out_b), crc_go.eq(1),
                                 phase_rem.eq(phase_rem - 1)]
                    with m.If(phase_rem == 1):
                        m.d.sync += idx.eq(0)
                        m.next = "CRC_DRAIN"
                    with m.Else():
                        m.d.sync += idx.eq(idx + 1)
                with m.Else():
                    m.d.sync += crc_go.eq(0)

            with m.State("CRC_DRAIN"):
                # last data byte is absorbed into fcs on this edge
                m.d.sync += [fcs_final.eq(~_crc32_next_byte(fcs, byte_q)),
                             phase_rem.eq(4)]
                m.next = "FCS"

            with m.State("FCS"):
                m.d.comb += [
                    self.out_valid.eq(1),
                    out_b.eq(fcs_final.word_select(idx[:2], 8)),
                    self.out_last.eq(phase_rem == 1),
                ]
                with m.If(advance):
                    m.d.sync += phase_rem.eq(phase_rem - 1)
                    with m.If(phase_rem == 1):
                        m.d.sync += self.tx_req.eq(0)
                        m.next = "IDLE"
                    with m.Else():
                        m.d.sync += idx.eq(idx + 1)

        # ---- request arbiter: ARP beats ICMP; both wait for grant ----
        # ~in_frame: echo buffer/checksum only settle after rx_last
        with m.If(~self.busy & ~self.tx_req & ~in_frame):
            with m.If(want_arp):
                m.d.sync += [self.tx_req.eq(1), kind.eq(1), want_arp.eq(0)]
            with m.Elif(want_ping):
                m.d.sync += [self.tx_req.eq(1), kind.eq(2), want_ping.eq(0)]
        return m
