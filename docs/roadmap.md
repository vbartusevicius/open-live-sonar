# Roadmap and phase gates

Principle (ADR-0005): **retire physics risk on the bench before spending on full multi-channel boards or tooling.** Every
gate passes only on measured evidence committed under `bench/results/` (raw capture/manifest + analysis script + summary).

## Phase 0: Desk, physics, CAD & automated PCB foundations (no hardware spend)

- Acoustic & link budgets (`tools/acoustics/array_budget.py` → `docs/acoustics.md`) at **4 °C fresh water**.
- Parametric 5 m CAD (`mechanical/`): `ASA` / `ASA-CF` shells & lids, `SUS304` `L`-bezels, Z-stack & tolerance budgets
  (`46` CAD tests passing).
- Automated PCB pipeline (`hardware/pipeline/`, ADR-0008/0037): `rx-front-32`, `rx-adc-32`, `tx-board`, and `carrier`
  placed via OR-Tools CP-SAT and routed `0/0` DRC-clean via FastRoute 0.1.14 (`8` gate tests passing).
- Next in Phase 0: piezo vendor quotes (`docs/rfq-array-plate.md` v7); `sim/`, `dsp/` C++20/WASM Fresnel-FFT reference,
  `fpga/` ECP5 gateware + cocotb/Verilator tests against `dsp/` golden vectors, and `app/` Capacitor shell.

**Gate G0:** simulated `38.1 mm` WC sphere at `15 m` in `1.5 m` water appears at predicted range/bearing (`sim → dsp →
app`); bistatic Fresnel-FFT matches delay-and-sum within `1 dB` / `0.2` beamwidths beyond `1 m`; `LFE5U-45F` synthesis +
timing closes for `128 ch` at `≥ 20 fps`; CAD, PCB, and doc checks pass in one CI run.

## Phase 1: Single/two-channel bench & acoustic element validation

- Measure bench PZT elements & vendor sample plate/strip (`NanoVNA` + `AD2/AD3`): impedance, `fr/fa`, `Q ≤ 12` CHIRP
  bandwidth, nearest-neighbour crosstalk (`≤ −30 dB`), and PVDF fallback comparison (ADR-0019/0026).
- 2–4 ch breadboard/proto of `OPA2836 → Tayloe → ADS131M08` + `16.384 MHz` clock star + `50–200 Vpp` CHIRP pulser (`±110 V`
  hardware OVP trip, `< 5 s` bleed, `20 × 40 mm` internal foil submersion inhibit, TX→RX recovery `≤ 50 µs`).
- Bank test in `1.5 m` Neris water: single `50 mm` tall element horizontal reach vs multipath model.

**Gate G1:** measured shallow-water reach within `1.5×` of model; extrapolated `32-ch` SNR margin `≥ 10 dB` at `4 °C`;
post-calibration channel phase spread `≤ 5°` across `5–25 °C`; hardware OVP, bleed, and submersion TX inhibit verified.

## Phase 2: 32-channel Stake head imaging prototype

- Order `rx-front-32`, `rx-adc-32`, `tx-board`, and `carrier` PCBAs + `Colorlight i9 v7.2` + `SUS304` bezels + vendor
  `32×1` plate; pot Hard-PU bezel perimeter (`≥ 100 MΩ @ 500 VDC`) and assemble 32-ch `ASA` head + `Wi-Fi 6` pocket pod.
- Tank array calibration (azimuth/elevation beam patterns, sidelobes `≤ −20 dB`, `CAL` pin-capacitance baseline) and
  first Neris river-pole sessions in **Perspective** and **Forward/Down** modes.

**Gate G2:** live `120°` sector at `≥ 20 fps`; beamwidth within `20 %` of prediction; sidelobes `≤ −20 dB`; Perspective
sphere/fish detection `≥ 15 m` in `1.5 m` Neris water (`IMG-5`); bit-exact replay (`DAT-3`).

## Phase 3: Sealed 5 m Stake head MVP (`32 ch`)

- Full `5 m` / `0.6–1.5 bar` pressure-pot, `20` thermal cycles (`−2…+30 °C`), pole-current strumming (`1.5 m/s`), and
  `20 h` recorded Neris/lake field endurance without unrecoverable faults (**Gate G3**).

## Phase 4–5: Scale to `64 → 128 ch` (`ASA-CF` + one-piece plate) & secondary Float puck

- **Phase 4 (P1):** `64 → 128 ch` (`0.74°` resolution, Slow-Time Tail-Beat Doppler, IMU pole stabilization, boat mount).
- **Phase 5 (P2):** Castable `16 → 32 ch` **Float** puck (`iCE40UP5K + ESP32-S3`, Li-ion + Qi, ADR-0003/0010).
