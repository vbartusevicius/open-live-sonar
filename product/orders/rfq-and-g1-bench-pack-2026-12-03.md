# Gate G0/G1 RFQ & Minimal Bench Procurement Pack — Open Live Sonar

- **Date:** 2026-12-03
- **Hard Spend Rule (ADR-0005):** **DO NOT order full 32-ch, 64-ch, or 128-ch PCBAs or machined housings yet.** Only spend on (a) Gate-G0 vendor quotes (free) and (b) minimal Gate-G1 bench validation items. **Status 2026-12-26: FIX-FIRST — the pack is incomplete; realistic total is about EUR 700–950 (est.), not the earlier EUR 450–650.**

---

## 0. Locked Branch Decision (Owner Decision — 2026-12-03)

**LOCKED:** **Branch B (`ADR-0039 4×64` off-the-shelf PVDF + stock PZT-4)** is the **primary Gate-G1 bench path**. Send the **Branch A custom `32×1` PZT plate RFQ (`docs/rfq-array-plate.md` v7)** in parallel (zero cost) for lead-time, price, and performance comparison. Do **not** expand the digital twin or order full-head PCBAs/housings until Gate-G1 physical bench data is logged in `bench/results/`.

| Option | Status | Transducer Front | Upfront Acoustic Cost | Key Gate-G1 Risk to Measure |
| --- | --- | --- | ---: | --- |
| **Branch B (`ADR-0039 4×64 PVDF FDM-MIMO`)** | **PRIMARY (LOCKED)** | Off-the-shelf `110 µm` metallized PVDF (`TE 11031469-00`, `~EUR 40`) + stock PZT-4 TX strips (`docs/rfq-mimo-4x64-front.md`) | `~EUR 80–120` off-the-shelf (0 custom RFQ) | PVDF RX sensitivity/noise floor + simultaneous 4-band TX-to-RX structural isolation (`> 50 dB` moat) |
| **Branch A (`v2-1row-120deg-32ch`)** | **PARALLEL RFQ (FALLBACK)** | Custom vendor diced `32×1` PZT-5A plate + PZT-4 TX strip (`docs/rfq-array-plate.md` v7) | `EUR 110–250` quote + 4–8 wk LT (RFQ is free) | Vendor dicing/kerf quality, MOQ, real lead time, and cost vs Branch B |

---

## 1. Ready-to-Send Parallel Piezo Vendor RFQ Email (Branch A Fallback — `docs/rfq-array-plate.md` v7)

**Recipients:** Smart Material, TJ Piezo, Sparkler Ceramics, Blatek / Precision Acoustics
**Attachments (regenerated 2026-12-03):** `docs/rfq-array-plate.md` + `build/drawings/v2-1row-120deg/stake-head.svg` (and `build/drawings/mimo-4x64/` for Branch B reference)

> **Note (2026-12-27):** The Branch A `v2-1row-120deg` drawings (stake-head, array-plate, seal-section, front-128) are now archived in `archive/legacy-32-128ch-2026-12-27.zip` (ADR-0041); extract them from the ZIP to attach to the RFQ email.

> **CRITICAL LIVE PRICING CATCH (2026-12-03):** `docs/rfq-mimo-4x64-front.md` estimated TE `11031469-00` (110 µm 8"×11" Silver Ink PVDF) at `~€40`. Live distributor check shows Mouser `824-11031469-00` is **`$476.33` (only 1 in stock)** and EU Radiomag is **`€779.97`**! For Gate-G1 bench proof, **do NOT pay €450–€780 for one TE sheet** — source `110 µm` metallized PVDF from **PolyK Technologies** (`polyk-lab.com`, A4/smaller cuts ~$40–$90) or **PiezoTech / Arkema**, OR test `28/52 µm` Cu-Ni TE sheet (`1-1003702-7` / `2-1003702-7`) / salvaged `455/800 kHz` marine transducer (`GT52HW-TM` / `TripleShot`) first!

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

## 2. Minimal Gate-G1 Bench Procurement List (Locked Branch B Primary — 2–4 Channel Validation Only)

| Item | Purpose (Gate G1 Criterion) | Source | Est. Cost (EUR) |
| --- | --- | --- | ---: |
| **NanoVNA-H4** (`50 kHz–1.5 GHz`) | Measure stock PZT-4 TX & PVDF RX `|Z|(f)`, `fr/fa`, `Q <= 12`, matching-layer effect | AliExpress / EU shop | 65–85 |
| **Analog Discovery 2 / 3 (or 2-ch USB scope + AWG)** | Drive `400–800 kHz` CHIRP bursts, capture TX->RX recovery (`<= 50 µs`), moat isolation (`> 50 dB`), Neris echo SNR | Used EU / Digilent | 250–380 |
| **`38.1 mm` Tungsten Carbide calibration sphere** | Standard acoustic target strength reference (`TS ≈ -39 dB`) at 15 m | Specialty / AliExpress | 35–50 |
| **Branch B primary acoustic samples** (`110 µm` metallized PVDF sheet + stock `400–800 kHz` PZT-4 TX strips; plus loose 500 kHz PZT-5A disc for A/B reference) | Prove PVDF-on-PCB RX sensitivity, `400–800 kHz` TX BW, and TX-to-RX structural moat isolation (`> 50 dB`) | PolyK / PiezoTech / Arkema / Steminc; TE sheet is far above estimate | 80–120 (est.; TE 11031469-00 itself $476–€780, do not use at that price) |
| **HV supply for the ±100 V pulser** (isolated/adjustable bench HV source or explicitly designed HV supply section) | Powers the `50–200 Vpp` pulser; missing from the original kit | TME / Mouser / used bench supply | UNKNOWN |
| **QFN/X2QFN adapter boards or etched breakout carriers** for `ADS7046`, pulser/driver and fine-pitch AFE parts | Makes the 2–4 ch prototype physically buildable before custom PCBs; missing from the original kit | Adafruit / ProtoAdvantage / Schmartboard / PCBWay | UNKNOWN |
| **Water thermometer / temperature probe** | Speed-of-sound and temperature coefficient measurements | TME / local lab supplier | 15–30 |
| **Small test tank or controlled water column** | Repeatable tank measurements before river tests | Local / plastic tank | 40–80 |
| **Probe positioning fixture / clamp / ruler / absorbing backing** | Geometry control and repeatable TX-RX spacing in the tank | Local / printed + hardware | 25–60 |
| **2–4 ch Branch B AFE + HV pulser breadboard/proto parts** (`OPA2810`/`OPA2356` FET-input LNA, `ADS7046` breakout or AD2 direct capture, `MD1213` + `TC6320` pulser, `±110 V` OVP + `< 5 s` bleed) | Verify PVDF noise floor, `<= 50 µs` recovery, phase stability across `5–25 °C`, and HV safety | Mouser / DigiKey / TME / LCSC | 70–110 |
| **Total Gate-G1 Spend** | Retires 80% of project physics risk before any full-head order | — | **~EUR 700–950 (est.; excludes UNKNOWN-priced HV supply/adapters)** |
