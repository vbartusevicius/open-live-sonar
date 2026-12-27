"""Hardware FLS1 binary packetizer with IEEE 802.3 CRC32 (matches tools/protocol/fls1.py bit-for-bit)."""

from __future__ import annotations

from amaranth import Array, Const, Elaboratable, Module, Signal

_CRC32_POLY_REV = 0xEDB88320


def _crc32_next_byte(crc: Signal, byte_in: Signal):
    """Combinational 8-bit reflected IEEE 802.3 CRC32 update matching zlib.crc32."""
    val = crc ^ byte_in
    for _ in range(8):
        val = (val >> 1) ^ (val[0] * _CRC32_POLY_REV)
    return val[:32]


class Fls1Framer(Elaboratable):
    """Emits valid FLS1 v1.0 binary frames (24-byte header + N payload bytes + 4-byte CRC32)."""

    def __init__(self) -> None:
        self.start = Signal(name="fls_start")
        self.msg_type = Signal(16, init=1, name="fls_msg_type")
        self.sequence = Signal(32, name="fls_sequence")
        self.timestamp_us = Signal(64, name="fls_timestamp_us")
        self.payload_len = Signal(16, name="fls_payload_len")

        self.payload_valid = Signal(name="fls_pl_valid")
        self.payload_ready = Signal(name="fls_pl_ready")
        self.payload_byte = Signal(8, name="fls_pl_byte")

        self.out_valid = Signal(name="fls_out_valid")
        self.out_ready = Signal(init=1, name="fls_out_ready")
        self.out_last = Signal(name="fls_out_last")
        self.out_byte = Signal(8, name="fls_out_byte")
        self.busy = Signal(name="fls_busy")

    def elaborate(self, platform) -> Module:
        m = Module()
        hdr_bytes = Array(Signal(8, name=f"hdr_{i}") for i in range(24))
        idx = Signal(5)
        rem = Signal(16)
        crc = Signal(32, init=0xFFFFFFFF)
        final_crc = Signal(32)

        def latch_header():
            # Little-endian FLS1 header: magic(4), ver(2)=0x0100, type(2), seq(4), ts(8), len(4)
            ops = [
                hdr_bytes[0].eq(ord("F")),
                hdr_bytes[1].eq(ord("L")),
                hdr_bytes[2].eq(ord("S")),
                hdr_bytes[3].eq(ord("1")),
                hdr_bytes[4].eq(0x00),  # minor = 0
                hdr_bytes[5].eq(0x01),  # major = 1
                hdr_bytes[6].eq(self.msg_type[0:8]),
                hdr_bytes[7].eq(self.msg_type[8:16]),
                hdr_bytes[8].eq(self.sequence[0:8]),
                hdr_bytes[9].eq(self.sequence[8:16]),
                hdr_bytes[10].eq(self.sequence[16:24]),
                hdr_bytes[11].eq(self.sequence[24:32]),
            ]
            for b in range(8):
                ops.append(hdr_bytes[12 + b].eq(self.timestamp_us[8 * b : 8 * (b + 1)]))
            ops.extend([
                hdr_bytes[20].eq(self.payload_len[0:8]),
                hdr_bytes[21].eq(self.payload_len[8:16]),
                hdr_bytes[22].eq(0),
                hdr_bytes[23].eq(0),
            ])
            return ops

        # registered header-byte prefetch (hdr_bytes[idx] is a 24-deep LUT
        # mux; keep it out of the out_byte -> skid write cone)
        f_byte = Signal(8)
        warm = Signal()
        byte_q = Signal(8)
        crc_go = Signal()
        m.d.sync += crc_go.eq(0)
        with m.If(crc_go):
            m.d.sync += crc.eq(_crc32_next_byte(crc, byte_q))

        # registered output skid: out_valid/out_byte/out_last are FFs, so
        # no framer-internal cone reaches the downstream skid FIFO write port
        emit_v = Signal()
        emit_b = Signal(8)
        emit_l = Signal()
        emit_rdy = Signal()
        out_q_v = Signal()
        out_q_b = Signal(8)
        out_q_l = Signal()
        m.d.comb += [
            emit_rdy.eq(~out_q_v | (out_q_v & self.out_ready)),
            self.out_valid.eq(out_q_v),
            self.out_byte.eq(out_q_b),
            self.out_last.eq(out_q_l),
        ]
        m.d.sync += out_q_v.eq(emit_v | (out_q_v & ~self.out_ready))
        with m.If(~out_q_v | self.out_ready):
            m.d.sync += [out_q_b.eq(emit_b), out_q_l.eq(emit_l)]

        with m.FSM(name="fls1_framer_fsm"):
            with m.State("IDLE"):
                m.d.comb += self.busy.eq(0)
                with m.If(self.start):
                    m.d.sync += [
                        *latch_header(),
                        idx.eq(0),
                        rem.eq(self.payload_len),
                        crc.eq(0xFFFFFFFF),
                        warm.eq(1),
                    ]
                    m.next = "HEADER"

            with m.State("HEADER"):
                cur_b = f_byte
                next_crc = _crc32_next_byte(crc, cur_b)
                m.d.comb += [
                    self.busy.eq(1),
                    emit_v.eq(~warm),
                    emit_b.eq(cur_b),
                    emit_l.eq(0),
                ]
                with m.If(warm):
                    m.d.sync += [warm.eq(0), f_byte.eq(hdr_bytes[0])]
                with m.Elif(emit_rdy):
                    m.d.sync += crc.eq(next_crc)
                    with m.If(idx != 23):
                        m.d.sync += f_byte.eq(hdr_bytes[(idx + 1)[:5]])
                    with m.If(idx == 23):
                        with m.If(rem == 0):
                            m.d.sync += [final_crc.eq(~next_crc), idx.eq(0)]
                            m.next = "TRAILER"
                        with m.Else():
                            m.next = "PAYLOAD"
                    with m.Else():
                        m.d.sync += idx.eq(idx + 1)

            with m.State("PAYLOAD"):
                # payload_byte -> out_byte -> 8-deep CRC XOR tree -> crc was
                # the 100 MHz critical path; trail the CRC by one cycle via
                # registered byte_q/crc_go (header bytes use registered
                # f_byte so their direct CRC update is short enough)
                m.d.comb += [
                    self.busy.eq(1),
                    self.payload_ready.eq(emit_rdy),
                    emit_v.eq(self.payload_valid),
                    emit_b.eq(self.payload_byte),
                    emit_l.eq(0),
                ]
                with m.If(self.payload_valid & emit_rdy):
                    m.d.sync += [byte_q.eq(self.payload_byte), crc_go.eq(1)]
                    with m.If(rem == 1):
                        m.d.sync += idx.eq(0)
                        m.next = "CRC_DRAIN"
                    with m.Else():
                        m.d.sync += rem.eq(rem - 1)
                with m.Else():
                    m.d.sync += crc_go.eq(0)

            with m.State("CRC_DRAIN"):
                m.d.comb += self.busy.eq(1)
                m.d.sync += [crc_go.eq(0),
                             final_crc.eq(~_crc32_next_byte(crc, byte_q))]
                m.next = "TRAILER"

            with m.State("TRAILER"):
                crc_byte = (final_crc >> (idx[:2] * 8))[:8]
                m.d.comb += [
                    self.busy.eq(1),
                    emit_v.eq(1),
                    emit_b.eq(crc_byte),
                    emit_l.eq(idx == 3),
                ]
                with m.If(emit_rdy):
                    with m.If(idx == 3):
                        m.next = "IDLE"
                    with m.Else():
                        m.d.sync += idx.eq(idx + 1)

        return m
