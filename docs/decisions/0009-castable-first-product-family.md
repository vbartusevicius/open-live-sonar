# 0009. Product family: Stake head primary, castable Float puck secondary

- Status: Accepted (consolidated from 0001, 0009, 0013)
- Date: 2026-11-21
- Gate: G1

## Context

Owner use case (`docs/risks.md`, `docs/feasibility.md`): wading and bank-pole fishing on the **Neris river**
(≈ 90–100 m wide, mostly 0.75–2 m deep, 0.6–1.9 m/s stony current) and lakes, plus occasional boat and winter ice
sessions. Total budget ≈ €1,000, personal use, Android phone/tablet display.

Every commercial castable (Deeper CHIRP+ 4, Garmin STRIKER Cast) is a single-beam echosounder with zero angular
resolution, while commercial phased-array heads (Garmin LiveScope, Humminbird MEGA Live) use ~20° boat-oriented
elevation beams that hit the surface and riverbed within ~3–4 m in 1.2 m river water.

## Decision

Build one shared narrowband I/Q electronics + `dsp/` architecture across two heads in priority order:

| Head | Role | Array & Frequency | Compute & Link | Priority |
| --- | --- | --- | --- | --- |
| **Stake head** | **Primary:** stationary river-bed stake, bank-reach pole, or boat clamp | Modular **32 → 64 → 128 ch**, **1 fixed 50 mm row**, **512 kHz**, **1.49 mm pitch (120° fan, ~2.8° thin beam)** + separate PZT-4 TX strip (ADR-0034/0035) | Head `LFE5U-45F` FPGA (`Colorlight i9 v7.2` + `64 MB` HyperRAM) → potted Cat6 (`1000BASE-T` + `12–24 V` passive PoE) → `Wi-Fi 6` pocket pod → Android app (ADR-0036) | **P0 / P1** |
| **Float** | **Secondary:** castable puck on fishing line or ice hole | **16 → 32 ch**, ~512 kHz, 1.97 mm pitch (±30° down-looking fan) | `iCE40UP5K + ESP32-S3`, internal Li-ion + Qi charging, raw I/Q over Wi-Fi to phone WASM beamformer (ADR-0003/0010) | **P2** |

Modes on the Stake head follow physical orientation in the pole clamp (measured by onboard IMU + magnetometer):
- **Perspective** (array horizontal, looking across the shallow river): ~2.8° vertical slab reaches 15–40 m in 1.5 m water.
- **Forward / Down** (array rotated 90° vertical in the clamp): vertical sector for pools, lakes, and ice holes.

## Consequences

- ~512 kHz balances compact element pitch (`1.49 mm` fits SMD spring pins) against cold-water absorption (`0.10 dB/m` at
  4 °C vs `0.35 dB/m` at 1 MHz).
- Both heads share the exact `OPA2836` → Tayloe I/Q → `ADS131M08` receive circuit, `dsp/` C++20/WASM core, and app UI.
