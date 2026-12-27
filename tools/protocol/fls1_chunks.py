"""FLS1 RAW_CHUNK / RESEND_REQ payload codecs (MIMO raw-capture path).

Split from fls1.py to keep the 400-line file budget (AGENTS.md).
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

from .fls1 import Fls1Error, IPayloadCodec, MessageType

@dataclass(frozen=True)
class RawChunkMeta:
    """32-byte RAW_CHUNK payload header (fls_fpga/mimo/capture_seq.py).

    word2 flags (bits 16..): bit0 gain_hi, bit1 overflow, bit2 sensor_valid,
    bit3 hv_valid, bit4 hv_present (fail-safe: asserted unless HV absence is
    provable — a passive OC flag cannot prove it, so stays 1), bit5 hv_ready
    (both rails proven up: HV_MON_P/N both LOW on the U_MON swapped-input
    wiring; TX is inhibited otherwise).
    """

    chunk_idx: int
    chunk_count: int
    word_offset: int
    n_words: int
    gain_hi: int
    overflow: int
    ping_seq: int
    fs_hz: int
    temp_raw: int
    hv_raw: int
    n_samples: int
    settings_id: int
    sensor_valid: int = 0
    hv_valid: int = 0
    hv_present: int = 0
    hv_ready: int = 0


class RawChunkCodec(IPayloadCodec):
    _META_FMT = "<IIIIIIII"
    META_SIZE = struct.calcsize(_META_FMT)  # 32

    @property
    def msg_type(self) -> MessageType:
        return MessageType.RAW_CHUNK

    def encode(self, obj: object) -> bytes:
        assert isinstance(obj, tuple) and len(obj) == 2
        meta, data = obj
        assert isinstance(meta, RawChunkMeta) and isinstance(data, bytes)
        return struct.pack(
            self._META_FMT,
            meta.chunk_idx | (meta.chunk_count << 16),
            meta.word_offset,
            meta.n_words | (meta.gain_hi << 16) | (meta.overflow << 17)
            | (meta.sensor_valid << 18) | (meta.hv_valid << 19)
            | (meta.hv_present << 20) | (meta.hv_ready << 21),
            meta.ping_seq,
            meta.fs_hz,
            meta.temp_raw | (meta.hv_raw << 16),
            meta.n_samples,
            meta.settings_id,
        ) + data

    def decode(self, raw: bytes) -> tuple[RawChunkMeta, bytes]:
        if len(raw) < self.META_SIZE:
            raise Fls1Error("RAW_CHUNK payload truncated")
        w0, w1, w2, w3, w4, w5, w6, w7 = struct.unpack_from(self._META_FMT, raw, 0)
        meta = RawChunkMeta(
            chunk_idx=w0 & 0xFFFF,
            chunk_count=(w0 >> 16) & 0xFFFF,
            word_offset=w1,
            n_words=w2 & 0xFFFF,
            gain_hi=(w2 >> 16) & 1,
            overflow=(w2 >> 17) & 1,
            ping_seq=w3,
            fs_hz=w4,
            temp_raw=w5 & 0xFFFF,
            hv_raw=(w5 >> 16) & 0xFFFF,
            n_samples=w6,
            settings_id=w7,
            sensor_valid=(w2 >> 18) & 1,
            hv_valid=(w2 >> 19) & 1,
            hv_present=(w2 >> 20) & 1,
            hv_ready=(w2 >> 21) & 1,
        )
        data = raw[self.META_SIZE :]
        if len(data) != meta.n_words * 4:
            raise Fls1Error(f"RAW_CHUNK data length {len(data)} != n_words*4 ({meta.n_words * 4})")
        return meta, data


class ResendReqCodec(IPayloadCodec):
    @property
    def msg_type(self) -> MessageType:
        return MessageType.RESEND_REQ

    def encode(self, obj: object) -> bytes:
        return struct.pack("<H", int(obj) & 0xFFFF)

    def decode(self, raw: bytes) -> int:
        if len(raw) < 2:
            raise Fls1Error("RESEND_REQ payload truncated")
        return struct.unpack_from("<H", raw, 0)[0]


