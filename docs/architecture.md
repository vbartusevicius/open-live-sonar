# System architecture (`4×64` MIMO primary; legacy `v2-1row-120deg` fallback)

Status: consolidated 2026-12-26. The **`4×64` wideband FDM-MIMO head is primary** (ADR-0039/0040); the legacy modular
`32/64/128`-channel PZT Stake head documented in most of this file is the fallback, and the castable **Float** puck is
secondary. No physical hardware is built or bench-validated. Exactly one measurement-first MIMO PCB set may be ordered
before Gate-G1 data only after electrical, assembly, supply, firmware and owner-safety gates pass.

## 1. Product family

| Head | Configuration | Status |
| --- | --- | --- |
| **`4×64` MIMO head** | `64×` PVDF-on-PCB RX + `4×` corner PZT-4 TX, simultaneous `400–795 kHz` FDM CHIRPs, ECP5 in-head DDC, Cat6 to the dry side, `12 V` from a bought LiFePO4 pack (ADR-0042) | **Primary** |
| **Legacy Stake head** | **512 kHz, 120° fan**, modular `32 → 64 → 128` ch on stake / pole / boat clamp; potted Cat6 to the dry side | Fallback |
| **Float puck** | Castable Ø ≈ 78 mm, ≤ 150 g, `16 → 32` ch ~512 kHz ±30° down-looking fan, Li-ion + Qi, Wi-Fi raw I/Q to phone WASM | Secondary (P2) |

## 2. Primary `4×64` MIMO architecture

See ADR-0039 and `docs/mimo-virtual-array.md` for the authoritative primary array, band plan, AFE/ADC, ECP5 DDC,
3-D interferometric processing, safety requirements, and phase-0 simulation evidence. This file does not repeat those
numbers because the primary PCB implementation is still under audit and no measured hardware exists.

## 3. Legacy fallback Stake head: end-to-end block diagram

The wader-pocket pod in this drawing, with its PoE and power bank, was dropped by ADR-0042.

```text
 WET STAKE HEAD (5 m FDM ASA / ASA-CF shell, SUS304 L-bezels)          CABLE (5–10 m)    WADER-POCKET POD              PHONE / TABLET
┌──────────────────────────────────────────────────────────────────┐  Potted Cat6 FTP  ┌──────────────────────────┐   ┌────────────────┐
│ RX plate: 1–4 slots × 32 col × 1 row (50 mm, 512 kHz, 1.49 mm)   │  (T568B; shield   │ Splash-proof ASA pod     │   │ Android app    │
│   1.0 mm soft PU + 1.5 mm diced conductive λ/4 + 4.3 mm PZT      │   grounded at     │  • CH224K 12V USB-C PD   │   │ (Capacitor +   │
│   └► rx-front-32: 32+4 pogo pins → R_prot+BAV99 → 2× OPA2836     │   dry pod ONLY)   │    trigger + PoE tee     │   │  WASM dsp/)    │
│   └► rx-adc-32 (J2 100P): 16× CBT3253 Tayloe → 8× ADS131M08      │                   │  • Naked MT7981 AX3000   │ ► │ TVG, CFAR,     │
│ TX strip (PZT-4, 5.5×57.2 mm) ◄─ tx-board ◄─ J10 50–200 Vpp     │  1000BASE-T UDP   │    OpenWrt AP bridge +   │5G │ tracking, map, │
│ ECP5 Carrier (70.1×72.8 mm rect, J1 50P stacker):                │ ════════════════► │    internal FPC antennas │Wi │ ±0.1° level &  │
│  • Colorlight i9 v7.2 (LFE5U-45F, 8 MB SDRAM) + 64 MB HyperRAM   │  + 12–24 V PoE    │  (ESP32-P4 optional)     │Fi │ compass, raw/  │
│  • 16.384 MHz TCXO + LVC74 /2 & LO retimer + 27 Ω star fan-out   │                   │         ▲                │ 6 │ beam recording │
│  • +5V_ANA TPS7A2045 LDO (>67 dB @ 2 MHz), REF3025+OPA320 VCM    │                   │   74–99 Wh PD bank       │   └────────────────┘
│  • 2.048 MHz PLL-synced LMR14030 bucks, G2474CE GbE PoE xfmr     │                   └──────────────────────────┘
│  • LM5001 75V flyback + MD1213 + ±110V TLV1702 HW OVP + Q≤12     │
│  • ICM-42688-P (32.768 kHz CLKIN), MMC5983MA, J7 NTC, J8 Cu foil │
└──────────────────────────────────────────────────────────────────┘
```

## 4. Core subsystems (legacy fallback Stake head)

### Acoustic front & 5 m cartridge seal (ADR-0023/0026/0034/0035, `docs/rfq-array-plate.md`)
- **Uniform `6.80 mm` vendor plate:** `1.00 mm` continuous soft `Rho-c` PU + `1.50 mm` co-diced conductive `λ/4` matching
  (`0.20 mm` common ground web) + `4.30 mm` kerf-filled PZT (`51.68 × 57.20 mm` for 32 ch; one-piece `194.72 × 57.20 mm`
  for 128 ch) + separate `5.50 × 57.20 mm` low-loss **PZT-4** TX strip.
- **L-shaped `SUS304` bezels + `1.00 mm` Shore-D 80 Hard-PU fill:** Locks the ceramic in shear without clamping preload,
  isolates perimeter ground (`≥ 100 MΩ @ 500 VDC`), and seals radially via a `2.50 mm` O-ring into the sanded FDM `ASA`
  (`32-ch`) / `ASA-CF` (`128-ch`) shell bore.
- **Spring-pin & rib load path:** `32` signal + `4` ground gold spring pins (`3.30 mm` working height) contact the back
  Ni/Au pads; element ends rest via `0.30 mm` RTV on `SUS304` ribs (`−48 dB` rib crosstalk).

### Split 32-ch receive module (`rx-front-32` + `rx-adc-32`, ADR-0034)
- **`rx-front-32` (`47.3 × 75.0 mm`, 4 layers):** Spring pins → `10 nF` C0G + `100 Ω` `R_prot` + `BAV99` clamp → Stage 1
  `OPA2836` (`+20 dB`) → Stage 2 `OPA2836` (`+20 dB` 2nd-order MFB LPF `< 700 kHz`) + `68 Ω` `R_tay` at `2.50 V` `VCM`.
- **`rx-adc-32` (`47.3 × 75.0 mm`, 4 layers, `3.0 mm` `J2` B2B):** `16 × SN74CBT3253` quadrature Tayloe commutators →
  `8 × ADS131M08` (`32 kSPS`, `PGA=1`, `Global-Chop` disabled, `8` parallel `DOUT` lanes read in `14.6 µs` at `16.384 MHz`
  `SCLK`) → `50-pin` `J1` (`12.0 mm` stacker, `27` interleaved `GND` pins).

### ECP5 Carrier (`carrier`, `70.10 × 72.80 mm` pure rectangle, ADR-0021/0035/0036/0037)
- **FPGA + Dual Memory:** `Colorlight i9 v7.2` (`LFE5U-45F-6BG381C`, `67.6 × 35.5 mm`) in a **`TE 1827341-4` `8.0 mm`
  Standard-Key DDR2-200 socket (`J5`)** (`MP1/MP2` spring-latch tabs soldered to `GND`, FPGA facing `+Z` toward lid,
  `4.3 mm` clear beneath bottom SMDs; `Pin 41` open; `Pin 89/91` = dedicated `PCLKT2_0/1` global clocks) + **`64 MB`
  (`2 × 32 MB`) `3.3 V` `HyperRAM` (`U20, U21`)** on `12` consecutive SODIMM pins (`57..70`) + `22 Ω` `HR_CK` damper.
- **Coherent Clock Star (`F.Cu`):** Dedicated LDO `U30` + `16.384 MHz` TCXO `Y1` → hardware `SN74LVC74A` `/2` `8.192 MHz`
  `CLKIN` divider & crystal-edge `LO_S0/S1`/`SYNC` retimers (`U31, U32`) → `SN74LVC125A` buffers + `27 Ω` source
  terminations (`Quiet` `3W` crosstalk class).
- **Quiet Analog & Synced Power:** `LMR14030` `+5V` / `+3V3` bucks (`U40, U41`: `1.9 MHz` `RT` autonomous startup +
  `100 pF` AC-coupled `2.048 MHz` PLL lock), `TPS7A2045` ultra-low-noise `+5V_ANA` LDO (`U42`, `> 67 dB` @ `2 MHz`), and
  `REF3025` + `160 Hz` RC + `OPA320` + `10 Ω` `R_iso` `VCM_OUT`.
- **Controlled `50–200 Vpp` CHIRP TX Pulser:** `LM5001` `75 V` flyback (`U61`) + `MCP4725` DAC (`U60`) + `DA2032` (`T2`)
  charging `30 µF / 250 V` per `±HV` rail (`99.8 kΩ` `< 5 s` bleed), `MD1213` (`U64`) + `250 V` `SOT-223` FETs (`Q1, Q2`)
  + `240 Ω` damping + `880 µH` `L602` (`Q = 11.8 ≤ 12`) → `J10` (`≥ 1.00 mm` HV clearance, `R609` single-point `TX_RTN`
  star tie, `TLV1702` independent `+110.3 V / −110.2 V` hardware OVP trip).
- **Sensors & Interlocks:** `ICM-42688-P` (`U50`, `32.768 kHz` TCXO/500 `CLKIN`), `MMC5983MA` (`U51`), `ADS1115` (`U52`),
  `J7` bezel NTC (`TDK B57861S0103F040` + `MG 8329TCM`), and `J8` `20 × 40 mm` internal top-wall Cu/Al capacitive
  submersion foil (`U53` Schmitt oscillator).

## 5. Software & gateware layering

```text
 fpga/ (ECP5 gateware: SPI capture, cal weights, CHIRP FIR, bistatic Fresnel-FFT, CF, 16–32 ping Doppler; cocotb vs dsp/)
        │ 1000BASE-T UDP (beam+Doppler frames 20–40 Mbit/s, or 24-bit raw I/Q 197 Mbit/s)
        ▼
 Wi-Fi router as AP bridge (model open, ADR-0042; or optional bank/ ESP32-P4 recorder)
        ▼ 5 GHz Wi-Fi 6, versioned binary protocol (docs/protocol.md)
 app/ (TypeScript + Capacitor Android): dsp/ in WASM for TVG, clutter, IMU stabilisation, CFAR, tracking, WebGL2 UI
 dsp/ (pure portable C++20): golden reference for fpga/, native tools/replay & sim/, and WASM for app/ & Float
```

## 6. Repository & `build/` layout

| Path | Contents |
| --- | --- |
| `docs/`, `docs/decisions/` | Architecture, physics, RFQ, build plan, requirements, risks, and consolidated ADRs |
| `tools/` | `acoustics/array_budget.py`, `drawings/*.py` (MIMO & FPGA SVGs), `check_docs.py`, `package_release.py` |
| `mechanical/` | CadQuery parametric `4×64` head enclosure |
| `hardware/pipeline/` | Schematic-as-code, OR-Tools CP-SAT placers, FastRoute 0.1.14 + `clean_tracks`, fab/view exporters |
| `build/` *(git-ignored)* | `pcb/mimo-4x64/<board>/` (4x64 boards, + `fab/`), `pcb/mimo-4x64/views/<board>/`, `mechanical/mimo-4x64/`, `drawings/fpga/` |
| *Planned (create on start)* | `spec/`, `bench/`, `dsp/`, `fpga/`, `app/`, `sim/`, `bank/`, `puck/`, `test-data/` |
