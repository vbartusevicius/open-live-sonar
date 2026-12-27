"""Versioned FLS1 binary wire protocol (docs/protocol.md, DAT-2).

Frame layout (little-endian):
  [0..3]   magic           = b"FLS1"
  [4..5]   version         = u16 (major << 8 | minor; major=1, minor=0 -> 0x0100)
  [6..7]   msg_type        = u16 (MessageType)
  [8..11]  sequence        = u32
  [12..19] timestamp_us    = u64
  [20..23] payload_len     = u32 (<= MAX_PAYLOAD_BYTES)
  [24..]   payload         = payload_len bytes
  [end-4:] crc32           = u32 (IEEE 802.3 CRC32 over header + payload)
"""

from __future__ import annotations

import struct
import zlib
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import IntEnum
from typing import Dict, Type

MAGIC = b"FLS1"
VERSION_MAJOR = 1
VERSION_MINOR = 0
PROTOCOL_VERSION = (VERSION_MAJOR << 8) | VERSION_MINOR
HEADER_FMT = "<4sHHIQI"
HEADER_SIZE = struct.calcsize(HEADER_FMT)  # 24 bytes
TRAILER_FMT = "<I"
TRAILER_SIZE = struct.calcsize(TRAILER_FMT)  # 4 bytes
MAX_PAYLOAD_BYTES = 1400


class MessageType(IntEnum):
    BEAM_FRAME = 0x0001
    IQ_BLOCK = 0x0002
    STATUS = 0x0003
    CAL = 0x0004
    CONTROL = 0x0005
    ACK = 0x0006
    ERROR = 0x0007
    OTA_CMD = 0x0008
    RAW_CHUNK = 0x0009      # MIMO raw-capture window chunk (tools/sonar/flscap.py)
    RESEND_REQ = 0x000A     # host -> head: re-emit RAW_CHUNK chunk_idx


class OtaOpcode(IntEnum):
    BEGIN = 1
    ERASE_BLOCK = 2
    WRITE_PAGE = 3
    VERIFY = 4
    REBOOT = 5


GOLDEN_PROTECT_END_ADDR = 0x00200000


class Fls1Error(ValueError):
    """Raised when an FLS1 frame fails framing, version, bounds, or CRC checks."""


@dataclass(frozen=True)
class Fls1Header:
    version: int
    msg_type: MessageType
    sequence: int
    timestamp_us: int
    payload_len: int

    @property
    def major_version(self) -> int:
        return (self.version >> 8) & 0xFF

    @property
    def minor_version(self) -> int:
        return self.version & 0xFF


@dataclass(frozen=True)
class Fls1Frame:
    header: Fls1Header
    payload: bytes


class IPayloadCodec(ABC):
    """Strategy interface for message-type specific payload encoding/decoding."""

    @property
    @abstractmethod
    def msg_type(self) -> MessageType:
        ...

    @abstractmethod
    def encode(self, obj: object) -> bytes:
        ...

    @abstractmethod
    def decode(self, raw: bytes) -> object:
        ...


@dataclass(frozen=True)
class BeamFramePayload:
    settings_id: int
    calibration_id: int
    active_slots_mask: int
    channel_count: int
    beam_index: int
    range_bin_start: int
    magnitudes: tuple[int, ...]


@dataclass(frozen=True)
class StatusPayload:
    active_slots_mask: int
    channel_count: int
    tx_vpp: int
    water_temp_c_x100: int
    hv_pos_v_x10: int
    hv_neg_v_x10: int
    submersion_khz: int
    trip_flags: int


@dataclass(frozen=True)
class ControlPayload:
    settings_id: int
    range_m_x10: int
    tx_vpp: int
    waveform_mode: int  # 0 = CW, 1 = LFM CHIRP
    raw_iq_enable: int
    rearm_hv: int
    # Additive v1.1 pre-DSP Carrier/FPGA hardware controls (defaults preserve v1.0 compatibility)
    rx_pga_code: int = 0        # ADS131M08 PGA code 0..7 (1x..128x)
    burst_cycles: int = 16      # TX burst length in carrier cycles (4..64)
    blanking_dm: int = 6        # Near-field RX blanking in decimeters (0.6 m)
    cf_exponent_x10: int = 0    # FPGA Coherence Factor exponent x10 (0=Off, 5=CF^0.5, 10=CF^1.0, 15=CF^1.5)
    window_mode: int = 1        # Apodization window: 0=Uniform, 1=Hann, 2=Blackman
    jitter_enable: int = 1      # Per-ping LFSR jitter (IMG-12)


@dataclass(frozen=True)
class OtaCommandPayload:
    opcode: OtaOpcode
    address: int
    length: int
    expected_crc32: int = 0
    data: bytes = b""


class BeamFrameCodec(IPayloadCodec):
    _META_FMT = "<IIBBHH"
    _META_SIZE = struct.calcsize(_META_FMT)

    @property
    def msg_type(self) -> MessageType:
        return MessageType.BEAM_FRAME

    def encode(self, obj: object) -> bytes:
        assert isinstance(obj, BeamFramePayload)
        meta = struct.pack(
            self._META_FMT,
            obj.settings_id,
            obj.calibration_id,
            obj.active_slots_mask,
            obj.channel_count,
            obj.beam_index,
            obj.range_bin_start,
        )
        mags = struct.pack(f"<{len(obj.magnitudes)}H", *obj.magnitudes)
        return meta + mags

    def decode(self, raw: bytes) -> BeamFramePayload:
        if len(raw) < self._META_SIZE:
            raise Fls1Error("BEAM_FRAME payload truncated")
        sid, cid, mask, ch, beam, r0 = struct.unpack_from(self._META_FMT, raw, 0)
        rem = raw[self._META_SIZE :]
        count = len(rem) // 2
        mags = struct.unpack_from(f"<{count}H", rem, 0) if count else ()
        return BeamFramePayload(sid, cid, mask, ch, beam, r0, mags)


class StatusCodec(IPayloadCodec):
    _FMT = "<BBHhHHHI"
    _SIZE = struct.calcsize(_FMT)

    @property
    def msg_type(self) -> MessageType:
        return MessageType.STATUS

    def encode(self, obj: object) -> bytes:
        assert isinstance(obj, StatusPayload)
        return struct.pack(
            self._FMT,
            obj.active_slots_mask,
            obj.channel_count,
            obj.tx_vpp,
            obj.water_temp_c_x100,
            obj.hv_pos_v_x10,
            obj.hv_neg_v_x10,
            obj.submersion_khz,
            obj.trip_flags,
        )

    def decode(self, raw: bytes) -> StatusPayload:
        if len(raw) < self._SIZE:
            raise Fls1Error("STATUS payload truncated")
        # Ignore additive trailing bytes within the same major version (docs/protocol.md)
        return StatusPayload(*struct.unpack_from(self._FMT, raw, 0))


class ControlCodec(IPayloadCodec):
    _FMT = "<IHHBBB"
    _SIZE = struct.calcsize(_FMT)
    _EXT_FMT = "<BBBBBB"
    _EXT_SIZE = struct.calcsize(_EXT_FMT)

    @property
    def msg_type(self) -> MessageType:
        return MessageType.CONTROL

    def encode(self, obj: object) -> bytes:
        assert isinstance(obj, ControlPayload)
        base = struct.pack(
            self._FMT,
            obj.settings_id,
            obj.range_m_x10,
            obj.tx_vpp,
            obj.waveform_mode,
            obj.raw_iq_enable,
            obj.rearm_hv,
        )
        ext = struct.pack(
            self._EXT_FMT,
            obj.rx_pga_code & 0x07,
            max(4, min(64, obj.burst_cycles)),
            max(0, min(50, obj.blanking_dm)),
            max(0, min(20, obj.cf_exponent_x10)),
            obj.window_mode & 0x03,
            obj.jitter_enable & 0x01,
        )
        return base + ext

    def decode(self, raw: bytes) -> ControlPayload:
        if len(raw) < self._SIZE:
            raise Fls1Error("CONTROL payload truncated")
        base = struct.unpack_from(self._FMT, raw, 0)
        if len(raw) >= self._SIZE + self._EXT_SIZE:
            ext = struct.unpack_from(self._EXT_FMT, raw, self._SIZE)
            return ControlPayload(*base, *ext)
        return ControlPayload(*base)


class OtaCommandCodec(IPayloadCodec):
    _META_FMT = "<BIII"
    _META_SIZE = struct.calcsize(_META_FMT)

    @property
    def msg_type(self) -> MessageType:
        return MessageType.OTA_CMD

    def encode(self, obj: object) -> bytes:
        assert isinstance(obj, OtaCommandPayload)
        if len(obj.data) > 256:
            raise Fls1Error("OTA page data exceeds 256-byte W25Q64 page size")
        return struct.pack(self._META_FMT, int(obj.opcode), obj.address, obj.length, obj.expected_crc32) + obj.data

    def decode(self, raw: bytes) -> OtaCommandPayload:
        if len(raw) < self._META_SIZE:
            raise Fls1Error("OTA_CMD payload truncated")
        op, addr, length, crc32 = struct.unpack_from(self._META_FMT, raw, 0)
        try:
            opcode = OtaOpcode(op)
        except ValueError as exc:
            raise Fls1Error(f"unknown OTA opcode: {op}") from exc
        return OtaCommandPayload(opcode, addr, length, crc32, raw[self._META_SIZE :])


class Fls1Codec:
    """Extensible FLS1 binary frame encoder/decoder with pluggable payload strategies."""

    def __init__(self, codecs: tuple[IPayloadCodec, ...] | None = None) -> None:
        default_codecs: tuple[IPayloadCodec, ...] = (
            BeamFrameCodec(),
            StatusCodec(),
            ControlCodec(),
            OtaCommandCodec(),
            RawChunkCodec(),
            ResendReqCodec(),
        )
        self._registry: Dict[MessageType, IPayloadCodec] = {
            c.msg_type: c for c in (codecs if codecs is not None else default_codecs)
        }

    def register(self, codec: IPayloadCodec) -> None:
        self._registry[codec.msg_type] = codec

    def encode_frame(
        self,
        msg_type: MessageType,
        sequence: int,
        timestamp_us: int,
        payload: bytes,
        version: int = PROTOCOL_VERSION,
    ) -> bytes:
        if len(payload) > MAX_PAYLOAD_BYTES:
            raise Fls1Error(f"payload {len(payload)} exceeds {MAX_PAYLOAD_BYTES} bytes")
        header = struct.pack(
            HEADER_FMT, MAGIC, version, int(msg_type), sequence & 0xFFFFFFFF, timestamp_us, len(payload)
        )
        body = header + payload
        crc = zlib.crc32(body) & 0xFFFFFFFF
        return body + struct.pack(TRAILER_FMT, crc)

    def encode_message(
        self, msg_type: MessageType, sequence: int, timestamp_us: int, obj: object
    ) -> bytes:
        if msg_type not in self._registry:
            raise Fls1Error(f"no codec registered for {msg_type}")
        return self.encode_frame(msg_type, sequence, timestamp_us, self._registry[msg_type].encode(obj))

    def decode_frame(self, raw: bytes) -> Fls1Frame:
        if len(raw) < HEADER_SIZE + TRAILER_SIZE:
            raise Fls1Error("frame shorter than minimum header + CRC32")
        magic, version, raw_type, seq, ts_us, payload_len = struct.unpack_from(HEADER_FMT, raw, 0)
        if magic != MAGIC:
            raise Fls1Error(f"invalid magic: {magic!r}")
        if ((version >> 8) & 0xFF) != VERSION_MAJOR:
            raise Fls1Error(f"unsupported protocol major version: 0x{version:04x}")
        try:
            msg_type = MessageType(raw_type)
        except ValueError as exc:
            raise Fls1Error(f"unknown message type: 0x{raw_type:04x}") from exc
        if payload_len > MAX_PAYLOAD_BYTES:
            raise Fls1Error(f"oversized payload length: {payload_len}")
        expected_len = HEADER_SIZE + payload_len + TRAILER_SIZE
        if len(raw) != expected_len:
            raise Fls1Error(f"length mismatch: got {len(raw)}, expected {expected_len}")
        body = raw[: HEADER_SIZE + payload_len]
        (rx_crc,) = struct.unpack_from(TRAILER_FMT, raw, HEADER_SIZE + payload_len)
        calc_crc = zlib.crc32(body) & 0xFFFFFFFF
        if rx_crc != calc_crc:
            raise Fls1Error(f"CRC32 mismatch: got 0x{rx_crc:08x}, expected 0x{calc_crc:08x}")
        header = Fls1Header(version, msg_type, seq, ts_us, payload_len)
        return Fls1Frame(header, raw[HEADER_SIZE : HEADER_SIZE + payload_len])

    def decode_payload(self, frame: Fls1Frame) -> object:
        codec = self._registry.get(frame.header.msg_type)
        if codec is None:
            raise Fls1Error(f"no payload decoder for {frame.header.msg_type}")
        return codec.decode(frame.payload)


@dataclass
class StreamHealth:
    received: int = 0
    lost: int = 0
    reordered: int = 0
    duplicates: int = 0
    malformed: int = 0


class StreamTracker:
    """Loss-tolerant FLS1 sequence tracker (docs/protocol.md): rejects stale/reordered duplicates."""

    def __init__(self, codec: Fls1Codec | None = None) -> None:
        self._codec = codec or Fls1Codec()
        self._last_seq: int | None = None
        self.health = StreamHealth()

    def ingest(self, raw: bytes) -> Fls1Frame | None:
        try:
            frame = self._codec.decode_frame(raw)
        except Fls1Error:
            self.health.malformed += 1
            return None
        seq = frame.header.sequence
        if self._last_seq is None:
            self._last_seq = seq
            self.health.received += 1
            return frame
        delta = (seq - self._last_seq) & 0xFFFFFFFF
        if delta == 0:
            self.health.duplicates += 1
            return None
        if delta >= 0x80000000:
            self.health.reordered += 1
            return None
        if delta > 1:
            self.health.lost += delta - 1
        self._last_seq = seq
        self.health.received += 1
        return frame

# Late import avoids a module cycle; re-exported for existing users.
from .fls1_chunks import (  # noqa: E402
    RawChunkCodec,
    RawChunkMeta,
    ResendReqCodec,
)
