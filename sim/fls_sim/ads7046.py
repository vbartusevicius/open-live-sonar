"""ADS7046 behavioral model shared by gateware sim tests and host checks.

Timing model (TI ADS7046 datasheet):
  CS_N falls  -> SDO drives leading 0.
  SCLK rising edge k (k=1..15) -> SDO drives bit D(12-k) (D11 after edge 1).
  15 SCLKs minimum per frame (tCONV = 15 tSCLK); after 15 clocks the device
  enters ACQ; more clocks output zeros. Data pipelined by one conversion.
We model the host-visible interface: given the current conversion result
(12-bit straight binary, 0..4095), produce the SDO level for every SCLK
edge count the gateware can sample.
"""

from __future__ import annotations


def ads7046_frame_bits(value: int, frame_sclks: int = 16) -> list[int]:
    """SDO bit visible at each SCLK falling edge k = 0..frame_sclks-1.

    At falling edge 0: leading 0. At falling edge k in 1..12: D(12-k)
    (D11 first). Edges 13..: zeros (device in ACQ / tri-state pulled 0).
    """
    if not 0 <= value <= 0xFFF:
        raise ValueError("ADS7046 code is 12-bit")
    bits: list[int] = []
    for k in range(frame_sclks):
        if k == 0:
            bits.append(0)
        elif k <= 12:
            bits.append((value >> (12 - k)) & 1)
        else:
            bits.append(0)
    return bits


WORDS_PER_SAMPLE = 24  # 64 lanes x 12 b = 768 b, dense-packed


def pack_sample(sample: list[int]) -> int:
    """Dense 768-bit little-endian packing: lane i occupies bits [12i, 12i+12).
    Matches the capture_seq.py shiftr layout (word w = bits [32w, 32w+32))."""
    v = 0
    for i, code in enumerate(sample):
        v |= (code & 0xFFF) << (12 * i)
    return v


def expected_word(samples: list[list[int]], s: int, w: int) -> int:
    """Expected SDRAM word w of sample s for the dense packer."""
    return (pack_sample(samples[s]) >> (32 * w)) & 0xFFFFFFFF


def expected_data_words(samples: list[list[int]], s: int) -> list[int]:
    return [expected_word(samples, s, w) for w in range(WORDS_PER_SAMPLE)]


def golden_window(channels: int, n_samples: int, fn) -> list[list[int]]:
    """Golden sample matrix: fn(sample_idx, lane) -> 12-bit code."""
    return [[fn(s, ch) & 0xFFF for ch in range(channels)] for s in range(n_samples)]
