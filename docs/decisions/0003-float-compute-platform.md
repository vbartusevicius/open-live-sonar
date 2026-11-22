# 0003. Float compute platform: iCE40UP5K + ESP32-S3 module

- Status: Proposed (Float only; the stake head's digital side is in 0015)
- Date: 2026-11-15
- Gate: G1

## Context

With 0010 the puck only has to time the TX, generate a coherent LO, clock and read 4–8 ADS131M08s in lockstep
(≈ 3.8 MB/s for 16 ch), add IMU/temperature metadata, and stream over Wi-Fi. The heavy DSP runs on the phone.
ADR-0008 requires buying the hardest layouts as modules and using open, scriptable toolchains.

## Decision

- **Lattice iCE40UP5K** (QFN-48, a few mW to tens of mW, open toolchain Yosys/nextpnr-ice40, scriptable in CI):
  TX burst and LO generation, ADC clock/sync, SPI/DRDY aggregation, timestamps, a FIFO to the MCU over QSPI.
- **ESP32-S3 module with PSRAM and a u.FL antenna** (pre-certified RF module, buffer for frames, Wi-Fi AP + WebSocket
  server, OTA, battery/charger management, sensor I²C, fallback beamforming).
- Sensors: 6-axis IMU + magnetometer, water temperature at the window, fuel gauge (no GNSS, ADR-0012),
  leak/humidity.

## Consequences

- Lessons F3 (ESP32 too weak) applies to the Pro head, not here. The Float is designed around a low-rate front end
  so that a module MCU suffices.
- If ADC aggregation at 32 ch exceeds the iCE40UP5K's resources or SPI timing, step up to an ECP5-12/25 (still an
  open toolchain).
- Satisfies ADR-0008 §1 ("buy the hardest layouts"): RF and the CPU come as a pre-certified module, and there is
  no BGA or DDR on our boards. The 16-ch AFE tile is low-speed, which suits automated layout.
