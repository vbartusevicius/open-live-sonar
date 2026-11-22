# 0026. Finished vendor PZT plate: co-diced conductive matching, soft PU face, one-piece 128-ch dicing

- Status: Accepted (consolidated from 0018, 0020, 0022, 0026, 0027; confirm crosstalk & directivity at G1)
- Date: 2026-11-21

## Context

1. **Why off-the-shelf SMD parts and undiced plates fail:**
   - Audio piezo buzzers (bending mode, kHz), air-coupled MEMS/PMUTs (blocked by water/resin, no raw phase), and Class II
     MLCCs (uncontrolled DC-bias piezo drift) cannot form a 512 kHz water phased array.
   - Undiced monolithic PZT with patterned electrodes couples strongly laterally, ruining beamforming.
   - Hand-placing or SnBi-reflowing 32–128 discrete PZT bars risks depoling above ~180 °C and manual casting voids.
2. **Why continuous stiff front layers (FR4, SLA) fail:** A stiff continuous front board (`FR4` `E ≈ 20 GPa`) or bonded
   `SLA` cap (`E ≈ 2.5 GPa`) carries lateral guided waves across elements: published comparisons show **+14 dB worse
   crosstalk** and element −6 dB acceptance shrinking from `±35°` to `±22°`, unacceptable for a `120°` (`±60°`) fan.

## Decision

1. **Buy a uniform, flat (`6.80 mm`) finished diced plate from a piezo vendor (`docs/rfq-array-plate.md` v7):**
   - **`1.00 mm` continuous soft `Rho-c` polyurethane water face** (`Z ≈ 1.5 MRayl`, low shear modulus passes negligible
     lateral wave and insulates the front ground from water).
   - **`1.50 mm` electrically conductive `λ/4` matching layer** (`Ag/W`-loaded epoxy, `Z ≈ 5–7 MRayl`), bonded before
     dicing and **co-diced from the back** through the full `4.30 mm` PZT and `≥ 85 %` of the matching layer, leaving a
     `≤ 0.20 mm` uncut conductive web that serves as the continuous common front ground.
   - **Void-free soft kerf fill**, `R 2.00 mm` rounded outer corners, solid inactive border (`2.00 mm` L/R, `3.60 mm`
     T/B), Ni/Au back element contact spots (`0.90 × 3.00 mm`), and back gold ground pads (`< 1 Ω` to front ground).
   - **Piezo grade:** `PZT-5A` or `PZT-4` for RX (`32 × 1` `51.68 × 57.20 mm` or `128 × 1` `194.72 × 57.20 mm`);
     low-loss **`PZT-4` / `PZT-8` (`tan δ ≤ 0.4 %`)** for the separate `5.50 × 57.20 mm` CHIRP TX strip.
2. **128-ch front as one continuous piece:** For the 4-slot 128-ch head, the vendor bonds 1–4 sub-plates onto one
   continuous matching sheet + soft PU face and dices all `127` column kerfs in a single saw setup (`1.49 mm` pitch
   maintained across module boundaries with zero dead gap), while electronics stay `4 × 32-ch` plug-in modules.
3. **Never** bond any stiff continuous layer (`FR4`, `SLA`) across elements, and **never** subject PZT to `245 °C` reflow.

## Consequences

- Nearest-neighbour crosstalk target `≤ −30 dB` (residual coupling calibrated via mutual-coupling matrix in `dsp/`).
- Because the thin `0.20 mm` matching web has low bending stiffness, rear `SUS304` support ribs + Hard-PU bezel potting
  (ADR-0035) carry the 5 m hydrostatic load in compression.
