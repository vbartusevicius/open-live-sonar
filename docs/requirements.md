# Requirements

Status: **draft v0.6 (2026-12-26)**. The primary product is the **`4×64` wideband FDM-MIMO Stake head** (ADR-0039/0040).
The older modular `32 → 128` PZT design is the fallback; rows written for it remain fallback requirements unless a row
is architecture-independent. The castable **Float** is secondary (§9). Owner context: Neris river (≈ 90–100 m wide, mostly 0.75–2 m deep, 0.6–1.9 m/s,
stony), salmon, asp and barbel; lakes; occasional boat and ice (vendace at 50–100 m); Android phone/tablet;
≈ €1,000 budget; personal use; position from the phone (ADR-0012).

Priorities: **P0** first measurement-capable `4×64` MIMO prototype and Gate-G1 data, **P1** v1 productization after
measured data, **P2** fallback scale-up / Float / analytics. Verification: T = river/lake/tank test, B = bench, S = simulation, R = replay, I = inspection.
A requirement is done only when it passes on real hardware or real recorded data (T/B/R), never on S alone.

## 1. Product definition

**Primary MIMO Stake head**: a sealed sonar head on a stake, pole, or boat clamp using the ADR-0039 `64×1` PVDF receive
array and four corner-symmetric PZT-4 transmitters. Simultaneous `400–795 kHz` FDM CHIRPs form a wide virtual aperture;
the in-head ECP5 reduces data and streams complex baseband toward the phone. The legacy fallback is the 1-D ~500 kHz
array of 32-channel modules described in older rows.

## 2. Imaging

| ID | P | Requirement | Acceptance | V |
| --- | --- | --- | --- | --- |
| IMG-1 | P0 | Live 90° fan from every ping, no grating lobes in the shown sector | sphere visible at ±42° | T |
| IMG-2 | P0 | Frame rate / latency | ≥ 12 fps at 40 m range; ping → pixel ≤ 200 ms | B/T |
| IMG-3 | P0 | Angular resolution (broadside, −3 dB) | 32 ch ≤ 3.2° (P0); 64 ch ≤ 1.6° (P1); 128 ch ≤ 0.8° (P2); edge ≤ 1.5 × broadside | T (sphere) |
| IMG-4 | P0 | Range resolution | ≤ 6 cm | T |
| IMG-5 | P0 | **Perspective range in shallow river** (thin fan, levelled) | sphere detected at ≥ 15 m in 1.5 m deep water (goal 25 m); measured range vs depth reported | T |
| IMG-6 | P0 | Switchable fan thickness (ADR-0014) | thin ≤ 4°, thick 8–12° vertical, measured | T |
| IMG-7 | P0 | Speed of sound from the head water-temperature sensor | ± 0.5 °C | B |
| IMG-8 | P0 | Gain/TVG, palettes, range, near-field dynamic focus | targets from ≤ 0.5 m | T |
| IMG-9 | P1 | Forward and Down modes (vertical fan), auto-detected from the head IMU | correct mode within 1 s of rotating | T |
| IMG-10 | P1 | Boat motion stabilisation (roll/pitch per frame) and auto thin→thick when motion exceeds the thin beam | stable image at ±5° roll | T |
| IMG-11 | P1 | Clutter: surface, bottom and boulder suppression, persistence | operator A/B review on recorded Neris sets | R |
| IMG-12 | P1 | Interference rejection (ping jitter) vs other sonars | ≥ 15 dB vs a foreign periodic pinger | B/T |
| IMG-13 | P1 | Deep vendace beam accessory (200 kHz) on the ice/boat pole | bottom + jig at 100 m, 4 °C fresh | T |
| IMG-14 | P2 | 128 channels (0.68°, fish shapes at 20 m) | | T |
| MOD-1 | P0 | Modular electronics: 32-ch modules plug into 4 slots; FPGA, clocks, power, link and dry box sized for 128 on the first build | a second module adds 32 ch with no change to `dsp/`, gateware build or dry-box firmware | B |
| MOD-2 | P0 | Module count and geometry read from `spec/` + head EEPROM; calibration re-run after every change | | B |
| MOD-3 | P1 | Multi-segment acoustic front: joint pitch error ≤ ±0.1 mm, coplanarity ≤ ±0.1 mm | measured on the jig | I/T |

## 3. Targets and analytics

| ID | P | Requirement | Acceptance | V |
| --- | --- | --- | --- | --- |
| TRK-1 | P1 | Target detection (CFAR) with range/bearing; boulder (static) vs fish (moving) separation | ≤ 1 false moving target/frame on recorded Neris data | R |
| TRK-2 | P1 | Multi-target tracking; lure track | continuity ≥ 3 s | R/T |
| TRK-3 | P2 | Strike/follow events, size range, species hints (salmon/asp/barbel by size + behaviour), never a single "certain" label | labelled replay set | R |

## 4. Recording and data

| ID | P | Requirement | Acceptance | V |
| --- | --- | --- | --- | --- |
| DAT-1 | P0 | Dry box records beam frames + metadata (time, settings, IMU, temperature, phone GPS + heading) to microSD; raw I/Q (15–59 GB/h) captured to a development laptop over Gigabit | lossless replay | R |
| DAT-2 | P0 | Open, versioned file format and stream protocol (I/Q and beam frames); Python reader | round trip | I |
| DAT-3 | P0 | `dsp/` is the reference: FPGA beamformer matches it within stated tolerance on golden vectors; post-processing is the same code in the app (WASM) and replay (desktop) | identical images | R |

## 5. Display (ADR-0011)

| ID | P | Requirement | Acceptance | V |
| --- | --- | --- | --- | --- |
| UI-1 | P0 | Android app (phone/tablet; 8–11″ tablet recommended), desktop browser for replay/sim | 30 fps render | B |
| UI-2 | P0 | **Level and heading indicator** from the head IMU, with tilt guidance (target layer: bottom/mid/surface) | reads ±0.1°, updates ≥ 10 Hz | B |
| UI-3 | P0 | Sunlight-usable, wet-finger friendly, offline, no account | field review | T |
| UI-4 | P1 | Map with angler/boat position and fan direction (phone GPS + head compass) | | T |

## 6. Electrical and link (ADR-0015)

| ID | P | Requirement | Acceptance | V |
| --- | --- | --- | --- | --- |
| PWR-1 | P0 | Head runs from a bought 12.8 V LiFePO4 pack with BMS through the 12 V connector (10–16 V, reverse-polarity protected), 3 A fuse at the pack (rev. 2026-12-31, ADR-0042; before: USB-C PD power bank) | full function at 10 V, 12.8 V and 16 V | B |
| PWR-2 | P0 | Runtime | ≥ 12 h on the bought pack (goal 20 h); capacity to be chosen (rev. 2026-12-31, ADR-0042; before: 74 Wh power bank at 32 ch) | B |
| PWR-3 | P0 | TX inhibit out of water and on over-temperature | inhibit within 1 ping | B |
| PWR-4 | P0 | Head power ≤ 2 W at 32 ch, ≤ 3 W at 128 ch | measured | B |
| LNK-1 | P0 | Potted fixed shielded Cat6 head → dry box, 5–10 m: beam frames on 100BASE-TX, power on a separate two-core cable (rev. 2026-12-31, ADR-0042); Gigabit raw I/Q to a laptop for development; no connector in water | error-free 1 h at the 128-ch beam rate (83 Mbit/s) | B/T |
| LNK-2 | P0 | Dry box → app Wi-Fi 6 (2.4 GHz, ESP32-C6), 1–10 m, decimated + compressed beam frames | ≥ 15 fps, no dropped frames at 10 m | B |

## 7. Mechanical and environment

| ID | P | Requirement | Acceptance | V |
| --- | --- | --- | --- | --- |
| MEC-1 | P0 | Head IP68 ≥ 5 m (revised from 2 m, owner 2026-11-15, ADR-0029) for 24 h after 20 thermal cycles −10…+40 °C; survives knocks from stones and ice | | T |
| MEC-2 | P0 | Stake/monopod (≥ 1.8 m, pushable into a stony/gravel bed) and bank-reach pole; clamp with rotation, tilt and a fine tilt screw (≤ 0.2° steps); holds level within ±0.5° in 1 m/s current | measured drift over 10 min | T |
| MEC-3 | P0 | Head hydrodynamics: low drag and no vortex vibration ("strumming") in 1.5 m/s current | IMU vibration ≤ 0.2° RMS | T |
| MEC-4 | P1 | Boat mount: gunwale/transom/trolling-motor shaft clamp 25–38 mm, same head | | I |
| MEC-5 | P1 | Ice pole/rotator mount for a ≥ 150 mm hole | | I |
| MEC-6 | P0 | Water −2…+30 °C, air −20…+40 °C | | T |

## 8. Software lifecycle

| ID | P | Requirement | Acceptance | V |
| --- | --- | --- | --- | --- |
| SW-1 | P0 | Updates of dry-box firmware, FPGA bitstream and app from the app; rollback; no general-purpose OS anywhere | power loss mid-update recovers | B |
| SW-2 | P0 | Boot self-test: per-channel noise floor, element continuity, calibration present | detects a disconnected element | B |
| SW-3 | P0 | Per-unit channel/row calibration from a scripted tank procedure | | B |

## 9. Secondary product: Float (castable, P2)

The castable Float (ADR-0009/0010/0003/0012) keeps its own requirements: ≤ 150 g, Ø ≤ 80 mm, floats and tows
stably, ≥ 3 h internal battery, sealed Qi charging, Wi-Fi ≥ 50 m to the phone, 16 → 32 ch down-looking ±20° fan,
200 kHz deep beam. They are detailed again when the Float work starts. It reuses the front-end circuit, `dsp/`, app and
protocol.

## 10. Explicit non-goals (v1)

- Trolling-motor steering integration, NMEA 2000, chartplotters.
- Salt/brackish water, iOS (P2), dedicated display hardware, selling units.
- Seeing the far bank of a 90 m, 1–2 m deep river (physically limited, `docs/feasibility.md` §8).
