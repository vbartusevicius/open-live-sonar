# 0039. Clean-sheet `4×64` Corner-Symmetric Wideband Simultaneous FDM-MIMO Prototype Branch

- Status: Accepted (active clean-sheet prototype branch; legacy `v2-1row-120deg` baseline in 0034–0038 retained for reference)
- Date: 2026-12-02
- Amends: 0019 (promotes `110 µm` PVDF-on-PCB to primary RX on this branch), `PWR-4` (relaxes head power to `~8–15 W` on `12 V` LiFePO4 for this branch per owner decision)

## Context

The legacy Stake head baseline (ADR-0034/0035/0036) reaches `0.74°` horizontal resolution only at `128` physical RX
channels (`240 mm` wide shell, `144` pogo pins, `32 kSPS` narrowband `4.4 cm` range resolution, 2-D only, `1.65 cm/s`
Doppler wrap wall, `~€1,650–€2,300` BOM). With power draw unconstrained (`~8–15 W` from a `12 V` LiFePO4 battery) and
zero legacy hardware reuse required, the owner elected (2026-12-02, `docs/mimo-virtual-array.md` §4 & §6.4–§6.5) to
evaluate a clean-sheet **100 % open-source, zero-NDA, zero-BGA, zero-LVDS `4×64` Corner-Symmetric Wideband Simultaneous
FDM-MIMO** Stake head for shallow stony rivers (Neris, `0.75–2 m` deep, `4 °C` worst-case).

Per ADR-0005 (bench-first), Phase-0 physics, `4 °C` link/dynamic-range budgets (`tools/acoustics/mimo_link_budget.py`),
and C++20 + Python simulation verification (`dsp/src/mimo_fdm.cpp`, `sim/run_mimo_verify.py`) were executed before any
PCB or CAD work.

## Decision

1. **Array Geometry & Left/Right Frequency-Balanced Band Plan (`128` virtual elements, `~125 × 135 mm` head):**
   - **RX (`64×1`):** Off-the-shelf `110 µm` metallized PVDF film (`TE Connectivity` `|g33| = 0.33 V·m/N`, `εr = 12`,
     `docs/mimo-virtual-array.md` §9) bonded onto a `95.4 × 50 mm` PCB (`1.49 mm` pitch, `1.30 × 50 mm` pads, `C_el =
     62.8 pF`, loaded sensitivity `32.2 µV/Pa` = `−209.8 dB re 1 V/µPa`), eliminating custom piezo RFQs, pogo pins,
     and matching layers.
   - **TX (`4×` corner-symmetric narrowband solid PZT-4 strips, `20 mm` tall, `4× MD1213 + TC6320` at `±100 V` =
     `200 Vpp`):** Located at `x = ±47.68 mm` (`±32 d`, synthesizing `128` contiguous virtual elements) and
     `y = ±40.0 mm` (`B_y = 80 mm` vertical interferometric baseline).
   - **Mandatory Left/Right Balanced Frequency Assignment (`4 × 95 kHz` simultaneous LFM CHIRPs, `0.5 ms` duration,
     `0.36 m` blind zone meeting `IMG-8`):**
     - `TX_TL` (`−47.68, +40.0 mm`): `400–495 kHz` (`f_c = 447.5 kHz`)
     - `TX_BL` (`−47.68, −40.0 mm`): `700–795 kHz` (`f_c = 747.5 kHz`) — Left mean = **`597.5 kHz`**
     - `TX_BR` (`+47.68, −40.0 mm`): `500–595 kHz` (`f_c = 547.5 kHz`)
     - `TX_TR` (`+47.68, +40.0 mm`): `600–695 kHz` (`f_c = 647.5 kHz`) — Right mean = **`597.5 kHz`**
     - *Why L/R balanced:* Balancing left and right mean carriers removes the `x = 0` spatial-frequency step at the peak
       of the Hann aperture window, improving near peak sidelobes by **`+11.5 dB`** (`−31.1 dB` vs `−19.0 dB` at `1.5°`,
       `sim/run_mimo_verify.py`).
2. **Modular 4-Layer Zero-BGA RX Electronics (`2×` identical `32-ch` cards) + Mandatory 1-Bit Stepped Analog TGC:**
   - **Analog front end:** `32×` dual FET/CMOS op-amps (`TI OPA2810`, `5.7 nV/√Hz`, `5 fA/√Hz`; `OPA2356` low-cost
     alternative) with **`+20 / +40 dB` 1-bit stepped analog gain** switching at `t = 7.0 ms` (`R = 5.0 m`, `$0.15`
     analog switch per channel; optional `+10 / +40 dB` if `1.0 m` boulder clearance is needed).
   - **ADCs (`64× TI ADS7046IRUGR`, `12-bit 3.0 MSPS` SPI SAR, clocked at `2.40 MSPS`):**
     - At `+40 dB` far gain (`R ≥ 5 m`), `ADS7046` adds only `+0.64 dB` noise penalty (`7.46` vs `6.93 nV/√Hz` analog)
       and trails `14-bit ADS7057` (`7.09 nV/√Hz`, `+$211` for `64 ch`) by only **`0.44 dB`**.
     - *Why stepped TGC is mandatory (`tools/acoustics/mimo_link_budget.py`):* With fixed `+40 dB` gain and 4
       simultaneous `200 Vpp` TX bands, a `TS = −10 dB` Neris boulder clips `1.65 V_pk` out to `R = 4.4 m` (`8.70 V_pk`
       at `2 m`). Dropping fixed gain to `+20 dB` avoids clipping at `R ≥ 1.5 m` (`1.58 V_pk`) but imposes a `+12.3 dB`
       ADC noise penalty on `ADS7046`, dropping `30 m` `38.1 mm` WC-sphere SNR from **`22.6 dB`** to `11.1 dB`.
       With `+20/+40 dB` stepped gain, `ADS7046` achieves **`22.6 dB` (`38.1 mm` WC sphere)** and **`29.6 dB` (`75 cm`
       salmon)** at `30 m` in `4 °C` fresh water (with conservative `−6 dB` practical coupling margin) and zero boulder
       clipping for `R ≥ 1.5 m`.
3. **In-Head `ECP5` `f_s/4` Multiplier-Free DDC & `1000BASE-T` UDP Architecture:**
   - Raw `64 × 3.0 MSPS × 12-bit` (`2,429 Mbit/s` wire) exceeds `1000BASE-T`.
   - Clocking all `64` ADCs synchronously at **`f_s = 2.40 MSPS`** places `f_s / 4 = 600.0 kHz` dead center in the
     `400–795 kHz` band (`Yosys + nextpnr-ecp5`, `66` plain CMOS pins: shared `CS_N`, shared `SCLK`, `64× SDO`).
   - A multiplier-free `f_s/4` quadrature mixer + `D = 5` CIC/FIR decimator outputs **`480 kSPS` complex baseband**
     (`±240 kHz` Nyquist covering all 4 bands simultaneously): **`737.3 Mbit/s` payload / `777.2 Mbit/s` wire (`77.7 %`
     of `1000BASE-T`)** continuously, or **`656.0 Mbit/s` wire (`65.6 %`)** at `30 m, 20 fps`, streaming lossless
     full-aperture complex baseband to the open-source C++20/Vulkan/WebGPU host.
4. **3-D Post-MTI Depth (`B_y = 80 mm`) & Unwrapping Strategy (Reserve 5th TX Footprint):**
   - **Doppler-compensated MTI / static background subtraction:** Naive 2-ping `z_1 − z_0` MTI applies a
     frequency-dependent factor `exp(j 4π f_m v_r PRI / c) − 1` that corrupts cross-band phase on moving fish. The
     reference DSP (`dsp/src/mimo_fdm.cpp`) compensates this factor per sub-band (or subtracts a multi-ping static
     clutter map).
   - **Unwrapping beyond `±0.85°`:** Monte Carlo simulation (`sim/run_mimo_verify.py`, `80` trials at `R = 20 m`, moving
     salmon over a `+18 dB` static boulder) shows pure in-band `95 kHz` CHIRP phase-slope unwrapping suffers `29–55 %`
     wrap slips at `20–25 dB` per-TX SNR (`12.6×` carrier/split noise amplification). By contrast, **joint 2-D
     Inter-Band Wideband MLE (`4×64`, zero extra TX)** achieves **`0 %` slips and `σ_z = 0.28–0.68 cm`** for `≥ 20 dB`
     per-TX SNR, matching **`5×64` 5th-TX Vernier (`y = 0`, `0 %` slips, `σ_z = 0.29–1.11 cm`)**.
   - **Risk mitigation:** Because Inter-Band MLE assumes smooth target scattering phase across `447.5–747.5 kHz`, the
     prototype TX board shall reserve a **5th TX driver footprint (`TX4` at `y = 0`)** for Gate-G1 tank testing on real
     fish targets.
5. **Dual-Subband Unwrapped Velocity & Mechanical Enclosure:**
   - Multi-stage Vernier velocity estimation (`12` slices across `95 kHz`, `Δf = 7.92 kHz` coarse → `47.5 kHz` mid →
     `547.5 kHz` fine carrier lock) unwraps radial speed up to **`±1.50 m/s`** at `30 ms` PRI (`100 %` success at
     `28 dB`, `σ_v = 0.27–0.33 mm/s`, breaking the `±1.08 cm/s` carrier wrap wall).
   - Enclosure: own-printed `±X`-streamlined ASA hydrofoil shell + flat CNC `6061-T6` anodized Al rear cooling lid
     (dissipates `~8–15 W` into river water; `MEC-1` `5 m` IP68 axial face O-ring). Safety rules `PWR-3` (out-of-water
     and over-temperature TX inhibit, `< 5 s` HV bleed) remain strictly mandatory.

## Phase-0 Verification Evidence

Computed by committed scripts (`tools/acoustics/mimo_link_budget.py`, `sim/run_mimo_verify.py`, C++20 `test_mimo_fdm`,
`sim/tests/test_mimo_fdm.py`) in `4 °C` fresh water (`c = 1421.6 m/s`):

| Metric | Measured Phase-0 Result | Reference / Acceptance |
| --- | --- | --- |
| Broadside `−3 dB` azimuth beamwidth (`R = 20 m`) | **`0.70°`** Uniform (`24.4 cm`) / **`1.10°`** Hann (`38.4 cm`) | `IMG-3` (`≤ 0.8°` P2) |
| Peak sidelobe (broadside / `±15°`, Hann) | **`−31.1 dB`** near / **`−51 to −56 dB`** far | Zero grating lobes `≤ ±15°` |
| Wide-angle grating lobe (`30°–45°`, `1.49 mm` pitch) | **`−12.0 dB`** (single `747.5 kHz` band `d/λ = 0.78`) | See Consequences (pitch trade) |
| Range detail (`95 kHz` LFM CHIRP, `−3 dB`) | **`0.68 cm`** unshaded / **`1.08 cm`** Hann (`−31.5 dB` SL) | `IMG-4` (`≤ 6 cm`) |
| `4 °C` `30 m` MIMO SNR (`ADS7046` + `+20/+40 dB` step) | **`22.6 dB`** (`38.1 mm` WC sphere) / **`29.6 dB`** (`75 cm` salmon) | Conservative `−6 dB` margin |
| Post-MTI 3-D depth `σ_z` (`20 m`, `−1.15°` outer wing) | **`0.68 cm`** (`20 dB`) / **`0.28 cm`** (`32 dB`), **`0 %` slips** | `4×64` Inter-Band MLE |
| Forward-mode L/R crosshair (`90°` rotated, `20 m`) | **`±0.3–0.7 cm`** (`20–32 dB` SNR, identical `B_y = 80 mm`) | Commercial Forward has `0` L/R |
| Unwrapped radial velocity (`PRI = 30 ms`, up to `1.35 m/s`) | **`σ_v = 0.27–0.33 mm/s`** (`100 %` @ `28 dB`) | Carrier wraps at `±1.08 cm/s` |
| `1000BASE-T` stream (`64 ch`, `480 kSPS` cplx, `12b` I/Q) | **`737.3 Mbit/s`** payload / **`777.2 Mbit/s`** wire (`77.7 %`) | Fits `1000BASE-T` continuously |

## Consequences

- **Wide-angle `747.5 kHz` grating lobe trade-off:** At `1.49 mm` pitch, `d/λ = 0.783` at `747.5 kHz` creates a single-band
  `−12.0 dB` grating lobe when steering past `±20°`. Before PCB freeze (Phase 2), either tighten PVDF-on-PCB pad pitch
  to `1.05 mm` (`d/λ = 0.55` at `747.5 kHz`, zero PCB cost delta, `~0.9°` broadside, grating-lobe-free across `±55°`),
  apply coherence-factor (CF) weighting in host DSP (suppresses single-band grating lobes by `12–18 dB`), or cap the
  upper band at `~630 kHz`.
- **Gate G1 bench requirements before PCB/CAD spend (ADR-0005):** Measure real `110 µm` PVDF-on-PCB element sensitivity,
  capacitance, crosstalk, and `OPA2810` + `ADS7046` noise floor in water; measure real narrowband PZT-4 strip TVR and
  `95 kHz` usable bandwidth; verify cross-band phase coherence on a real fish/target to decide whether the reserved
  5th `y = 0` Vernier TX strip is populated.
- **Software/DSP alignment (`DAT-3`):** `dsp/include/fls_dsp/mimo_fdm.hpp` and `dsp/src/mimo_fdm.cpp` are the portable
  C++20 reference used directly by `sim/` (`fls_dsp_mimo_sim`) and future host/WASM builds.
