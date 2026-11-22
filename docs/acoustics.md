# Acoustics and system budgets

All tables are output of `python3 tools/acoustics/array_budget.py` (run 2026-11-15). Change inputs there, re-run,
paste here. These are first-order, far-field, unshaded-line-array approximations. They size the design. They are
**not** a substitute for a beam-pattern simulation (Field II / k-Wave class) or tank measurements.

Scope: §1–7 size a 1 MHz direct-sampling LiveScope-class head (background). §10 sizes the castable **Float**
(secondary). §11 sizes the **Stake head**, the primary product (ADR-0013). The relations in §1 apply to both.

Symbols: f frequency, c sound speed (1480 m/s fresh ~15 °C; *must* come from measured water temperature at
runtime), λ = c/f, L aperture length, d element pitch, N element count, R range.

## 1. Core relations

| Quantity | Relation | Consequence |
| --- | --- | --- |
| Angular resolution (−3 dB) | θ ≈ 0.886 λ/L (uniform), ≈ 1.44 λ/L (Hann taper) | resolution is set by **aperture in wavelengths**, not by "CHIRP" |
| Cross-range resolution | Δx ≈ θ · R | degrades linearly with range |
| Grating-lobe-free pitch | d ≤ λ / (1 + sin θ_max) | ±67.5° (135° fan) needs d ≤ 0.52 λ, so **N = L/d grows with f** |
| Range resolution | Δr ≈ c / (2B) | 100 kHz bandwidth → 7.4 mm; CHIRP/coded pulses give this *and* energy |
| Far field (Fraunhofer) | R_ff ≈ L²/λ | 100 mm at 1 MHz → 6.8 m: **most fishing happens in the near field**, so dynamic receive focusing is mandatory; plain FFT beamforming is not enough close in |
| Elevation (fan thickness) | h ≈ 0.886 λ / θ_el | 20° → 3.8 mm tall elements at 1 MHz, 6.8 mm at 550 kHz |
| Max ping rate | PRF ≤ c / (2R) | 30 m → 24.7/s; 60 m → 12.3/s; 150 m → 4.9/s (one ping in flight) |
| Two-way loss | TL₂ = 40 log R + 2αR | spreading + absorption |
| Sonar equation (active, noise-limited) | SNR = SL − TL₂ + TS − (NL − DI) + PG | budget per frequency in §5 |

## 2. Array sizing: 100 mm aperture, 135° fan

| f kHz | λ mm | max pitch mm | elements | θ-3dB uniform ° | θ-3dB Hann ° | cross-range @30 m cm | far field L²/λ m |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 265 | 5.58 | 2.90 | 35 | 2.84 | 4.61 | 148 | 1.8 |
| 455 | 3.25 | 1.69 | 60 | 1.65 | 2.68 | 86 | 3.1 |
| 550 | 2.69 | 1.40 | 72 | 1.37 | 2.22 | 72 | 3.7 |
| 800 | 1.85 | 0.96 | 104 | 0.94 | 1.53 | 49 | 5.4 |
| 1000 | 1.48 | 0.77 | 130 | 0.75 | 1.22 | 39 | 6.8 |
| 1100 | 1.35 | 0.70 | 143 | 0.68 | 1.11 | 36 | 7.4 |

## 3. Channel count vs resolution (pitch fixed at λ/1.92)

Resolution depends only on N when the pitch is set by the steering limit, at any frequency:

| elements | θ-3dB uniform ° | cross-range @30 m cm | aperture @550 kHz mm | aperture @1 MHz mm |
| ---: | ---: | ---: | ---: | ---: |
| 16 | 6.10 | 320 | 22 | 12 |
| 32 | 3.05 | 160 | 45 | 25 |
| 64 | 1.53 | 80 | 90 | 49 |
| 96 | 1.02 | 53 | 134 | 74 |
| 128 | 0.76 | 40 | 179 | 98 |

**Channel count is the cost driver** (AFE, ADC, FPGA I/O, power, cable/flex count). 128 is the competitive target,
64 the first credible product, 16–32 the bench prototype. A narrower sector (e.g. ±45°) allows d ≤ 0.586 λ, about
12 % fewer channels for the same aperture. Sparse/non-uniform arrays trade sidelobes for channels: an advanced
option, not for v1.

## 4. What the market numbers imply (estimate, not a teardown)

Treating published "target separation @ 100 ft" as the −3 dB width:

| product | f kHz | sep cm | implied aperture mm | housing length mm | elements @ λ/1.92 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| Garmin LVS34 (LiveScope Plus) | 1100 | 35.6 | 102 | 162 | 146 |
| Garmin LVS34 @ low end | 530 | 35.6 | 212 | 162 | 146 |
| Garmin LVS62 (LiveScope XR) | 550 | 55.9 | 130 | 208 | 93 |
| Garmin LVS62 @ low end | 265 | 55.9 | 270 | 208 | 93 |

The 14″ spec is only physically consistent with the top of the band (the 530 kHz aperture would not fit the
housing). So LiveScope Plus is plausibly ~128–146 elements at ~1 MHz, and XR is ~90 elements (or a larger pitch with
a reduced sector) at ~550 kHz.

## 5. Absorption and two-way loss

| f kHz | α fresh 15 °C dB/m | α fresh 4 °C dB/m | α Baltic 7 PSU 10 °C dB/m | α sea 35 PSU dB/m | 2-way 30 m fresh dB | 2-way 60 m fresh dB | 2-way 150 m fresh dB | 2-way 60 m sea dB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 265 | 0.018 | 0.028 | 0.031 | 0.079 | 60 | 73 | 93 | 81 |
| 455 | 0.054 | 0.084 | 0.074 | 0.120 | 62 | 78 | 103 | 85 |
| 550 | 0.078 | 0.122 | 0.104 | 0.145 | 64 | 81 | 111 | 89 |
| 800 | 0.166 | 0.258 | 0.209 | 0.234 | 69 | 91 | 137 | 99 |
| 1000 | 0.260 | 0.404 | 0.321 | 0.328 | 75 | 102 | 165 | 110 |
| 1100 | 0.314 | 0.488 | 0.386 | 0.383 | 78 | 109 | 181 | 117 |

Readings:

- At 1 MHz the 30 → 60 m step costs **27 dB**; at 550 kHz it costs 17 dB. That is why the long-range product drops
  the frequency.
- **Cold fresh water absorbs ~55 % more than 15 °C water** at these frequencies. Ice fishing and spring/autumn
  lakes reduce range at high frequency. Design range at 4 °C, not at 15 °C.
- Brackish (Baltic) water sits between fresh and sea.
- Spreading dominates near the boat; absorption dominates the far field at ≥ 800 kHz.

### Fish target strength (orientation only)

Swim-bladder fish TS is roughly `20 log10(L_cm) − 72 dB` (classic 38 kHz length regressions; values at 0.5–1 MHz
differ, are aspect-dependent and must be measured). A 30 cm perch ≈ −42 dB; a 5 cm baitfish ≈ −58 dB. A 38.1 mm
tungsten-carbide calibration sphere has a well-tabulated TS and is the standard **known target** for the tank and
lake tests (`docs/roadmap.md`).

## 6. Frequency plan for the Pro head (ADR-0001, superseded for the Float by ADR-0009)

| Option | Use | Elements for ~1° class | Comment |
| --- | --- | --- | --- |
| **A. ~800 kHz–1 MHz single band, 64 → 128 elements** | 0–45 m lakes, structure, lure tracking | 64 (1.5°) → 128 (0.76°) | Competes with LiveScope Plus / MEGA Live 2 detail; 49–98 mm aperture keeps the head small |
| B. ~450–550 kHz, 64–96 elements | 30–100 m, Baltic/coastal, cold water | 64–96 | Larger head (90–134 mm), XR-class range |
| C. Dual-band broadband array (e.g. 450–1000 kHz 1-3 composite, pitch for the top) | both | 128 at λ/2 of 1 MHz | Only if the transducer vendor can deliver the bandwidth; low end then has a *smaller* aperture in wavelengths |

Pro-head default (deferred): **Option A, centre ~800–900 kHz, 64 elements** (1.5°, 49–60 mm aperture), so that the same
electronics scale to 128 by adding AFE boards. Re-decide after phase-1 tank data.

## 7. Data and compute budget (128 ch reference, 30 m, 25 pings/s)

| stage | rate |
| ---: | ---: |
| ADC raw (128 ch × 5 MSPS × 14 bit) | 9.0 Gbit/s |
| after DDC to complex baseband (400 kHz band) | 2.46 Gbit/s |
| after range decimation to 2,048 image bins | 207 Mbit/s |
| delay-and-sum beamforming, 256 beams × 2,048 bins | 1.66 G complex MAC/s |
| 8-bit beamformed image to display | 103 Mbit/s uncompressed (≪ with log-compression + deflate/zstd) |

Consequences:

- **Digitise and down-convert in the head.** No analog element signals over a 6–8 m cable.
- **DDC + matched filter in FPGA fabric** (the 9 Gbit/s stage). Beamforming fits a mid-size FPGA (Zynq-7020: 220
  DSP48; UltraScale+ ZU2/ZU3 more) or the SoC's GPU/NEON after decimation.
- **The link to the display carries images, not raw data.** A raw-baseband capture mode (≈ 200 Mbit/s, short
  bursts to local storage) is a development feature.
- Wi-Fi to a phone/tablet is sufficient for compressed images (5–20 Mbit/s); wired Ethernet is the primary path.

## 8. Waveforms

- Short CW bursts for near range (≤ 3 m), where the blanking time of a long CHIRP would hide targets.
- LFM CHIRP / coded pulses (time-bandwidth product 10–50) for range and SNR, with pulse compression in the FPGA.
- **Per-ping random jitter + selectable orthogonal codes** to reject other live sonars on the lake (market gap,
  `competitive-analysis.md` §5).
- Transmit: one wide fan per ping (all elements with a defocusing delay law, or a dedicated wide TX element), so a
  single ping fills the 135° sector. Optional plane-wave compounding (2–5 steered pings per frame) trades frame rate
  for sidelobe/SNR. A trade study is due in phase 1.

## 9. Measurements we must make (no estimate survives contact with water)

1. Element electrical impedance in air and water (NanoVNA from 50 kHz upward is enough for 0.3–1.2 MHz).
2. Pulse-echo bandwidth and sensitivity per element (flat steel plate / water surface reflection).
3. Element-to-element crosstalk (drive one, listen on neighbours).
4. Beam pattern of a single element and of the array (rotating fixture in a tank, or a sphere on a line).
5. AFE input-referred noise with the transducer attached (nV/√Hz) vs ambient lake noise.
6. Two-way SNR on a 38.1 mm WC sphere at 5/10/20/30 m in a lake.
7. Absorption sanity check: SNR vs range at two frequencies.
8. Out-of-water signature: ring-down / impedance change, used for automatic TX inhibit.

## 10. Float (castable) budgets

Inputs: ±30° formed sector (±20° displayed, ±10° for roll stabilisation), λ/(1 + sin 30°) pitch, I/Q baseband at
32 kSPS (ADR-0010). Position comes from the phone (ADR-0012), so there is no GNSS in the power budget. All tables
are from `tools/acoustics/array_budget.py`. What they mean in plain terms: `docs/feasibility.md`.

### Float array, ±30° sector

| f kHz | elements | pitch mm | aperture mm | θ-3dB ° | cross-range @5 m cm | cross-range @10 m cm | resolvable beams |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 455 | 8 | 2.17 | 17 | 9.52 | 83 | 166 | 6 |
| 455 | 16 | 2.17 | 35 | 4.76 | 42 | 83 | 13 |
| 455 | 24 | 2.17 | 52 | 3.17 | 28 | 55 | 19 |
| 455 | 32 | 2.17 | 69 | 2.38 | 21 | 42 | 25 |
| 500 | 8 | 1.97 | 16 | 9.52 | 83 | 166 | 6 |
| 500 | 16 | 1.97 | 32 | 4.76 | 42 | 83 | 13 |
| 500 | 24 | 1.97 | 47 | 3.17 | 28 | 55 | 19 |
| 500 | 32 | 1.97 | 63 | 2.38 | 21 | 42 | 25 |
| 800 | 8 | 1.23 | 10 | 9.52 | 83 | 166 | 6 |
| 800 | 16 | 1.23 | 20 | 4.76 | 42 | 83 | 13 |
| 800 | 24 | 1.23 | 30 | 3.17 | 28 | 55 | 19 |
| 800 | 32 | 1.23 | 39 | 2.38 | 21 | 42 | 25 |

### Bottom swath across the drag direction (±20° displayed after stabilisation)

| depth m | swath m |
| ---: | ---: |
| 5 | 3.6 |
| 10 | 7.3 |
| 20 | 14.6 |

### Deep (vendace, under ice) single-beam channel, fresh 4 °C

| f kHz | disc Ø mm | beam -3 dB ° | α dB/m | 2-way 50 m dB | 2-way 100 m dB |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 60 | 14 | 0.004 | 68 | 81 |
| 200 | 25 | 17 | 0.016 | 70 | 83 |
| 200 | 30 | 14 | 0.016 | 70 | 83 |
| 240 | 25 | 14 | 0.023 | 70 | 85 |
| 500 | 32 | 5 | 0.101 | 78 | 100 |

### Raw I/Q stream puck → phone (32 kSPS complex, 16-bit I and Q, no compression)

| elements | range m | pings/s | samples/ping | Mbit/s |
| ---: | ---: | ---: | ---: | ---: |
| 16 | 10 | 20 | 432 | 4.4 |
| 16 | 20 | 15 | 865 | 6.6 |
| 16 | 30 | 10 | 1297 | 6.6 |
| 32 | 10 | 20 | 432 | 8.9 |
| 32 | 20 | 15 | 865 | 13.3 |
| 32 | 30 | 10 | 1297 | 13.3 |

Complex bandwidth with the ADS131M08 sinc3 filter at 32 kSPS ≈ 2 × 0.262 × 32 kHz ≈ 16.8 kHz → range resolution ≈ 4.4 cm

### Float power budget (est.)

| load | mW |
| ---: | ---: |
| 16 × LNA + mixer + filter (≈ 1.5 mA @ 3.3 V each) | 79 |
| 4 × ADS131M08 (6 mW each) | 24 |
| iCE40UP5K (TX timing, LO, ADC aggregation) | 20 |
| TX: 100 Vpp burst, 20 cycles, 15 pings/s incl. boost losses | 100 |
| ESP32-S3, Wi-Fi AP streaming ~5 Mbit/s (average) | 450 |
| IMU + magnetometer + temperature | 10 |
| Deep channel (when active) | 50 |
| Regulator losses (~12 %) | 88 |
| **total (16 ch)** | **821** |

### Battery runtime (80 % usable not applied; cold reduces capacity further)

| cell | Wh | mass g | h @ estimate | h @ estimate × 1.6 (margin) |
| ---: | ---: | ---: | ---: | ---: |
| LiPo 1S 2000 mAh | 7.4 | 38 | 9.0 | 5.6 |
| Li-ion 18650 3500 mAh | 12.6 | 47 | 15.3 | 9.6 |
| LiPo 1S 3000 mAh | 11.1 | 55 | 13.5 | 8.4 |

### Castable ceiling (±30° sector unless noted; 3 h × 1.6 margin battery; est.)

| config | elements | aperture mm | θ-3dB ° | cross-range @10 m cm | 2-way 30 m 4 °C dB | raw I/Q Mbit/s @20 m 15 fps | beamforming | power W | battery g | puck mass g |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Float v1 | 16 | 32 | 4.8 | 83 | 65 | 7 | phone | 0.77 | 15 | 108 |
| Float 32 | 32 | 63 | 2.4 | 42 | 65 | 13 | puck | 1.55 | 30 | 131 |
| Float 32 @ 900 kHz | 32 | 35 | 2.4 | 42 | 79 | 13 | puck | 1.55 | 30 | 131 |
| Float 64 @ 900 kHz | 64 | 70 | 1.2 | 21 | 79 | 27 | puck | 1.78 | 34 | 151 |
| Float 90 @ 1 MHz | 90 | 89 | 0.8 | 15 | 83 | 37 | puck | 1.97 | 38 | 163 |
| LiveScope-class puck | 128 | 98 | 0.76 | 13 | 83 | > 100 | puck | 10.0 | 192 | ≈ 442 |

Readings:

- **16 elements already give ~13 resolvable beams** across the fan. A Deeper has one beam with no position inside
  its 7–47° cone.
- Frequency does not change angular resolution at fixed N. It changes the aperture size and the absorption.
- **Vendace at 100 m needs the separate low-frequency beam**: 83 dB two-way at 200 kHz vs 100 dB at 500 kHz (4 °C).
- Per-channel power of the narrowband I/Q chain is ~6 mW, against ~25 mW for a medical direct-sampling AFE. That
  is why a 64-channel castable is plausible on power (≈ 1.8 W), while a LiveScope-class puck is not (≈ 10 W,
  ≈ 440 g).
- Above ~8 Mbit/s (assumed reliable float-to-shore Wi-Fi, to be measured) the puck must beamform on board, which
  adds an ECP5-class FPGA (≈ 0.6 W, est.).
- Estimated draw for v1 is ≈ 0.82 W, dominated by Wi-Fi.

## 11. Stake head: horizontal look in shallow water

Model and interpretation: `docs/feasibility.md` §8. The stake head uses the same per-channel chain as the Float
(§10 power and data rates scale with N), a 135° sector (λ/1.92 pitch) and a 3-row switchable elevation aperture
(ADR-0014).

### Clear horizontal range (m) vs depth and vertical beam (head at mid-depth, level)

| depth m | 20° (LiveScope) | 10° | 5° | 3° | 2° |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1.0 | 3 | 6 | 11 | 19 | 29 |
| 1.5 | 4 | 9 | 17 | 29 | 43 |
| 2.0 | 6 | 11 | 23 | 38 | 57 |
| 3.0 | 9 | 17 | 34 | 57 | 86 |
| 4.0 | 11 | 23 | 46 | 76 | 115 |

### Element height for the vertical beam, and slab thickness it sees at 10 m

| vertical beam ° | height @500 kHz mm | height @800 kHz mm | height @1 MHz mm | slab @10 m cm |
| ---: | ---: | ---: | ---: | ---: |
| 20 | 8 | 5 | 4 | 353 |
| 10 | 15 | 9 | 8 | 175 |
| 5 | 30 | 19 | 15 | 87 |
| 3 | 50 | 31 | 25 | 52 |
| 2 | 75 | 47 | 38 | 35 |

### 135° fan (±67.5°): channels vs sharpness

| elements | f kHz | array length mm | θ-3dB ° | separation @10 m cm | separation @20 m cm |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | 500 | 25 | 6.1 | 107 | 213 |
| 16 | 800 | 15 | 6.1 | 107 | 213 |
| 32 | 500 | 49 | 3.1 | 53 | 107 |
| 32 | 800 | 31 | 3.1 | 53 | 107 |
| 64 | 500 | 98 | 1.5 | 27 | 53 |
| 64 | 800 | 62 | 1.5 | 27 | 53 |
| 128 | 500 | 197 | 0.8 | 13 | 27 |
| 128 | 800 | 123 | 0.8 | 13 | 27 |

## 12. Stake head: 90° vs 135°, and what scales with channel count

Decision and interpretation: ADR-0016, `docs/modular-design.md`. "θ at sector edge" = broadside θ / cos(edge angle).

### 90° vs 135° at 500 kHz: broadside and edge-of-sector sharpness

| sector | elements | pitch mm | array mm | θ broadside ° | θ at sector edge ° | separation @20 m cm (broadside) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ±45° (90°) | 32 | 1.73 | 55 | 2.71 | 3.83 | 95 |
| ±45° (90°) | 64 | 1.73 | 111 | 1.35 | 1.91 | 47 |
| ±45° (90°) | 96 | 1.73 | 166 | 0.90 | 1.28 | 32 |
| ±45° (90°) | 128 | 1.73 | 222 | 0.68 | 0.96 | 24 |
| ±67.5° (135°) | 32 | 1.54 | 49 | 3.05 | 7.98 | 107 |
| ±67.5° (135°) | 64 | 1.54 | 98 | 1.53 | 3.99 | 53 |
| ±67.5° (135°) | 96 | 1.54 | 148 | 1.02 | 2.66 | 36 |
| ±67.5° (135°) | 128 | 1.54 | 197 | 0.76 | 1.99 | 27 |

### What scales with channel count (90°, 40 m range, 15 fps; est.)

| elements | ADS131M08 (I+Q) | raw I/Q Mbit/s | raw recording GB/h | beams formed | delay-and-sum G complex MAC/s | Fresnel-FFT M complex MAC/s | 8-bit beam frames Mbit/s | head power W |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 32 | 8 | 33 | 15 | 50 | 0.08 | 12 | 21 | 1.6 |
| 64 | 16 | 66 | 29 | 100 | 0.33 | 27 | 42 | 1.9 |
| 96 | 24 | 98 | 44 | 150 | 0.75 | 58 | 62 | 2.1 |
| 128 | 32 | 131 | 59 | 200 | 1.33 | 60 | 83 | 2.3 |

## 13. Receive materials: PVDF on PCB and FR4 as a matching layer

Decision and interpretation: ADR-0019. Values: TE Connectivity PVDF datasheet (|g33| = 0.33 V·m/N, εr ≈ 12); FR4
density 1.85 g/cm³, longitudinal velocity 3,000–3,600 m/s depending on the laminate (to be measured).

### PVDF receive element on a PCB pad (1.5 × 17 mm per row; below resonance)

| film µm | sensitivity µV/Pa | dB re 1 V/µPa | C per row pF | C 3 rows pF | |Z| per row @500 kHz kΩ |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 28 | 9 | -221 | 97 | 290 | 3.3 |
| 52 | 17 | -215 | 52 | 156 | 6.1 |
| 110 | 36 | -209 | 25 | 74 | 12.9 |
| 220 (2 layers) | 73 | -203 | 12 | 37 | 25.8 |

### FR4 as a λ/4 matching layer at 500 kHz (ideal Z: 7.0 MRayl narrowband, 4.2 MRayl broadband)

| FR4 longitudinal velocity m/s (laminate-dependent) | Z MRayl (ρ = 1.85 g/cm³) | λ/4 thickness mm |
| ---: | ---: | ---: |
| 3000 | 5.5 | 1.50 |
| 3300 | 6.1 | 1.65 |
| 3600 | 6.7 | 1.80 |

## 14. Why ~500 kHz and not 1,100 kHz (stake head, 128 ch, 90°)

### 128 ch, 90°: 500 vs 800 vs 1,100 kHz

| f kHz | pitch mm | array mm | θ broadside ° | element height for 3° mm | near field L²/λ m | α 4 °C dB/m | 2-way 20 m 4 °C dB | 2-way 40 m 4 °C dB | 2-way 40 m 15 °C dB | 2-way 60 m 4 °C dB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 500 | 1.73 | 222 | 0.68 | 50 | 16.6 | 0.101 | 56 | 72 | 69 | 83 |
| 800 | 1.08 | 139 | 0.68 | 31 | 10.4 | 0.258 | 62 | 85 | 77 | 102 |
| 1100 | 0.79 | 101 | 0.68 | 23 | 7.6 | 0.488 | 72 | 103 | 89 | 130 |

Readings:

- **Sharpness is the same at every frequency for the same channel count** (0.68° at 128 ch), because the pitch
  shrinks with λ. A higher frequency buys a **smaller head**, not a sharper image.
- **Range-direction detail is the same too**: it is set by the ≈ 17 kHz baseband (≈ 4.4 cm), not by the carrier.
- **Absorption decides it.** In 4 °C water at 40 m, 1,100 kHz loses 31 dB more (two-way) than 500 kHz; at 20 m,
  16 dB more; at 60 m, 47 dB more. Shallow-river Perspective (15–40 m), lakes and cold seasons all sit where this
  matters.
- Higher frequencies also scatter more from small particles and bubbles (turbid spring Neris), so volume
  reverberation is higher (qualitative; measure).
- What 1,100 kHz would give: a 101 mm array instead of 222 mm, 23 mm tall elements instead of 50 mm, a closer far
  field (7.6 m vs 16.6 m), but a 0.79 mm pitch (finer dicing/placement).
- Garmin uses the top of its band (≈ 1.1 MHz) because a trolling-motor head must be ~100 mm long. It needs a
  separate lower-frequency product (XR, 265–550 kHz) for range.
- **800 kHz is the compromise** if a 222 mm head is too long: 139 mm, +13 dB at 40 m / 4 °C. Frequency stays a
  `spec/` parameter until G1 measures real river SNR.

## 15. Transmit element and source level (rough)

Model: baffled rectangular piston, PZT-4 class (εr ≈ 1,300, d33 ≈ 300 pm/V), loaded mechanical Q ≈ 5. **Order of
magnitude only**: the real transmit voltage response is measured at G1. ADR-0021.

### TX strip element (PZT-4 class, loaded Q ≈ 5; rough order of magnitude)

| f kHz | size mm (w × h) | vertical beam ° | C pF | drive Vpp | peak current mA | source level dB re 1 µPa @ 1 m (est.) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 500 | 1.5 × 17 | 9 | 69 | 50 | 5 | 184 |
| 500 | 1.5 × 17 | 9 | 69 | 100 | 11 | 190 |
| 500 | 1.5 × 17 | 9 | 69 | 200 | 22 | 196 |
| 500 | 1.5 × 50 | 3 | 202 | 50 | 16 | 193 |
| 500 | 1.5 × 50 | 3 | 202 | 100 | 32 | 199 |
| 500 | 1.5 × 50 | 3 | 202 | 200 | 63 | 205 |
| 512 | 1.5 × 17 | 9 | 69 | 50 | 6 | 184 |
| 512 | 1.5 × 17 | 9 | 69 | 100 | 11 | 190 |
| 512 | 1.5 × 17 | 9 | 69 | 200 | 22 | 196 |
| 512 | 1.5 × 50 | 3 | 202 | 50 | 16 | 193 |
| 512 | 1.5 × 50 | 3 | 202 | 100 | 32 | 199 |
| 512 | 1.5 × 50 | 3 | 202 | 200 | 65 | 205 |

Readings: a 1.5 mm wide strip covers the ±50° fan horizontally. 17 mm tall gives ≈ 9° vertically (the thick fan);
the thin 3° mode is selected on receive. 100–200 Vpp gives ≈ 190–196 dB re 1 µPa @ 1 m (est.), in the range of
consumer fishfinders. The load is tiny (≈ 70 pF, ≈ 10–20 mA peak), and a 100 µs burst at 15 pings/s is a 0.15 %
duty cycle, so transmit power is negligible.
