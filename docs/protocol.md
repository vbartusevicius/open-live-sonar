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

## Rules

- Versioned: additive fields only within a major version; readers ignore trailing bytes they do not know.
- Every frame carries the settings id and calibration id needed to replay it exactly.
- Loss tolerant: missing slices are shown as gaps, never stale data; controls are idempotent with sequence ids.
- Tests: malformed headers, truncated/oversized payloads, version mismatch, reordering and loss (AGENTS.md rules).
