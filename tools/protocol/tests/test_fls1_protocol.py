"""Unit tests for FLS1 binary protocol codec and loss-tolerant stream tracker (DAT-2)."""

import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from tools.ota_flash import FlsOtaFlasher, IUdpTransport, OtaFlashConfig
from tools.protocol.fls1 import (
    GOLDEN_PROTECT_END_ADDR,
    HEADER_FMT,
    MAGIC,
    MAX_PAYLOAD_BYTES,
    PROTOCOL_VERSION,
    BeamFramePayload,
    ControlPayload,
    Fls1Codec,
    Fls1Error,
    MessageType,
    OtaCommandPayload,
    OtaOpcode,
    StatusPayload,
    StreamTracker,
)


def test_roundtrip_beam_status_and_control():
    codec = Fls1Codec()
    beam = BeamFramePayload(
        settings_id=7,
        calibration_id=42,
        active_slots_mask=0b1111,
        channel_count=128,
        beam_index=63,
        range_bin_start=12,
        magnitudes=(100, 250, 1024, 65535),
    )
    raw = codec.encode_message(MessageType.BEAM_FRAME, 101, 123456789, beam)
    frame = codec.decode_frame(raw)
    assert frame.header.sequence == 101
    assert frame.header.timestamp_us == 123456789
    assert codec.decode_payload(frame) == beam

    status = StatusPayload(0b0001, 32, 100, 425, 500, 500, 85, 0)
    sraw = codec.encode_message(MessageType.STATUS, 102, 2000, status)
    assert codec.decode_payload(codec.decode_frame(sraw)) == status

    ctrl = ControlPayload(settings_id=9, range_m_x10=250, tx_vpp=125, waveform_mode=1, raw_iq_enable=0, rearm_hv=0)
    craw = codec.encode_message(MessageType.CONTROL, 103, 3000, ctrl)
    assert codec.decode_payload(codec.decode_frame(craw)) == ctrl


def test_rejects_malformed_magic_version_type_length_and_crc():
    codec = Fls1Codec()
    valid = bytearray(codec.encode_frame(MessageType.ACK, 1, 10, b"\x01\x02"))

    # Bad magic
    bad_magic = bytearray(valid)
    bad_magic[0:4] = b"BAD!"
    with pytest.raises(Fls1Error, match="magic"):
        codec.decode_frame(bytes(bad_magic))

    # Unsupported major version (v2.0)
    bad_ver = codec.encode_frame(MessageType.ACK, 1, 10, b"\x01", version=0x0200)
    with pytest.raises(Fls1Error, match="major version"):
        codec.decode_frame(bad_ver)

    # Additive minor version (v1.3) must be accepted and trailing unknown bytes ignored
    status = StatusPayload(0b0011, 64, 100, 400, 500, 500, 88, 0)
    v13_payload = codec._registry[MessageType.STATUS].encode(status) + b"\xAA\xBB\xCC"
    v13 = codec.encode_frame(MessageType.STATUS, 2, 20, v13_payload, version=0x0103)
    f13 = codec.decode_frame(v13)
    assert f13.header.minor_version == 3
    assert codec.decode_payload(f13) == status

    # Unknown message type
    raw_hdr = struct.pack(HEADER_FMT, MAGIC, PROTOCOL_VERSION, 0x00FF, 1, 10, 0)
    with pytest.raises(Fls1Error, match="unknown message type"):
        codec.decode_frame(raw_hdr + b"\x00\x00\x00\x00")

    # Truncated frame
    with pytest.raises(Fls1Error):
        codec.decode_frame(bytes(valid[:-2]))

    # Oversized payload
    with pytest.raises(Fls1Error, match="exceeds"):
        codec.encode_frame(MessageType.IQ_BLOCK, 1, 10, b"\x00" * (MAX_PAYLOAD_BYTES + 1))

    # Corrupted CRC
    bad_crc = bytearray(valid)
    bad_crc[-1] ^= 0xFF
    with pytest.raises(Fls1Error, match="CRC32"):
        codec.decode_frame(bytes(bad_crc))


def test_stream_tracker_handles_loss_reordering_duplicates_and_corruption():
    codec = Fls1Codec()
    tracker = StreamTracker(codec)

    p1 = codec.encode_frame(MessageType.ACK, 10, 100, b"a")
    p2 = codec.encode_frame(MessageType.ACK, 13, 200, b"b")  # 2 lost (11, 12)
    p3 = codec.encode_frame(MessageType.ACK, 13, 200, b"b")  # duplicate
    p4 = codec.encode_frame(MessageType.ACK, 11, 150, b"c")  # reordered late packet
    p5 = b"garbage"

    assert tracker.ingest(p1) is not None
    assert tracker.ingest(p2) is not None
    assert tracker.ingest(p3) is None
    assert tracker.ingest(p4) is None
    assert tracker.ingest(p5) is None

    assert tracker.health.received == 2
    assert tracker.health.lost == 2
    assert tracker.health.duplicates == 1
    assert tracker.health.reordered == 1
    assert tracker.health.malformed == 1


def test_ota_command_codec_and_host_flasher_with_loss_and_golden_guard():
    codec = Fls1Codec()
    cmd = OtaCommandPayload(OtaOpcode.WRITE_PAGE, GOLDEN_PROTECT_END_ADDR, 4, 0, b"\xDE\xAD\xBE\xEF")
    raw = codec.encode_message(MessageType.OTA_CMD, 5, 99, cmd)
    assert codec.decode_payload(codec.decode_frame(raw)) == cmd

    # Golden slot address (< 0x200000) must be rejected at config construction
    with pytest.raises(ValueError, match="Golden"):
        OtaFlashConfig(base_addr=0x000000)

    class MockHeadTransport(IUdpTransport):
        def __init__(self) -> None:
            self.flash = bytearray(b"\xFF" * (128 * 1024))
            self.drops_left = 2
            self.rebooted = False

        def exchange(self, packet: bytes, timeout_s: float) -> bytes | None:
            if self.drops_left > 0:
                self.drops_left -= 1
                return None  # Simulate dropped UDP packet over Wi-Fi/FTP
            frame = codec.decode_frame(packet)
            pl = codec.decode_payload(frame)
            assert isinstance(pl, OtaCommandPayload)
            if pl.opcode == OtaOpcode.WRITE_PAGE:
                off = pl.address - GOLDEN_PROTECT_END_ADDR
                self.flash[off : off + len(pl.data)] = pl.data
            elif pl.opcode == OtaOpcode.REBOOT:
                self.rebooted = True
            return codec.encode_frame(MessageType.ACK, frame.header.sequence, 0, b"")

    mock = MockHeadTransport()
    img = bytes((i * 37) & 0xFF for i in range(600))
    res = FlsOtaFlasher(mock, codec, OtaFlashConfig(timeout_s=0.01)).flash_bytes(img)
    assert res.bytes_written == 600
    assert res.blocks_erased == 1
    assert res.pages_written == 3
    assert res.retries == 2
    assert res.rebooted is True
    assert mock.rebooted is True
    assert bytes(mock.flash[:600]) == img
