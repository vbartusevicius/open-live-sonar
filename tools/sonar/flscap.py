"""`.flscap` capture file format: read/write raw 64-channel sonar windows.

Layout (little-endian):
  [0..3]   magic "FLSC"
  [4..5]   format version u16 (currently 1)
  [6..7]   header_len u16 (bytes of the JSON blob that follows)
  [8..]    JSON metadata (utf-8): board_id, fs_hz, n_samples, channels,
           ping_seq, tx config, temp_raw, hv_raw, settings_id, gain_hi,
           overflow, chunk_stats {received,resent,lost}, timestamp_utc
  [..]     samples: n_samples x channels x int16 (little-endian, signed
           12-bit values zero-extended to int16, row-major sample-major).

Deterministic, self-describing, fits bench/results/ (manifest.yaml references
sha256 + JSON metadata).
"""

from __future__ import annotations

import json
import struct
from dataclasses import dataclass
from pathlib import Path

MAGIC = b"FLSC"
VERSION = 1
HDR_FMT = "<4sHH"
HDR_SIZE = struct.calcsize(HDR_FMT)


@dataclass(frozen=True)
class Flscap:
    meta: dict
    samples: list[list[int]]  # [n_samples][channels]

    @property
    def n_samples(self) -> int:
        return len(self.samples)

    @property
    def channels(self) -> int:
        return len(self.samples[0]) if self.samples else 0


def write_flscap(path: Path, meta: dict, samples: list[list[int]]) -> None:
    n_ch = len(samples[0]) if samples else 0
    for row in samples:
        if len(row) != n_ch:
            raise ValueError("ragged sample matrix")
    blob = json.dumps(meta, sort_keys=True).encode("utf-8")
    body = struct.pack(HDR_FMT, MAGIC, VERSION, len(blob)) + blob
    flat = struct.pack(f"<{len(samples) * n_ch}h", *(v for row in samples for v in row))
    path.write_bytes(body + flat)


def read_flscap(path: Path) -> Flscap:
    raw = path.read_bytes()
    if len(raw) < HDR_SIZE:
        raise ValueError("flscap: file too short")
    magic, ver, hlen = struct.unpack_from(HDR_FMT, raw, 0)
    if magic != MAGIC:
        raise ValueError(f"flscap: bad magic {magic!r}")
    if ver != VERSION:
        raise ValueError(f"flscap: unsupported version {ver}")
    meta = json.loads(raw[HDR_SIZE : HDR_SIZE + hlen].decode("utf-8"))
    n_ch = int(meta["channels"])
    n_s = int(meta["n_samples"])
    off = HDR_SIZE + hlen
    vals = struct.unpack_from(f"<{n_s * n_ch}h", raw, off)
    samples = [list(vals[i * n_ch : (i + 1) * n_ch]) for i in range(n_s)]
    return Flscap(meta=meta, samples=samples)


def chunk_words_to_samples(data: bytes, channels: int = 64) -> list[list[int]]:
    """Unpack gateware-packed chunk data words -> per-sample lane matrix.

    Dense 12-bit packing: each sample is a 768-bit little-endian bitstream
    (24 x u32 words); lane i occupies bits [12i, 12i+12). 24 words = 96 B.
    """
    bytes_per_sample = channels * 12 // 8  # 96
    if len(data) % bytes_per_sample:
        raise ValueError("chunk data not a whole number of packed samples")
    samples: list[list[int]] = []
    for off in range(0, len(data), bytes_per_sample):
        v = int.from_bytes(data[off:off + bytes_per_sample], "little")
        samples.append([(v >> (12 * i)) & 0xFFF for i in range(channels)])
    return samples
