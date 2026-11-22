# Acoustic stack & cartridge bezel architecture

Updated 2026-11-21 (ADRs 0019, 0023, 0026, 0034, 0035). Earlier concepts (continuous `FR4` front matching board,
`1 mm` bonded `SLA` cap, `96` SnBi-reflowed discrete PZT bars, and bare plate-edge O-rings) were retired after physics
and manufacturability analysis; their rationale is preserved in ADR-0026 and ADR-0035.

## 1. Active baseline: uniform `6.80 mm` vendor plate in `SUS304` `L`-bezel

```text
  WATER (Z = 0)
  ──────────────────────────────────────────────────────────────────────────────
  [SUS304 L-lip 1.0 mm] ◄── 1.00 mm continuous soft Rho-c PU water face (Z ≈ 1.5 MRayl, insulates front GND)
  [2.5 mm radial O-ring]    1.50 mm co-diced conductive λ/4 matching (Z ≈ 5–7 MRayl; ≤ 0.20 mm common GND web)
  [1.0 mm Hard-PU fill ]    4.30 mm diced & kerf-filled PZT (32 × 1 @ 1.49 mm pitch; Ni/Au back spots)
  ────────────────────────────────────────────────────────────────────────────── (Z = 7.80 mm)
          ▲ 0.30 mm RTV on SUS304 border ribs (−48 dB crosstalk)      ▲ 32 + 4 gold SMD spring pins (rx-front-32)
```

### Why this stack cannot be coupled or cracked by assembly

1. **Zero stiff continuous front layer (`≤ −30 dB` crosstalk, `±60°` element acceptance):** Co-dicing the conductive
   `Ag/W`-epoxy `λ/4` layer with the PZT and covering the water face with low-shear-modulus soft `Rho-c` PU eliminates
   lateral guided plate waves (`+14 dB` worse when continuous `FR4`/`SLA` spans elements).
2. **Zero clamping preload on ceramic:** Resting the soft PU rim on a flat `1.00 mm` `SUS304` `L`-lip and pouring
   Shore-D 80 Hard PU (`E ≈ 2,000 MPa`) into the `1.00 mm` rear perimeter channel locks the plate in shear (`> 20 kN`),
   isolates perimeter ground (`≥ 100 MΩ @ 500 VDC`), and puts the `2.50 mm` radial O-ring on a CNC `SUS304` outer groove.
3. **Zero heated back-face bonding:** `rx-front-32`'s gold spring pins contact the back Ni/Au electrodes at room
   temperature (air-backed elements, drop-in swappable modules, zero FR4/PZT thermal bow or PZT depoling).
4. **Seamless `128-ch` scale-up:** At `128 ch` (`194.72 × 57.20 × 6.80 mm`), the vendor bonds sub-plates onto one
   matching + soft-PU sheet and dices all `127` kerfs in one saw setup so inter-module joints are ordinary `0.20 mm`
   kerfs (`docs/rfq-array-plate.md` §3).

## 2. Fallback candidate: `110 µm` PVDF film on PCB pads (ADR-0019)

If piezo vendor quotes exceed budget or G1 crosstalk/uniformity fails, `110 µm` metallised PVDF film bonded at room
temperature (`≤ 80 °C`) onto `1.49 mm`-pitch PCB copper pads (`Z ≈ 4 MRayl`, no dicing) remains the low-cost (`~$15`
film/slot) receive fallback (`~10–20 dB` lower sensitivity, est.; TX remains a resonant `PZT-4` strip).
