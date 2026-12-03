# Gate G0/G1 RFQ & Minimal Bench Procurement Pack — Open Live Sonar

- **Date:** 2026-12-03
- **Hard Spend Rule (ADR-0005):** **DO NOT order full 32-ch, 64-ch, or 128-ch PCBAs or machined housings yet.** Only spend on (a) Gate-G0 vendor quotes (free) and (b) minimal Gate-G1 bench validation items (`~EUR 450–650`).

---

## 0. Mandatory Branch Freeze Decision (Before Buying Bench Parts)

Recent commits introduced two parallel digital twins. Freeze **ONE** architecture for Gate G1 before spending:

| Option | Transducer Front | Upfront Acoustic Cost | Physics Risk | Best Gate-G1 Path |
| --- | --- | ---: | --- | --- |
| **Branch A (`v2-1row-120deg-32ch`)** | Custom vendor diced `32×1` PZT-5A plate + PZT-4 TX strip (`docs/rfq-array-plate.md` v7) | `EUR 110–250` quote + 4–8 wk LT | Lower RX noise (higher PZT sensitivity); vendor dicing/kerf quality risk | Send RFQ to 4 piezo vendors today; buy 6 loose bench PZT elements + NanoVNA/AD2 |
| **Branch B (`ADR-0039 4×64 PVDF FDM-MIMO`)** | Off-the-shelf `110 µm` metallized PVDF (`TE 11031469-00`, `~EUR 40`) + 4 stock PZT-4 TX strips (`docs/rfq-mimo-4x64-front.md`) | `~EUR 80–120` off-the-shelf (0 custom RFQ) | Higher RX loss (PVDF `g33`/capacitance) + simultaneous 4-band TX-to-RX structural isolation (`> 50 dB` moat) unproven | Order `TE 11031469-00` + stock PZT-4 strips (or salvaged `455/800 kHz` transducer) immediately for 2-ch tank echo test |

**Recommendation:** Send the Branch A piezo RFQ **today** (takes 10 minutes, zero cost, reveals real lead time & MOQ) while running a low-cost Branch B PVDF vs loose-PZT 2-channel comparison on the bench!

---

## 1. Ready-to-Send Piezo Vendor RFQ Email (Branch A — `docs/rfq-array-plate.md` v7)

**Recipients:** Smart Material, TJ Piezo, Sparkler Ceramics, Blatek / Precision Acoustics
**Attachments:** `docs/rfq-array-plate.md` + `build/drawings/` concept & RFQ drawings (`python3 tools/drawings/stake_head.py`)

> **Subject:** RFQ: 512 kHz 32x1 Flat Diced PZT RX Array Plate + PZT-4 CHIRP TX Strip (Prototype Qty 3+2)
>
> Hello,
>
> We are requesting a budgetary quotation and lead-time estimate for a prototype run of flat, uniform-thickness (`6.80 mm ± 0.05 mm`) underwater ultrasound array plates (no housing, no wires, no stepped PU):
>
> 1. **3 pcs — 32×1 RX Array Plate (`51.68 × 57.20 × 6.80 mm`, R2 corners):** PZT-5A or PZT-4 (`512 kHz ± 10 kHz`), 32 cols × 1 row at `1.49 mm ± 0.01 mm` pitch, `0.20 mm` void-free kerf fill, `1.50 mm` co-diced conductive λ/4 matching layer (`0.20 mm` uncut common-ground web), `1.00 mm` continuous soft Rho-c PU front face, 32 back Ni/Au element spots + 4 back ground pads.
> 2. **2 pcs — Separate TX Projector Strip (`5.50 × 57.20 × 6.80 mm`):** PZT-4 or PZT-8 (`512 kHz`, water-loaded `Q <= 12`, `>= 43 kHz` `-3 dB` BW, rated `50–200 Vpp` `1.5 ms` CHIRP at 3% duty).
> 3. **6 pcs — Loose single test elements** from the same wafer/lot for single-channel bench impedance & crosstalk verification.
>
> Please include per-element test data (`C @ 1 kHz`, `tan δ`, `fr/fa`, `|Z|`), NRE/tooling breakdown, lead time to Lithuania (EU), and budgetary pricing at **qty 5 / 25 / 100** (plus budgetary feasibility for a follow-on `128×1` `194.72 × 57.20 mm` plate).
>
> Detailed drawing and specification attached.

---

## 2. Minimal Gate-G1 Bench Procurement List (2–4 Channel Validation Only)

| Item | Purpose (Gate G1 Criterion) | Source | Est. Cost (EUR) |
| --- | --- | --- | ---: |
| **NanoVNA-H4** (`50 kHz–1.5 GHz`) | Measure PZT/PVDF `|Z|(f)`, `fr/fa`, `Q <= 12`, matching-layer effect | AliExpress / EU shop | 65–85 |
| **Analog Discovery 2 / 3 (or 2-ch USB scope + AWG)** | Drive CHIRP bursts, capture TX->RX recovery (`<= 50 µs`), crosstalk (`<= -30 dB`), Neris echo SNR | Used EU / Digilent | 250–380 |
| **`38.1 mm` Tungsten Carbide calibration sphere** | Standard acoustic target strength reference (`TS ≈ -39 dB`) at 15 m | Specialty / AliExpress | 35–50 |
| **Bench acoustic samples** (loose 500 kHz PZT-4/5A bars/discs + `110 µm` `TE 11031469-00` PVDF sheet + salvaged `455/800 kHz` transducer) | Direct side-by-side PZT vs PVDF SNR & crosstalk proof before full array spend | Mouser / DigiKey / Steminc / eBay | 80–120 |
| **2–4 ch AFE + HV pulser breadboard/proto parts** (`OPA2836`, `CBT3253`, `ADS131M08` eval/breakout, `MD1213`, `±110 V` OVP + bleed) | Verify `<= 50 µs` recovery, phase drift `<= 5°` across `5–25 °C`, and HV safety | Mouser / DigiKey / TME | 70–110 |
| **Total Gate-G1 Spend** | Retires 80% of project physics risk before any full-head order | — | **~EUR 500–745** |
