# Head ↔ dry box ↔ app protocol (v0 skeleton)

Status: draft skeleton (2026-11-15). Referenced by AGENTS.md and ADR-0011/0017. Byte-level details are fixed in
phase 2 together with the Python reader in `tools/` and golden captures.

## Transport

- Head → dry box: UDP over Gigabit Ethernet (PoE), one datagram per frame slice, sequence-numbered.
- Dry box → app: WebSocket over Wi-Fi (binary frames for images, JSON for status/control).
- Every message starts with: magic `FLS1`, protocol version (u16), message type (u16), sequence (u32),
  head timestamp (u64, µs), payload length (u32); little-endian. Unknown versions or types are rejected and counted.

## Message types

| Type | Direction | Content |
| --- | --- | --- |
| `BEAM_FRAME` | head → box → app | beam × range magnitude (u8/u16), beam angles, range start/step, settings id |
| `IQ_BLOCK` | head → box (debug only) | raw I/Q per channel, on demand |
| `STATUS` | head → box → app | IMU level/heading, temperatures, rail voltages, TX Vpp, trip flags, link stats |
| `CAL` | head ↔ box | CAL-injection results, element calibration table id |
| `CONTROL` | app → box → head | range, gain/TVG, fan mode (thin/thick), TX Vpp/auto, recording, frame rate |
| `ACK` / `ERROR` | both | command result with code |
| `RAW_CHUNK` | head → box | MIMO raw-capture window: 32 B header + n_words×4 B data |
| `RESEND_REQ` | box → head | u16 chunk_idx — window stays resident in SDRAM |

### `RAW_CHUNK` (0x0009) wire layout (little-endian, implemented by `fpga/fls_fpga/mimo/capture_seq.py` + `tools/protocol/fls1_chunks.py`)

Header, 8 × u32: `chunk_idx | chunk_count<<16`, `word_offset`,
`n_words | gain_hi<<16 | overflow<<17 | sensor_valid<<18 | hv_valid<<19 | hv_present<<20 | hv_ready<<21`,
`ping_seq`, `fs_hz`, `temp_raw | hv_raw<<16`, `n_samples`, `settings_id`.
`hv_raw` bit0/bit1 = raw HV_MON_P/N line levels: **LOW = powered comparator
proves that rail in-window** (requires the U_MON input-swap board wiring,
see `docs/fpga-i9-bringup.md`); HIGH = rail absent OR monitor unplugged,
unpowered, or wire broken. `hv_ready` = both lines LOW (both rails proven
up; TX is inhibited otherwise). `hv_present` is a fail-safe warning held
asserted — a passive open-collector flag can never prove "HV absent".
`hv_valid`=0 means the monitor is unwired — treat HV as present.

Data: dense 12-bit packing. One 64-channel sample = 768 bits = 24 u32 words (96 B);
lane i occupies bits [12i, 12i+12) of the sample's little-endian bitstream
(word w holds bits [32w, 32w+32)). Chunks are word-aligned, not sample-aligned —
decode only the concatenated window. Chunks = ⌈n_samples×24/256⌉, last short.
Capacity is capped at the 2M-word SDRAM: overflow is flagged, addresses never wrap.

## Rules

- Versioned: additive fields only within a major version; readers ignore trailing bytes they do not know.
- Every frame carries the settings id and calibration id needed to replay it exactly.
- Loss tolerant: missing slices are shown as gaps, never stale data; controls are idempotent with sequence ids.
- Tests: malformed headers, truncated/oversized payloads, version mismatch, reordering and loss (AGENTS.md rules).
