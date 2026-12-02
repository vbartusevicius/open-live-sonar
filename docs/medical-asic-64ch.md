# Medical Ultrasound ASIC 64-Channel Architecture, BGA Simplification & 100 % Open-Source / Zero-NDA Path

Researched 2026-12-02 (extracted from `docs/redesign-trade-study.md`). Detailed engineering analysis of using
**off-the-shelf medical ultrasound AFE + TX pulser ASICs** for **64-channel two-way wideband HD imaging**—specifically
targeting **how to de-risk and simplify BGA design, routing, assembly, and bring-up**, AND how to achieve a **100 %
open-source, zero-NDA, zero-Vivado** hardware/FPGA stack (now that power draw is unconstrained and no legacy reuse is
required).

> **Project Preference Note (2026-12-02):** Our **favourite redesign** is the **100 % Open-Source, Zero-NDA `5×32`
> 3-D Wideband FDM-MIMO** hybrid (`docs/mimo-virtual-array.md` §4 & §7 below), which takes the **`TI AFE5809ZCF` +
> Lattice `ECP5`** front end from this document and combines it with `5` simple `MD1213/TC6320` TX strips to achieve
> `128` virtual channels, `~1 cm` range detail, `25 fps` zero-smear, and **3-D fish depth** without needing `64` HV
> TX/T-R channels.

Specs and pricing are verified from manufacturer datasheets and distributor/fab listings (sources in §8); unmeasured
system projections are marked **(est.)**.

---

## 1. Why a 64-ch Two-Way Medical ASIC Beats a 128-ch RX-Only Narrowband Array

| Metric | Physical 128-ch Baseline (`v2-1row-120deg`) | **Medical ASIC 64-ch (2-Way Wideband, ~750 kHz)** | Why It Matters in the Neris |
| --- | --- | --- | --- |
| **Range resolution ($\Delta r = c/2B$)** | `4.4 cm` (`16.8 kHz` `ADS131M08` BW) | **`~0.35–0.50 cm`** (`150–200 kHz` wideband CHIRP) | **~10× sharper in range:** separates lures, fins, and bottom-hugging salmon from stones 2 cm away |
| **Angular sharpness (`−3 dB`)** | `0.74°` (RX-only, `195 mm` @ 512 kHz) | **`~0.9°–1.0°` effective** (64-ch two-way TX×RX narrows beam `~29 %`; `~0.7°` w/ F-DMAS) | Near-identical angular sharpness in **half the physical head width** |
| **Sidelobe floor (boulder ghosts)** | `−20 to −31 dB` (RX-only + CF) | **`−40 to −55 dB`** (2-way TX×RX + 3–5 angle plane-wave compounding) | Kills bright boulder "banana arcs" that hide salmon holding next to rocks |
| **Vertical slab (shallow reach)** | `~2.8°` (`50 mm` @ 512 kHz) | **`~2.5°–2.8°`** (`35 mm` tall @ 750 kHz, or `50 mm` @ 512 kHz) | Preserves full `15–38 m` horizontal shallow-water reach (est.) |
| **Physical head width & drag** | `240 × 88 × 49 mm` (heavy current sail) | **`~105–130 × 70 × 49 mm`** (`64 × 1.02 mm = 65 mm` active @ 750 kHz) | **~2× smaller & lower drag** in `1.5–1.9 m/s` Neris current |
| **Analog dynamic range (TGC)** | Fixed analog gain + 24-bit Σ-Δ ADC | **36–45 dB swept TGC** (`0.125 dB` steps) + 12-bit `20–40 MSPS` ADC | Prevents near-field boulder clipping while keeping distant lures above noise |
| **Part count (64–128 ch core)** | ~4,300+ parts across 9 PCBs | **~400–700 parts across 3–4 compact PCBs** (TI BGA stack) | Drastically fewer solder joints and B2B connectors |
| **Head power draw (est.)** | ~2.5 W | **~5–10 W** (TI BGA) or **~12–18 W** (Zero-BGA TQFP/QFN) | Easily served (`10–18 h`) by a 12 V 15 Ah (`192 Wh`) LiFePO4 pack |

---

## 2. Verified Chipset Candidates: BGA vs Zero-BGA Trade-Off

Every candidate below is an active production ultrasound IC with verified packaging, noise, and low-frequency behavior.

### 2.1 Receive AFEs (LNA + Swept TGC + LPF + High-Speed ADC)

| Chip | Ch | Package & Pitch | Noise / ADC / Power | LVDS Lanes / Chip | TGC / On-Chip DDC | Unit Price & Sourcing | Datasheet / NDA Status |
| --- | ---: | --- | --- | ---: | --- | --- | --- |
| **`TI AFE5809ZCF`** *(ZERO NDA!)* | **8** | **`15×9 mm` NFBGA-135 (`1.0 mm` pitch!!)** | **`0.75 nV/√Hz`**, **14-bit** `65 MSPS`, `158 mW/ch` | **4 pairs** *(in `2×` mode!)* or 8 | External TGC + **on-chip Digital I/Q Demod & FIR decimator!** | **`~$95–$139`** (LCSC `C1554463` / dist., ~47k stock) | **100 % PUBLIC full datasheet & register map (`SLOS738E`)!** |
| **`ADI AD9273BSVZ-50`** *(ZERO NDA, ZERO BGA!)* | **8** | **`100-lead TQFP (14×14 mm, 0.5 mm gull-wing)`** *(also 144-BGA)* | **`1.26 nV/√Hz`**, 12-bit `10–50 MSPS`, `109 mW/ch` | 8 pairs + DCO/FCO | External analog `GAIN` pin (1 shared DAC) | **`~$89–$143`** (Verical/Arrow/ADI; 1k `$72`) | **100 % PUBLIC full datasheet!** No NDA, zero BGA! |
| **`ADI AD8334` + `TI ADS5294IPFP`** *(ZERO NDA, ZERO BGA, DC-coupled)* | 4+8 | `QFN-64` (`9×9`) + `80-HTQFP` (`12×12`) | **`0.74 nV/√Hz`**, **14-bit** `80 MSPS` | 8 pairs | 48 dB analog VGA (`AD8334`), works to DC | `$36–$44` (`AD8334`, Mouser) + `$232` (`ADS5294`, DigiKey) | **100 % PUBLIC full datasheets!** Zero medical HPF/LPF limits |
| **`TI AFE5832LPZAV`** | **32** | `15×15 mm` NFBGA-289 (`0.8 mm` pitch) | `3–4 nV/√Hz`, 12-bit `40 MSPS`, `18.5–28 mW/ch` | **16 pairs** *(2 ch/ADC mux)* | **Internal Digital TGC** (zero external circuit) | `~$214` qty 1 direct from **TI.com** *(MOQ 126 Mouser/DK)* | Lists *Sonar Imaging*; **full reg-map needs TI MySecure NDA** |
| **`TI AFE5818ZBV`** | 16 | `15×15 mm` NFBGA-289 (`0.8 mm` pitch) | `0.75 nV/√Hz`, 14-bit `65 MSPS`, `92–140 mW/ch` | 16 pairs | External analog TGC DAC | ~$180–$250 (TI Store) | Ultra-low noise; 4 chips for 64 ch |
| **`ADI AD9279BBCZ`** | 8 | `10×10 mm` 144-CSPBGA (`0.8 mm` pitch) | `0.80 nV/√Hz`, 12-bit `80 MSPS`, `141 mW/ch` | 8 pairs + DCO/FCO | External analog `GAIN` pin | ~$94 (1k) / ~$130–$160 (qty 1) | **100 % PUBLIC full datasheet!** |

> **Why `TI AFE5809ZCF` is the breakout winner once power draw is unconstrained:** Handheld medical probes avoid
> `AFE5809` solely because it draws `158 mW/ch` (`5 W` for 32 ch, `10 W` for 64 ch). When power doesn't matter,
> `AFE5809` beats `AFE5832LP` across the board: **100 % public full register map (zero NDA)**, **`1.0 mm` ball pitch**
> (even easier than `0.8 mm`!), **`4–5×` lower noise (`0.75 nV/√Hz`)**, **14-bit** ADC, AND an **on-chip digital I/Q
> demodulator + FIR decimator** that lets a **100 % open-source Lattice `ECP5` FPGA** capture all channels without
> needing Vivado!

> **Low-frequency sonar check (`500 kHz – 1.0 MHz`):** Both `AFE5832LP` and `AD9273` are designed for `1–15 MHz`
> ultrasound, so their internal anti-alias LPF starts at `8–10 MHz`. At `512–750 kHz` sonar carrier, **simply clock
> the ADC at `20 MSPS`** (`Nyquist = 10 MHz`, matching the internal `8–10 MHz` LPF cleanly!) and add a simple passive
> 1st-order `~2 MHz` RC/LC pre-filter if desired. Verify the analog HPF corner on the bench at Gate G1 (on `AFE5832LP`,
> TI E2E confirms enabling the internal digital HPF removes post-TX baseline wander; on `AD9273`, the external input
> AC-coupling cap sets the HPF corner cleanly down to `< 50 kHz`!).

### 2.2 Transmit Pulsers + T/R Switches

| Chip | Ch | Package & Pitch | Output Drive | Integrated T/R Switch? | On-Chip TX Beamformer? | Unit Price & Sourcing | Notes |
| --- | ---: | --- | --- | :---: | :---: | --- | --- |
| **`TI TX7332ZBX`** | **32** | **`17×11 mm` NFBGA-260 (`0.8 mm` pitch!)** | `±100 V`, `1.2 A`, 3-level RTZ | **Yes (32×)** | **Yes** (16 delay + 32 pattern RAM, SPI only!) | **`~$103`** (qty 10 TI Store) / `$358` (qty 1 DigiKey); **`TX7332EVM` €271 Mouser EU** | Integrated floating gate supplies; minimal FPGA pins! |
| **`STMicro STHV800`** *(ZERO BGA!)* | **8** | **`QFN (8×8 mm)`** | `±90 V`, `±2 A`, 3-level RTZ | **Yes (`8 Ω`, 300 MHz BW)** | No (needs FPGA TX pins or shift-reg) | ~$25–$40 (Mouser/DigiKey, est.) | Zero BGA + built-in T/R switch! |
| **`Microchip HV7351K6-G`** *(ZERO BGA!)* | **8** | **`QFN-80 (11×11 mm)`** | `±70 V`, `±3 A`, 3-level RTZ | No (add `MD0105` / `STHV` or diode bridge) | **Yes** (4× 64-bit patterns + 10-bit `5 ns` delay!) | ~$25–$45 (Microchip/dist., est.) | **100 % public full datasheet!** Zero BGA + on-chip TX beamformer! |
| **`Microchip HV7350`** *(ZERO BGA!)* | **8** | **`QFN-56 (8×8 mm)`** | `±60 V`, `±1 A`, 3-level RTZ | No | No (direct CMOS inputs) | ~$15–$25 (est.) | Simplest QFN pulser, built-in floating gate regs |

---

## 3. Specifically Targeting BGA Complexity: 7 Ways to Make It Dramatically Easier

Most engineers fear BGAs because of **0.4–0.5 mm smartphone BGAs, blind/buried HDI laser microvias, DDR3 routing,
and hand-soldering**. Every single one of those pain points can be eliminated cleanly:

### Tactic 1: Use JLCPCB Free POFV (Via-in-Pad Plated Over) on 6–8 Layer ENIG PCBs
- **Verified JLCPCB capability (Nov 2026):** On **6-layer to 20-layer PCBs**, JLCPCB includes **epoxy-filled,
  copper-capped Via-in-Pad (POFV) for FREE by default** (`0.15 mm` drill / `0.25 mm` via copper pad, `0.09 mm` trace &
  space, `2u"` ENIG finish, `±10 %` controlled impedance).
- **Why `0.8 mm` pitch + Free POFV is trivial to fan out:**
  - Both `AFE5832LP` (`15×15 mm`, `17×17` grid) and `TX7332` (`17×11 mm`, 260-ball) use a generous **`0.80 mm` ball
    pitch** (NOT fine-pitch `0.4–0.5 mm`).
  - Place a `0.15 / 0.25 mm` POFV via **directly in the center of every `0.40 mm` BGA pad**.
  - On inner routing layers, adjacent `0.25 mm` via pads on a `0.80 mm` grid leave a **`0.55 mm` clear corridor**
    between every row/column—enough for an entire `100 Ω` LVDS differential pair (`0.10 mm` trace / `0.12 mm` gap /
    `0.10 mm` trace) with huge margin!
  - **Zero dog-bone fanout, zero laser microvias, zero blind/buried HDI.** A standard ~$60–$120 JLCPCB 6- or 8-layer
    through-hole POFV board routes both `0.8 mm` BGAs cleanly.

```text
  0.80 mm BGA + JLCPCB Free POFV (Inner Layer Escape Channel)

     (o)  <--- 0.55 mm clear gap --->  (o)       (o) = 0.15 mm drill / 0.25 mm pad POFV via
   0.25mm        ===  100Ω LVDS  ===   0.25mm          inside 0.40 mm top BGA pad
     |           ===  diff pair  ===     |
     |<------------- 0.80 mm ----------->|       NO dog-bone, NO HDI microvias, FREE on 6-8L!
```

### Tactic 2: NEVER Put the FPGA or DDR3 BGA on Your Custom PCB — Buy a Pre-Built FPGA SOM
The hardest BGA on a sonar board is **not** the `0.8 mm` AFE—it is the `484–676` pin FPGA + `DDR3L` fly-by length
matching + 6-rail power sequencing. Eliminate it completely with a commercial SOM:

| FPGA SOM | Silicon | DDR3 / Flash | Usable PL LVDS Pairs | Mounting Interface (ZERO custom FPGA BGA!) | Price (verified) |
| --- | --- | --- | :---: | --- | ---: |
| **`ALINX M7020`** | `XC7Z020-2CLG400I` (Zynq-7020, 220 DSP48) | 1 GB DDR3 + 32 MB QSPI + 8 GB eMMC | **Up to ~48–50 pairs** (100 PL I/Os) | **Castellated PCB edge holes (`53.8 × 53.8 mm`)!** Zero BGA, zero fine B2B! | **$199** |
| **`MYIR Z-turn V2`** | `XC7Z020` (Zynq-7020, 220 DSP48) | 1 GB DDR3 + 16 MB QSPI + GbE PHY | **39 LVDS pairs** (exact fit for 36 pairs!) | Two `1.27 mm` 80-pin SMT headers (easy coarse pitch!) | **~$119–$160** (est.) |
| **`Trenz TE0716`** | `XC7Z020-1CLG484` | 1 GB DDR3L + 32 MB Flash + GbE | ~50+ pairs | High-speed Samtec B2B (`45 × 65 mm`) | **€344** (EU stock) |
| **`Trenz TE0712`** | `XC7A100T` (Artix-7, 240 DSP48) | DDR3 + Flash | ~70+ pairs | Samtec B2B | **$275** |

### Tactic 3: Or Go **100 % ZERO-BGA** (TQFP + QFN + Castellated SOM)
If you want **zero BGAs anywhere on any custom board** (every pin optically inspectable and reworkable):
- **RX (64 ch):** `8× ADI AD9273BSVZ-50` (`100-lead TQFP`, `14×14 mm`, gull-wing leads; `109 mW/ch` is irrelevant
  now that power draw doesn't matter!).
- **TX (64 ch):** `8× STMicro STHV800` (`QFN 8×8 mm`, integrated `8 Ω` T/R switches) **or** `8× Microchip HV7351`
  (`QFN-80 11×11 mm`, built-in TX beamformer) + discrete diode/MD0105 T/R clamps.
- **Compute:** `ALINX M7020` **castellated-edge** Zynq-7020 SOM (`$199`).
- **Trade-off:** 16 analog/HV ICs instead of 4 (split across `2×` replicated `32-ch` boards), `~14 W` head power, and
  higher AFE BOM (`~$720–$1,100` for 8× `AD9273` vs `~$428` for 2× `AFE5832LP`), **but literally ZERO BGAs and 100 %
  public datasheets with no TI NDA**.

### Tactic 4: Replicate One `32-ch` Transceiver Card (`2 × 32 ch` Modular Split)
Never route 64 channels of `±100 V` TX + 64 channels of µV RX + 36 LVDS pairs on one giant monolithic board:
- Design **one identical `32-ch` card (`~60 × 75 mm`, 8-layer JLCPCB free-POFV)**:
  - `1× TX7332` (`32-ch` `±100 V` TX + T/R switches) on the front half (`HV` zone, `≥ 1.0 mm` creepage).
  - `1× AFE5832LP` (`32-ch` RX + `16` LVDS pairs) on the back half (isolated by solid `GND` plane).
  - `1×` `Samtec QSH/QTH` or `0.5 mm` shielded B2B header carrying `16` LVDS pairs + SPI + `±HV` + `5 V` up to the
    simple **4-layer Zynq carrier board**.
- **Huge de-risking bonus:** Build and bring up **just 1 card (`32 ch`, 2 BGAs)** on the bench first! Once it images
  cleanly, plug in the identical 2nd card for **`64 ch`**, OR pair that 1 card with 4 TX strips for **Wideband
  FDM-MIMO (`4×32 = 128 virtual ch`, `docs/mimo-virtual-array.md` §4)**!

### Tactic 5: Slash LVDS Speed from `960 Mbps` Down to a Relaxed `240–480 Mbps`
Medical probes run at `5–15 MHz`, forcing `AFE5832LP` to clock at `40–50 MSPS/ch` (`80–100 MSPS` interleaved =
`960–1,000 Mbps` LVDS, where every millimeter of skew hurts).
- Our sonar carrier is **`512 kHz – 1.0 MHz`**!
- Clocking `AFE5832LP` at **`10–20 MSPS/ch`** (12-bit, `10–25×` oversampling of our `500–750 kHz` band!) drops the
  interleaved LVDS bit rate to just **`240–480 Mbps`** (`12 bits × 2 ch × 10–20 MSPS`).
- At `240 Mbps`, 1 UI is **`4.17 ns`** (~`600 mm` of FR4!)—even `±15 mm` of pair-to-pair skew is effortless for
  Zynq-7020 `ISERDESE2` + `IDELAYE2` dynamic deskew locking onto `AFE5832LP`'s built-in ramp/deskew test pattern!
- *(On `AD9273` TQFP at `10–20 MSPS`: each lane is only **`120–240 Mbps`**—virtually bulletproof LVDS!)*

### Tactic 6: Deterministic Pre-Fanout + Outsourced PCBA Reflow & X-Ray (Zero Hand-Soldering)
- **Automated PCB pipeline (`hardware/pipeline/`):** Never let a generic autorouter invent BGA escape patterns. Write
  a small deterministic **BGA pre-fanout script** (~50 lines of Python) that places the POFV vias on the `0.8 mm` grid,
  escapes the `16` LVDS pairs cleanly out the `+Y` edge on `In2/In4` (`100 Ω` differential stripline sandwiched
  between solid `GND` planes `In1/In3/In5`), and locks those traces before handing low-speed SPI/power nets to
  `FastRoute`.
- **Assembly:** Never hand-rework BGAs. Have **JLCPCB / PCBWay** reflow the 8-layer ENIG boards with an electroformed
  stencil and **automated X-ray inspection** (~$30–$50 setup). Order `AFE5832LP` / `TX7332` directly from **TI Store**
  in single-unit quantities and consign/use global sourcing.

### Tactic 7: De-Risk With Official EVMs + Flex Transducer Tail Before Spinning Any BGA PCB
1. **Bench EVM first (Gate G1):** `TX7332EVM` is in stock on **Mouser EU for €271** (`595-TX7332EVM`). Validate
   real `±100 V` wideband CHIRP excitation of a 1–3 piezocomposite strip on the bench before laying out a custom PCB.
2. **Transducer interconnect at `0.8–1.0 mm` pitch:** At `750 kHz`, `120°` grating-lobe-free pitch is **`~1.02 mm`**
   (too tight for `1.0 mm` barrel pogo pins!). Instead of fighting sub-millimeter pogo alignment across an enclosure,
   use the standard medical-probe method: **have the piezo vendor ACF/conductive-epoxy bond a polyimide flex tail
   (`0.5 mm` pitch dual-row or `1.0 mm` pitch single-row) directly to the 1–3 piezocomposite back electrodes**,
   terminating in a standard **ZIF/FFC or `Samtec` micro-coax/B2B plug** straight onto the `32-ch` transceiver card!
   This simultaneously eliminates the `±0.23 mm` pogo-pin tolerance stack and `0.05 mm` DIN 988 shimming!

---

## 4. Recommended 64-ch System Block Diagram & Stackup

```text
  WET HEAD (~115 x 75 x 49 mm, ASA or CNC Al shell with rear Al heat-spreader to water)
  ┌──────────────────────────────────────────────────────────────────────────────────────────┐
  │ FRONT CARTRIDGE: 64x1 1-3 Piezocomposite (~750 kHz, 1.02 mm pitch, 35 mm tall -> ~2.8°) │
  │                  Bonded polyimide flex tail -> 2x 32-ch ZIF/Samtec plugs (ZERO pogos!)   │
  │                                                                                          │
  │ TRANSCEIVER CARDS (2x identical 32-ch, 60x75 mm, 8-layer JLCPCB Free-POFV):             │
  │   Card 1 (ch 0..31):  1x TX7332 (±100V TX+T/R) -> 1x AFE5832LP (32-ch DTGC+ADC, 16 LVDS)│
  │   Card 2 (ch 32..63): 1x TX7332 (±100V TX+T/R) -> 1x AFE5832LP (32-ch DTGC+ADC, 16 LVDS)│
  │                                                                                          │
  │ CARRIER (4-layer, ~90x75 mm):                                                            │
  │   • ALINX M7020 Zynq-7020 Castellated SOM (36 LVDS pairs @ 240-480 Mbps, 220 DSP48,      │
  │     1 GB DDR3, GbE PHY — ZERO custom FPGA BGA!)                                          │
  │   • ±80-100 V HV boost + 5V/3.3V/1.8V synced bucks · ICM-42688-P + MMC5983MA + NTC/Foil │
  └──────────────────────────────────────────────────────────────────────────────────────────┘
         │ 5–10 m Cat6 FTP (1000BASE-T + 12–24 V passive PoE)
  DRY BELT/BACKPACK POD: 12 V 15 Ah (192 Wh) LiFePO4 + Cudy TR3000 Wi-Fi 6 AP -> Android App
```

### Recommended 8-Layer JLCPCB Free-POFV Stackup (`32-ch` Transceiver Card)

| Layer | Function | Why |
| :---: | --- | --- |
| `L1 (Top)` | `TX7332` + `AFE5832LP` BGAs, flex connector, decoupling caps | Cleanest pads, short cap loops |
| `L2` | **Solid `GND` reference plane** | Continuous return plane for L1 & L3; shields analog from digital |
| `L3` | **LVDS diff pairs (`100 Ω` stripline, lanes 0..7)** + RX inputs | Sandwiched between L2/L4 GND planes (zero crosstalk) |
| `L4` | **Solid `GND` reference plane** | Isolates L3 from L5 |
| `L5` | **LVDS diff pairs (`100 Ω` stripline, lanes 8..15)** + SPI/clocks | Second clean stripline routing layer |
| `L6` | **Power plane splits (`+5V_ANA`, `+3V3`, `+1V8`, `±HV` isolated zone)** | Low-impedance power delivery directly via POFV |
| `L7` | **Solid `GND` / thermal plane** | Thermal spreading to bottom aluminum pad |
| `L8 (Bot)` | B2B connector to carrier, HV bypass caps, test points | Easy probing and mechanical mating |

---

## 5. Thermal & Mechanical Considerations (Power Unconstrained)

- **Heat dissipation:** At `64 ch` (`~6–10 W` for TI BGA, or `~14–18 W` for Zero-BGA TQFP/QFN), an insulated 3D-printed
  `ASA` plastic enclosure will overheat in air and run warm underwater unless given a thermal path.
- **Simple fix:** Make the **rear lid a flat CNC `6061-T6` anodized aluminum plate** (`~€20–€35` at JLCCNC!) with
  silicone gap pads (`3–5 W/m·K`) coupling the back of the `Zynq` SOM and `TX7332`/`AFE5832LP` ground planes directly
  to the cold river water (`0–20 °C`). This simultaneously solves 5 m hydrostatic lid deflection (`0.02 mm` sag vs
  `0.46 mm` in ASA) and keeps silicon `< 45 °C` indefinitely.
- **Out-of-water thermal guard:** Keep the `J8` capacitive submersion foil (`PWR-4`) so TX and high-power AFE modes
  automatically throttle/inhibit when lifted into air.

---

## 6. Estimated BOM Comparison (64-ch Head + Pod, ex-VAT, est.)

| Item | **Option 1: TI `0.8 mm` BGA Stack (`AFE5832LP` + `TX7332`)** | **Option 2: 100 % Zero-BGA Stack (`AD9273` TQFP + `STHV800`/`HV7351` QFN)** |
| --- | ---: | ---: |
| **RX AFEs (64 ch)** | `2× AFE5832LPZAV` (TI Store ~$214 ea) $\approx$ **€400** | `8× AD9273BSVZ-50` (~$90–$140 ea) $\approx$ **€680–€1,050** |
| **TX Pulsers + T/R (64 ch)** | `2× TX7332ZBX` (TI Store ~$105–$160 ea) $\approx$ **€220–€320** *(or ~€650 DigiKey qty 1)* | `8× STHV800` or `HV7351` (~$25–$40 ea) $\approx$ **€200–€300** |
| **FPGA SOM (pre-built)** | `ALINX M7020` castellated Zynq-7020 (`$199`) $\approx$ **€185** | Same $\approx$ **€185** |
| **PCBs + JLCPCB PCBA** | `2×` 8L Free-POFV cards + `1×` 4L carrier + passives/B2B $\approx$ **€220–€320** | `2×` 6L cards + `1×` 4L carrier + passives/TGC DAC $\approx$ **€220–€320** |
| **64×1 1–3 Piezocomposite + flex** | Custom vendor RFQ (`~70 × 40 mm` + flex tail) $\approx$ **€300–€600** *(est.)* | Same $\approx$ **€300–€600** *(est.)* |
| **Enclosure + Al lid + Pod + 12 V LiFePO4** | ASA/CNC shell, Al cooling lid, `Cudy TR3000`, 192 Wh LiFePO4 $\approx$ **€200–€280** | Same $\approx$ **€200–€280** |
| **Total 64-ch 2-Way HD System (est.)** | **~€1,525–€2,100** *(comparable to 128-ch baseline, 10× finer range!)* | **~€1,785–€2,735** *(zero BGAs anywhere!)* |

---

## 7. 100 % Open-Source / Zero-NDA Stacks & **Favourite Hybrid (`5×32` 3-D FDM-MIMO)**

To eliminate **both** TI MySecure NDAs (`AFE5832LP`/`TX7332`) **and** proprietary Xilinx/AMD Vivado (`Zynq-7020`),
pair **`TI AFE5809ZCF`** (`1.0 mm` BGA, public register map, on-chip digital I/Q demodulator) — or Zero-BGA
**`ADI AD9273`** TQFP — with **Lattice `ECP5` (`LFE5U-45F` / `LFE5U-85F`, 100 % open-source `Yosys + nextpnr-ecp5 +
Project Trellis`)** streaming decimated wideband I/Q over **`1000BASE-T` UDP** to an open-source C++20/Vulkan/WebGPU
host (`Raspberry Pi 5` / `Orange Pi 5 RK3588` / Android tablet):

| Layer | **Open Stack 1 (FAVOURITE): `5×32` 3-D Wideband FDM-MIMO** (`docs/mimo-virtual-array.md`) | **Open Stack 2: `64-ch` 2-Way Phased TX+RX** |
| --- | --- | --- |
| **RX Front End** | **`4× TI AFE5809ZCF`** (`32 ch`, `1.0 mm` BGA, `16` LVDS pairs, on-chip DDC) *or Zero-BGA `4× AD9273` TQFP* | **`8× TI AFE5809ZCF`** (`64 ch`, `1.0 mm` BGA, `32` LVDS pairs) *or Zero-BGA `8× AD9273` TQFP* |
| **TX Front End** | **`5× MD1213 + TC6320`** (`±100 V`, QFN/SOIC, ~$15 total, **zero T/R switches!**) | **`8× STHV800`** (QFN, `±90 V` + built-in T/R) *or* **`8× HV7351`** (QFN, on-chip TX BF) |
| **FPGA (100 % OSS)** | **Lattice `ECP5` (`LFE5U-45F/85F`)** — bare `0.8 mm` BGA on 8L Free-POFV or CERN-OHL `ButterStick`/`ULX4M` | **Lattice `ECP5` (`LFE5U-85F`, `156` DSPs)** — `Yosys + nextpnr-ecp5` |
| **Heavy DSP & UI** | `1000BASE-T` UDP $\rightarrow$ **C++20 / Vulkan / WebGPU** (Pi 5 / RK3588 / Android) | Same (`1000BASE-T` UDP $\rightarrow$ C++20 / Vulkan / WebGPU) |
| **Imaging Result** | **`128` virtual ch (`0.74°`)**, **`~0.95–1.78 cm` range**, **`20–25 fps`**, **true 3-D fish depth (`TX5`, post-MTI)** | **`64` 2-way ch (`~0.9°` / `0.7°` F-DMAS)**, **`~0.4 cm` range**, **`−45 to −55 dB` sidelobes**, **tiny `~115 mm` head** |
| **NDAs / Closed Tools** | **ZERO** | **ZERO** |
| **Power & Cooling** | `~12–16 W` (Al rear cooling lid, `12–16 h` on 192 Wh LiFePO4) | `~18–25 W` (Al rear cooling lid, `8–10 h` on 192 Wh LiFePO4) |
| **Est. Hardware BOM** | **~€1,200–€1,650** *(est., ex-VAT)* | **~€1,850–€2,600** *(est., ex-VAT)* |

---

## 8. Verified Sources

- TI `AFE5809ZCF` full public datasheet (`SLOS738E`, complete SPI register map & digital I/Q demodulator): https://www.ti.com/lit/ds/symlink/afe5809.pdf
- TI `AFE5832LP` product & datasheet (`SBAS959`): https://www.ti.com/product/AFE5832LP and https://www.ti.com/lit/ds/symlink/afe5832lp.pdf
- TI `AFE5818` datasheet (`SBASB10`): https://www.ti.com/lit/ds/symlink/afe5818.pdf
- TI `TX7332` product & datasheet (`SBOS975`): https://www.ti.com/product/TX7332 and https://www.ti.com/lit/ds/symlink/tx7332.pdf
- TI `SBOA361` Smart Ultrasound Probes (`TX7332` + `AFE5832LP`) & TI Store pricing reference: https://www.ti.com/lit/an/sboa361/sboa361.pdf and https://e2e.ti.com/support/site-support-group/site-support/f/site-support-forum/1297184/ti-email-ordering-tx7332-and-afe5832lp-for-smart-ultrasound-probes
- ADI `AD9273` (100-TQFP & 144-BGA), `AD9279`, `AD8334`, and `TI ADS5294`: https://www.analog.com/en/products/ad9273.html, https://www.analog.com/en/products/ad9279.html, https://www.analog.com/en/products/ad8334.html, and https://www.digikey.com/en/products/detail/texas-instruments/ADS5294IPFP/2833245
- STMicro `STHV800` & Microchip `HV7350`/`HV7351` & `MD1213`/`TC6320` (`AN-H53`): https://www.mouser.com/new/stmicroelectronics/stmicro-sthv800-ultrasound-pulser/, https://www.microchip.com/en-us/product/hv7351, and https://ww1.microchip.com/downloads/en/Appnotes/AN-H53.pdf
- Lattice `ECP5` family & open-source `ButterStick` (CERN OHL v1.2): https://www.latticesemi.com/en/Products/FPGAandCPLD/ECP5 and https://github.com/butterstick-fpga/butterstick-hardware
- JLCPCB Free Via-in-Pad POFV (6–20 layers) & BGA guidelines: https://jlcpcb.com/news/free-via-in-pad-6-20-layer-pcbs-pofv and https://jlcpcb.com/help/article/bga-design-guidelines---pcb-layout-recommendations-for-bga-packages
- FPGA SOMs (`ALINX M7020`, `MYIR Z-turn V2`, `Trenz TE0716`): https://www.fpgapro.com/product-detail/soc-modules/zynq-7000-soc/m7020-som-with-amd-zynq-7000-soc-xc7z020, https://www.myirtech.com/list.asp?id=708, and https://www.trenz-electronic.de/SoM-Modul-mit-AMD-Zynq-7020-1C-1-GByte-DDR3L-32-MByte-Flash-4-5-x-6-5-cm/TE0716-01-61C32-A
