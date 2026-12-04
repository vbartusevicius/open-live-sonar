# Open Live Sonar (`mimo-4x64` ADR-0039 + `v2` 32-ch) — First-Principles Design Challenge (2026-12-03)

Read-only adversarial review via `/hardware-product-os:challenge-design` (`scripts/design_xray.py` + `first-principles-architect`).
Sources: `docs/mimo-virtual-array.md`, `docs/rfq-mimo-4x64-front.md`, `docs/medical-asic-64ch.md`, `docs/acoustics.md`, `product/economics.yaml`, `product/reviews/waterproofing-audit-2026-12-03.md`, `mechanical/fls_mech/mimo_4x64.py`, `hardware/pipeline/fls_pcb/mimo_4x64.py`.

---

## 1. Brutal Diagnosis — Top 3 Architectural Taxes & Physics Cliffs

1. **TAX-1 — Unmeasured Simultaneous-FDM Self-Blast (`80–120 dB` Front-End Overload Cliff):**
   Branch B fires 4 PZT-4 strips at `±100 V` (`SL ≈ 190–196 dB re 1 µPa @ 1 m`) simultaneously while the PVDF RX array sits **`40–90 mm` away in the same water**. Digital inter-band filtering (`> 50 dB`) happens *after* the `OPA2810` LNA and `ADS7046` ADC, which clip first! Near-field direct pressure at `40 mm` (`~10–100 kPa`) against `~36 µV/Pa` PVDF produces **`0.4–4 V` at the LNA input** vs a few `µV` fish echo (**`80–120 dB` overload**). The 1-bit `+20/+40 dB` `TS5A23159` TGC cannot stop front-end saturation, and structural crosstalk through the shared Al datum plate is unmeasured.
2. **TAX-2 — The PVDF SNR-vs-Cost Gamble Is Currently Falsified on Both Axes:**
   - *Physics:* `110 µm` PVDF is `10–20 dB` less sensitive than resonant PZT, while the highest FDM band (`700–795 kHz`) suffers the steepest `4 °C` fresh-water two-way absorption at `30–40 m` — putting the weakest receiver behind the highest-loss band.
   - *Cost:* Live distributor check falsified the `"~€40"` TE `11031469-00` PVDF assumption — Mouser is **`$476`** (1 in stock) and EU Radiomag is **`€780`** (12–20× over budget unless PolyK/PiezoTech cuts perform identically).
3. **TAX-3 — 5-PCB + 2-Shucked-Retail-Box + 6-Material Sandwich Pays Labor & Leak-Path Taxes:**
   4–5 custom boards + AliExpress `Colorlight i9` + shucked `Cudy TR3000` + `ASA + Al datum + G10 retainer + Shore-A 40 moat + syntactic foam + Rho-c PU` leaves `qty_50` GM at **`41.3%`** (`< 55%` target), `30.4%` hand-fit share, `~4 h/unit` potting/assembly labor, and process-dependent waterproofing (`W1`/`W2`/`W4`).

---

## 2. Top 7 High-Value Challenges (Zero Cosmetic Noise)

| # | Lens | Current Assumption | First-Principles Challenge | Quantified Gain | Honest Trade-Off / New Risk | Verdict |
| :---: | --- | --- | --- | --- | --- | :---: |
| **C1** | `Sealing/IP` | Axial `2.5 mm` O-ring + 8 M3 screws + epoxy-lapped FDM ASA face + M12 gland + Cat6 block | **Pot the entire electronics bay monolithically in thermally-conductive 2-part PU** against the CNC Al lid as a captive mold wall (how Airmar & Garmin build every live transducer). | Eliminates **3 of 6 leak paths (`W1`, `W3`, `W5`)**, `−60–90 min` labor, **`−EUR 40–60/u`**, converts IP68 from process lottery to geometry | Zero rework after potting — execute ONLY after Gate G1/G2 passes | **`ADOPT_FOR_V2`** |
| **C2** | `PCB` | Separate `rx_pad` electrode PCB + `2× mimo-rx-32` cards + `2× 40P` B2B headers | **Merge `rx_pad` + `2× mimo-rx-32` into ONE 4-layer `mimo-rx-64` board** (ENIG front strips, `OPA2810`+`ADS7046` on rear). | **`−1` PCB**, `−2` B2B header sets (`−80` high-EMI joints), **`−EUR 30–45/u`**, removes humid-box connector risk | Denser 4L board (`~100×56 mm`); PVDF bonded directly onto populated RX board | **`ADOPT_NOW`** |
| **C3** | `Physics` | `64× ADS7046 + 32× OPA2810` discrete RX (`12-bit`, 1-bit TGC, `1.84 Gbps` raw stream requiring unwritten 64-ch DDC RTL) | **Bench-measure PVDF noise floor & blast level first** before committing silicon vs integrated `AFE5809` (`14-bit`, continuous `36–45 dB` TGC + on-chip I/Q DDC that deletes the missing DDC RTL). | `AFE5809`: `−96` discrete ICs -> `8` chips, analog dynamic range solves TGC/clipping, kills `1.84 Gbps` bottleneck at source | `AFE5809` = BGA + `~EUR 440` + LVDS | **`BENCH_TEST_FIRST`** |
| **C4** | `Physics` | Simultaneous 4-band TX/RX assumed safe behind `> 50 dB` moat + digital filtering | **Add per-channel RX input blanking** (shunt FET / DNI clamp shorting LNA input to GND during TX chirp + `~200 µs` ringdown). | `~EUR 4–10` BOM insurance against **design-killing TAX-1 LNA saturation** | Creates `~1 m` dead zone (already inside pole shadow — zero real acoustic loss!) | **`ADOPT_NOW`** |
| **C5** | `Enclosure` | Epoxy-lined FDM ASA shell + glass-lapped rear face for axial O-ring (`W1`, `W4`) | For prototypes, **machine the ASA cup as non-sealing or switch shell to 1-piece CNC POM (`~EUR 60–90` JLCCNC)** (`Ra 1.6 µm`, zero porosity, zero epoxy lapping). | Eliminates **`W1` & `W4` leak paths**, `−30–45 min` hand lapping | `+EUR 40` proto shell cost (subsumed by C1 monolithic potting in V2) | **`ADOPT_NOW`** (proto) |
| **C6** | `Delete` | AliExpress `Colorlight i9` + shucked `Cudy TR3000` in signal path | Fine for personal G1, **fatal for repeatability/volume**: plan `V2` around **`ALINX M7020` Zynq-7020 castellated SOM** (`$199`: FPGA + ARM + DDR3 + GbE PHY) or bare `LFE5U-45F`. | Eliminates AliExpress lifecycle cliff; Zynq SOM deletes carrier board, DDR3/GbE/power-tree risk & enables ARM/DSP48 DDC | `+EUR 80–100` vs i9; uses Vivado instead of Yosys | **`ADOPT_FOR_V2`** |
| **C7** | `Delete` | Populated 5th `TX_V0` Vernier pulser channel & RTL | Keep empty datum-plate pocket (`€0`), **delete populated 5th pulser & RTL** from G1 scope (software phase-slope unwrap already handles Vernier; extra TX worsens TAX-1). | `−1` pulser channel (`~EUR 4`), `−1` unwritten RTL block, **`−25%` self-blast energy** | Can repopulate reserved pocket later if software unwrap fails | **`ADOPT_NOW`** |

---

## 3. Redesign Blueprints: Surgical (A) vs. Clean-Sheet Ground-Up (B)

- **Blueprint A (Surgical — for G1/G2):** Merge `rx_pad` + `2× mimo-rx-32` -> one `mimo-rx-64` board + add DNI RX-blanking FET pads (`C4`) + CNC POM shell or Al-to-Al seal (`C5`) + PolyK/PiezoTech PVDF (`~€40–80`) or electrically-identical PZT fallback cartridge + delete populated `TX_V0`. (`5 -> 3` PCBs, `−€80–110` BOM, `−90 min` labor, `qty_50` GM `41% -> ~46%`.)
- **Blueprint B (Brave Clean-Sheet — "The Potted Puck"):**
  - **One PCB (`mimo-puck-64`):** Front copper = PVDF or PZT array; rear = `8× AD9273` TQFP (zero-BGA, `1.26 nV/√Hz`, `$72@1k`) or `AFE5809`, `4×` TX pulsers, and `ALINX M7020` Zynq-7020 SOM.
  - **One Housing:** Open-back CNC 6061-T6 / POM cup used directly as the potting mold — filled monolithically with thermally-conductive 2-part PU (`Stycast 2850FT`, `~1 W/m·K`) embedding a rear Al cold plate + Blue Robotics `WetLink` penetrator. **Zero O-rings, zero lid screws, zero removable seams.**

| Metric | Current Branch B | Blueprint A (Surgical) | Blueprint B (Potted Puck) |
| --- | :---: | :---: | :---: |
| Custom PCBs | `4–5` | `3` | **`1` (+SOM, +dry pod)** |
| Waterproof leak paths (`W1–W6`) | `6` (`3` critical) | `3` | **`1` (monolithic cast PU)** |
| O-rings / lid screws / glands | `1` / `8` / `1` | `1` / `8` / `1` | **`0` / `0` / `0` (WetLink)** |
| Assembly + potting labor | `~4.0 h` | `~2.5 h` | **`~1.5 h`** |
| Est. `qty_50` COGS / GM | `~€600–675` (`41%`) | `~€540–580` (`46%`) | **`~€430–500` (`57–62%` ✓)** |
| Unwritten 64-ch DDC RTL risk | High | High | **Eliminated (Zynq / AFE DDC)** |

---

## 4. Cheapest Validation Experiment (`~EUR 85`, 1 Afternoon — DO THIS BEFORE ANY PCB ORDER!)
Test the **two make-or-break numbers** (`TAX-1` self-blast overload + `TAX-2` real PVDF sensitivity):
- **Rig:** `1` sample of `110 µm` PolyK/PiezoTech PVDF (`~€30`) bonded with 3M-9703 onto a `1.5 × 20 mm` FR-4 pad -> `1× OPA2810` unity buffer (`€5`) + salvaged `455/800 kHz` marine TX transducer (`~€40`) placed `40–90 mm` apart in a `50 L` water tub (optionally on a shared scrap Al plate to measure real structural crosstalk).
- **Measure:** (1) Peak `Vpp` at LNA input during TX chirp (`dB` overload -> decides mandatory `C4` blanking), (2) real PVDF `µV/Pa` & `400–800 kHz` noise floor (feeds `array_budget.py` -> decides PVDF vs PZT fallback), (3) post-TX ringdown recovery time (`µs` -> blind-zone depth).
