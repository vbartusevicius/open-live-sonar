"""Pure-Python host tests: flscap round-trip, chunk unpacking vs golden model,
RAW_CHUNK codec + protocol fuzz, quicklook on a synthetic capture."""

from __future__ import annotations

import json
import random
import struct
import sys
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "fpga"))
sys.path.insert(0, str(ROOT))

from protocol.fls1 import Fls1Codec, Fls1Error, MessageType  # noqa: E402
from sim.fls_sim.ads7046 import (  # noqa: E402
    WORDS_PER_SAMPLE, ads7046_frame_bits, expected_word, pack_sample)
from sonar.flscap import chunk_words_to_samples, read_flscap, write_flscap  # noqa: E402
from sonar.quicklook import analyze  # noqa: E402


def test_ads7046_frame_model_matches_datasheet_order():
    bits = ads7046_frame_bits(0xABC)
    assert bits[0] == 0
    expected = [(0xABC >> (12 - k)) & 1 for k in range(1, 13)]
    assert bits[1:13] == expected
    assert bits[13:] == [0] * (len(bits) - 13)


def test_pack_sample_dense_layout():
    s = [0x000] + [0] * 63
    v = pack_sample(s)
    assert v == 0
    s[1] = 0xABC
    assert (pack_sample(s) >> 12) & 0xFFF == 0xABC
    s[63] = 0x555
    assert (pack_sample(s) >> (12 * 63)) & 0xFFF == 0x555
    # word 0 covers lanes 0..2 (lane2 low 8 bits spill into bits 24..31)
    s[2] = 0xF0F
    assert expected_word([s], 0, 0) == (0xABC << 12) | (0x0F << 24)


def test_chunk_words_to_samples_decodes_packer_layout():
    rng = random.Random(7)
    channels, n_s = 64, 5
    samples = [[rng.randrange(4096) for _ in range(channels)] for _ in range(n_s)]
    data = b"".join(
        struct.pack("<I", expected_word(samples, s, w))
        for s in range(n_s) for w in range(WORDS_PER_SAMPLE)
    )
    assert chunk_words_to_samples(data) == samples
    # split anywhere — dense decode is byte-aligned, not word-aligned only
    with pytest.raises(ValueError):
        chunk_words_to_samples(data[:-1])


def test_flscap_roundtrip(tmp_path: Path):
    samples = [[(s * 7 + ch) % 4096 for ch in range(64)] for s in range(64)]
    meta = {"fs_hz": 2_000_000, "n_samples": 64, "channels": 64, "ping_seq": 3}
    p = tmp_path / "t.flscap"
    write_flscap(p, meta, samples)
    cap = read_flscap(p)
    assert cap.meta["fs_hz"] == 2_000_000
    assert cap.samples == samples


def test_raw_chunk_codec_roundtrip_and_fuzz():
    codec = Fls1Codec()
    from protocol.fls1 import RawChunkMeta
    meta = RawChunkMeta(2, 10, 680, 340, 1, 0, 42, 2_000_000, 111, 222, 4096, 7)
    payload = codec.encode_message(MessageType.RAW_CHUNK, 99, 0,
                                 (meta, bytes(range(256)) * 5 + b"\x11" * 80))
    frame = codec.decode_frame(payload)
    m2, data = codec.decode_payload(frame)
    assert m2 == meta and len(data) == meta.n_words * 4

    # Fuzz: bit flips must be rejected by CRC; truncation rejected
    rng = random.Random(1)
    for _ in range(200):
        buf = bytearray(payload)
        i = rng.randrange(len(buf) - 8)
        buf[i] ^= 1 << rng.randrange(8)
        try:
            codec.decode_frame(bytes(buf))
        except Fls1Error:
            pass
        else:
            raise AssertionError(f"corrupted frame accepted (byte {i})")
    for cut in (0, 5, 23, 24, len(payload) - 1):
        try:
            codec.decode_frame(payload[:cut])
            raise AssertionError("truncated frame accepted")
        except Fls1Error:
            pass


def test_resend_req_codec():
    codec = Fls1Codec()
    raw = codec.encode_message(MessageType.RESEND_REQ, 1, 0, 17)
    frame = codec.decode_frame(raw)
    assert codec.decode_payload(frame) == 17


def test_contract_pin_map_complete_and_unique():
    from fls_fpga.mimo.mimo_pins import build_mimo_pin_map
    pm = build_mimo_pin_map()
    assert len(set(pm.values())) == len(pm), "duplicate ball assignment"
    assert pm["CLK_48M"] == "J20"      # PCLKT true global clock input
    for name in ("SCLK_2M4", "CS_N_2M4", "GAIN_SEL", "CAL",
                 "TX_EN", "OVP_FAULT", "I2C_SDA", "I2C_SCL",
                 "NTC_SNS", "FOIL_SNS", "HV_MON_P", "HV_MON_N",
                 "ETH_RX_CLK", "ETH_TX_CLK", "SD_CLK", "USER_LED_N"):
        assert name in pm, f"missing contract signal {name}"
    for i in range(4):
        assert f"TX_NCO[{i}]" in pm
    for side in "LR":
        for ch in range(32):
            assert f"SDO_{side}[{ch}]" in pm
    for i in range(32):
        assert f"SD_DQ[{i}]" in pm


def test_quicklook_detects_dead_channel_and_tone(tmp_path: Path):
    import math
    fs, n_s = 2_000_000, 512
    f_tone = 550_000  # inside TX1 band (500-595 kHz)
    samples = []
    for s in range(n_s):
        row = [int(2048 + 400 * math.sin(2 * math.pi * f_tone * s / fs)) for _ in range(64)]
        row[33] = 0  # dead channel
        samples.append(row)
    p = tmp_path / "q.flscap"
    write_flscap(p, {"fs_hz": fs, "n_samples": n_s, "channels": 64}, samples)
    res = analyze(p, tmp_path)
    assert 33 in res["dead_channels"]
    assert res["band_energy"][1] == max(res["band_energy"])
    assert res["band_energy"][1] > 3 * res["band_energy"][0]
    assert (tmp_path / "q_spectrum.svg").exists()
