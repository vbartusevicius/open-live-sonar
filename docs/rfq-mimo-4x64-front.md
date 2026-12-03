# Acoustic Front Spec — `4×64` Corner-Symmetric Wideband FDM-MIMO (ADR-0039)

Clean-sheet, **zero-custom-RFQ** acoustic front cartridge for the **`4×64` Corner-Symmetric Wideband Simultaneous
FDM-MIMO** Stake head (`build/drawings/mimo-4x64/front-mimo-4x64.svg`, `build/mechanical/mimo-4x64/`).

## 1. Acoustic Cartridge Architecture (`116 × 106 × 10.5 mm` Field-Swappable Cartridge)

All acoustic elements mount onto one **laser-cut `3.0 mm` `6061-T6` aluminum (or `SUS304`) datum carrier plate**
(`±0.03 mm` symmetry, `datum-plate-mimo-4x64.step`) with **`5.0 mm` soft Shore-A 40 PU acoustic decoupling moats**
isolating every TX strip from the RX array (`> 50 dB` structural isolation, mandatory for simultaneous 4-band TX/RX)
and **`4.0 mm` syntactic hollow-glass-microsphere PU foam backing** (`Z ≈ 0.6 MRayl`, pushes `> 85 %` of TX energy
forward while supporting `≥ 10 m` hydrostatic load).

| Element | Qty | Position `(x, y)` mm | Active Size `(w × h)` mm | Frequency Band (`4 × 95 kHz`) | Material & Source |
| --- | :---: | --- | --- | --- | --- |
| **RX Array (`64×1`)** | `1` | `(0.0, 0.0)` | `95.36 × 50.0` (`1.49 mm` pitch, `1.30 mm` pad) | `100 kHz–5 MHz` flat RX | Off-the-shelf **`110 µm` metallized PVDF** (`TE 11031469-00`, `~€40`) bonded to JLCPCB front electrode PCB |
| **`TX_TL`** | `1` | `(-47.68, +40.0)` | `2.8 × 20.0` (`±50°` horiz, `7°` vert) | `400–495 kHz` (`f_c = 447.5 kHz`) | Stock **PZT-4** thickness-mode strip (`t ≈ 4.6 mm`, Steminc / Zibo Yuhai) |
| **`TX_BL`** | `1` | `(-47.68, -40.0)` | `1.7 × 20.0` (`±50°` horiz, `5°` vert) | `700–795 kHz` (`f_c = 747.5 kHz`) | Stock **PZT-4** strip (`t ≈ 2.8 mm`) — Left mean = **`597.5 kHz`** |
| **`TX_BR`** | `1` | `(+47.68, -40.0)` | `2.3 × 20.0` (`±50°` horiz, `6°` vert) | `500–595 kHz` (`f_c = 547.5 kHz`) | Stock **PZT-4** strip (`t ≈ 3.8 mm`) |
| **`TX_TR`** | `1` | `(+47.68, +40.0)` | `1.9 × 20.0` (`±50°` horiz, `5.5°` vert) | `600–695 kHz` (`f_c = 647.5 kHz`) | Stock **PZT-4** strip (`t ≈ 3.2 mm`) — Right mean = **`597.5 kHz`** |
| **`TX_V0` *(Reserved)*** | `0..1` | `(+52.0, 0.0)` | `2.1 × 20.0` (Vernier `y = 0` pocket) | `560–635 kHz` (optional `5×64`) | Reserved pocket on datum plate & `mimo-tx-4ch` PCB for Gate-G1 fallback |

## 2. PVDF-on-PCB Receive Bonding Procedure (No Pogo Pins, No Reflow on Piezo)

1. **Front electrode PCB (`101.4 × 56.0 × 1.6 mm`, 4-layer ENIG JLCPCB):** `64` front-side gold-plated copper strips
   (`1.30 × 50.0 mm` on `1.49 mm` pitch) with grounded guard ring on `F.Cu`, solid `GND` shield on `In1.Cu`, routing
   directly to two `40-pin` low-profile rear B2B headers mating into the `2×` `mimo-rx-32` cards (or direct rear-side
   assembly on a single integrated PCB).
2. **PVDF bonding (`60 °C` max — never solder reflow on PVDF!):** Cut one `99 × 54 mm` sheet of `110 µm` metallized
   PVDF (`TE 11031469-00`). Strip/etch the back-side metallization only at the perimeter (`2 mm` margin), bond onto the
   ENIG pad face under `0.5 kg/cm²` vacuum/flat-plate pressure using ultra-thin (`< 15 µm`) low-viscosity epoxy (or
   3M `9703` Z-axis anisotropic conductive tape). Wrap the continuous water-side metallized face around the perimeter
   onto the PCB `GND` guard tabs with conductive silver epoxy (`MG Chemicals 8331D`, cured at `25–50 °C`).
3. **Waterproof acoustic window:** Cast a continuous **`1.0 mm` Rho-c acoustic polyurethane** (`Z ≈ 1.5 MRayl`, Shore-A
   70–80, e.g., `Smooth-On Clear Flex 50/95` degassed in vacuum) flush across the PVDF face and all `4` PZT-4 TX strips.

## 3. TX Strip Matching & Thermal Rules

- Never exceed `80 °C` during PZT-4 bonding or lead attachment (use `Sn42/Bi58` `138 °C` low-temp solder with `< 2 s`
  iron dwell on the silver electrode tab, or silver conductive epoxy).
- Optional `λ/4` matching layer on each PZT-4 TX strip (`~1.0–1.5 mm` alumina-loaded epoxy, `Z ≈ 5–6 MRayl`) broadens
  each strip's fractional bandwidth to comfortably cover its `95 kHz` LFM CHIRP (`Q_loaded ≤ 4–5`).
- Day-1 bench bring-up alternative: connect a salvaged `455/800 kHz` marine side-scan transducer (`Garmin GT52HW-TM`
  or `Lowrance TripleShot`, `docs/repurposed-piezo-photos.md`) to `TX_TL` / `TX_BL` channels before slicing stock PZT-4.
