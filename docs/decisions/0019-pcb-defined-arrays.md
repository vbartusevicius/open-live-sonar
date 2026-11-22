# 0019. PCB-defined arrays: PVDF-on-PCB receive candidate, FR4 as the PZT matching layer

- Status: Proposed as the fallback (PVDF film on the module pads) if the vendor plate fails at G1
- Date: 2026-11-15
- Amends: 0018 (adds two candidates; the diced PZT comb stays the baseline until G1)

## Context

Owner question 2026-11-15: why not plain glass-fibre (FR4/textolite) PCB, diced if needed? FR4 is **not
piezoelectric**, so it cannot convert between voltage and sound. But a PCB can do two transducer jobs
(`tools/acoustics/array_budget.py`, `docs/acoustics.md` §13):

1. **Carrier and electrode pattern for a piezo film.** PVDF bonded onto PCB pads gives an array whose elements are
   defined by the copper. PVDF has low lateral coupling (kerfless arrays work), Z ≈ 4 MRayl (close to water),
   d33 ≈ −33 pC/N, g33 ≈ −0.33 V·m/N, kt ≈ 0.12–0.14 (TE datasheet). Precedents: PVDF linear arrays on PCB for
   underwater use (IEEE ICSENST 2015, ICCSCE 2017), PSU PCB-PVDF matrix arrays, and JASA 1977 PVDF arrays at
   0.3–1 MHz noting "low cross-talk … and low cost". Film: ≈ $225–300 per 210 × 280 mm sheet (piezopvdf.com),
   ≈ 20 segments per sheet.
2. **λ/4 matching layer for PZT.** FR4 Z ≈ 5.5–6.7 MRayl against the ideal 4.2–7.0 for PZT → water. λ/4 at 500 kHz
   is 1.5–1.8 mm, so a standard 1.6 mm board is close. Its copper can also route the element electrodes, and
   milled slots between columns limit crosstalk.

## Decision

- **Candidate R (receive): PVDF-on-PCB.** 110 µm PVDF (or 2 stacked layers in series) bonded onto the front-side
  pads of the 32-ch module PCB. Rows are pads, so row switching stays on the same board. The film's continuous
  outer electrode is the grounded, water-side shield. LNAs sit directly behind each pad. **Receive only**: the
  separate PZT TX element stays (PVDF is a weak transmitter).
- **Candidate M (matching): diced PZT comb bonded onto a 1.6 mm FR4 board** that is the matching layer and the
  interconnect, with milled slots between columns.
- G1 compares the baseline (0018), R and M on the same tank and lake set-up: SNR on the 38.1 mm sphere at 5–30 m,
  crosstalk, element uniformity, temperature drift.

## Consequences

- If R wins, the acoustic segment and the electronics module become **one PCB** made entirely by the PCB fab and
  the pipeline. Segment cost drops from ≈ €105–360 to ≈ €30–45 (est.), and the flex plus a B2B connector disappear.
  The price: the module board is inside the potted acoustic stack, so it is not repairable.
- PVDF per-row elements are ≈ 25 pF (110 µm, |Z| ≈ 13 kΩ at 500 kHz). The LNA must be right at the pad with a
  low-current-noise (CMOS/JFET-input) op-amp, because the bipolar OPA2836's current noise would dominate. The
  front-end BOM changes for candidate R.
- PVDF open-circuit sensitivity ≈ −209 dB re 1 V/µPa (110 µm) or −203 dB (2 layers), below resonance. A resonant
  PZT element is expected to be roughly 10–20 dB more sensitive (est., to be measured). Whether that matters depends
  on river ambient noise (flow, gravel), which may dominate anyway at 500 kHz.
