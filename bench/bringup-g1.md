# Gate G1 Bench Proof Protocol — Open Live Sonar

Generated: 2026-12-03. Implements **ADR-0005** and `docs/roadmap.md` Phase 1 (**Gate G1**).
No custom multi-channel PCB or final housing may be ordered until every G1 criterion below has raw measured evidence committed under `bench/results/<YYYY-MM-DD>-g1-<test>/` (`manifest.yaml` + raw CSV/WAV + analysis script + `summary.md`).

## HV & Lab Safety (MANDATORY)
- Pulser runs up to **`50–200 Vpp` (`±100 V` rails)**. Always power the HV boost through a current-limited bench PSU (`I_lim <= 100 mA` during bring-up), verify the `< 5 s` bleed resistor drops HV `< 5 V` after disable, and NEVER touch transducer electrodes while armed.
- Measure and record actual water temperature (`°C`) for every wet test; calculate speed of sound from temperature (never hard-code `1480 m/s`). Extrapolate all range/SNR margins to **`4 °C` fresh water**.

---

## Experiment G1-A — Transducer Impedance, Bandwidth (`Q`) & Crosstalk
- **Equipment:** NanoVNA-H4 (calibrated `200 kHz–1.2 MHz`), test tank / bucket with `50 mm` water column + acoustic absorber on bottom, loose PZT elements / vendor sample plate / `110 µm` PVDF coupon.
- **Measurements:**
  1. Dry & water-loaded impedance magnitude `|Z|(f)` and phase `∠Z(f)` across `300 kHz–1.0 MHz`.
  2. Extract `fr`, `fa`, effective coupling `k_eff`, and water-loaded `-3 dB` bandwidth -> compute **`Q`** (target: **`Q <= 12`**, `BW >= 43 kHz` @ `512 kHz` for Branch A, or flat `400–800 kHz` RX for Branch B PVDF).
  3. Nearest-neighbor element crosstalk in water (`S21` between adjacent elements at `512 kHz`): target **`<= -30 dB`**.
- **Commit:** `bench/results/<date>-g1a-transducer/{manifest.yaml, *.s1p, *.s2p, analyze.py, summary.md}`.

---

## Experiment G1-B — 2–4 Channel AFE, Clock Star & HV CHIRP Pulser
- **Hardware:** 2–4 channel prototype of chosen branch (`OPA2836 -> CBT3253 -> ADS131M08` + `16.384 MHz` TCXO star, OR `ADS7046` FDM-MIMO front) + `50–200 Vpp` CHIRP pulser.
- **Measurements:**
  1. **HV Safety (`PWR-4/5`):** Trigger `±110 V` hardware OVP -> confirm latch/trip; disable TX -> measure HV rail discharge `< 5 s`; dry vs wet test on `20 × 40 mm` internal submersion foil -> confirm TX inhibited out of water.
  2. **Noise floor & Spurious:** Short RX inputs through `50 Ω` / dummy piezo capacitance; capture FFT across `0.3–1.2 MHz` receive band with synchronized `2.048 MHz` bucks running -> verify zero switching spurs in-band and input-referred noise matches `docs/acoustics.md`.
  3. **TX->RX Recovery:** Fire `1.5 ms` CHIRP burst into dummy load / wet element; measure blanking recovery time to unsaturated RX baseline (target **`<= 50 µs`**).
  4. **Phase Coherence (`5–25 °C`):** Inject common coherent `512 kHz` tone into all 2–4 RX channels at `~5 °C` (chilled) and `~25 °C`; verify post-calibration inter-channel phase spread **`<= 5°`**.
- **Commit:** `bench/results/<date>-g1b-afe-pulser/{manifest.yaml, *.csv, analyze.py, summary.md}`.

---

## Experiment G1-C — Shallow-Water Reach & Echo SNR (Neris River `1.5 m`)
- **Setup:** Single `50 mm` tall element (or 2-ch pair) mounted on a pole at `0.5 m` depth in `1.5 m` deep Neris water; suspend `38.1 mm` tungsten-carbide calibration sphere at `5 m`, `10 m`, and `15 m` range.
- **Measurements:**
  1. Record raw I/Q (or RF) echoes + measured water temperature (`°C`) + water depth/bottom type.
  2. Run `dsp/` matched filter on recorded real echoes; compare measured echo SNR vs `tools/acoustics/array_budget.py` prediction at measured temperature and extrapolate to **`4 °C` fresh water** and **`32-ch` array gain (`+15 dB`)**.
- **Gate G1 Exit Criteria (`docs/roadmap.md`):**
  - [ ] Measured shallow-water reach within **`1.5×`** of acoustic model
  - [ ] Extrapolated 32-ch SNR margin **`>= 10 dB` at `4 °C`**
  - [ ] Post-calibration channel phase spread **`<= 5°` across `5–25 °C`**
  - [ ] Hardware OVP (`±110 V`), `< 5 s` HV bleed, TX->RX recovery `<= 50 µs`, and out-of-water TX inhibit all measured PASS
- **Commit:** `bench/results/<date>-g1c-neris-reach/{manifest.yaml, summary.md}` + raw dataset manifest under `test-data/`.
