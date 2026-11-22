# RFQ: finished 32-element × 1-row PZT array plate + CHIRP TX strip (v7, uniform flat stack)

Request for quotation, version 7 (2026-11-20; ADR-0018/0021/0023/0026/0027/0033/0034/0035). Send to: Smart Material,
TJ Piezo, Sparkler Ceramics, Blatek / Precision Acoustics. *(Outer metal bezel is made separately by us and is NOT in
scope.)*

## 1. What we need from the piezo vendor

A **flat, uniform-thickness (`6.80 mm`) diced piezoelectric RX array plate and separate TX projector strip**, each
comprising **`1.00 mm` continuous soft `Rho-c` polyurethane water face + `1.50 mm` co-diced electrically conductive
`λ/4` matching layer + `4.30 mm` diced & kerf-filled PZT** with **`R 2.00 mm` rounded outer corners**, gold element
contact spots on the back, and back gold ground contact pads connected to the front ground by your standard method. No
stepped PU, no datum notches, no wires, and no housing. *(Because we pot `1.0 mm` rigid polyurethane around the outer
edges in our bezel, standard `±0.10 mm` trimmed/cut PU outer edges are completely fine — no precision edge grinding of
the soft PU is needed.)*

## 2. Specification (32-ch RX plate + CHIRP TX strip)

| Parameter | Value |
| --- | --- |
| Piezo material | **RX plate:** PZT-5A (Navy II) or PZT-4 (Navy I); **TX strip:** **PZT-4 (Navy I) or PZT-8 (Navy III)** (`tan δ ≤ 0.4 %` at `1 kV/cm`) for `3 %`-duty `1.5 ms` CHIRP bursts up to `200 Vpp` |
| Mode / frequency | thickness/bar mode, **512 kHz ± 10 kHz** finished state; TX water-loaded **`Q ≤ 12`** (`−3 dB` BW **`≥ 43 kHz`** across `503–521 kHz` for `16.8 kHz` LFM CHIRP) |
| RX outer size & border | **`51.68 × 57.20 mm ± 0.10 mm`** (`47.68 × 50.00 mm` active + **`2.00 mm` Left/Right** & **`3.60 mm` Top/Bottom** solid inactive PZT border, **`R 2.00 mm` rounded corners**) |
| Uniform stack (`front → back`) | **`1.00 mm` continuous soft `Rho-c` PU** (`Z ≈ 1.5 MRayl`, full face, insulates front ground) + **`1.50 mm` conductive λ/4 matching** (`Z ≈ 5–7 MRayl`, `0.20 mm` uncut ground web; optional embedded Cu foil/mesh) + **`4.30 mm` PZT** (`~3.8–4.3 mm` to hit `512 kHz`) = **`6.80 mm ± 0.05 mm`**, back flatness `≤ 20 µm` |
| RX array & kerfs | **32 columns × 1 row**, pitch **`1.49 mm ± 0.01 mm`** (`≤ ± 0.02 mm` cumulative), active element `1.29 × 49.75 mm`; column kerf `0.20 mm`, border kerf `0.25 mm` cut `5.60 mm` from back (`0.20 mm` conductive web = common ground), void-free kerf fill |
| Back contacts & ground | **32 element gold spots `0.90 × 3.00 mm`** (`Ni ≥ 3 µm + Au ≥ 0.3 µm`, cols 1 & 32 shifted `0.10 mm` inward) + **4 back gold ground pads (`3.0 × 1.6 mm`)** on top/bottom borders (`2.30 mm` in from active L/R edges, centred `0.40 mm` in from top/bottom PZT edges; connect to front ground `< 1 Ω` by vendor's preferred method, keeping outer side edges insulated or ≥ 0.5 mm back from front PU face) |
| **Separate TX strip** | **`5.50 × 57.20 × 6.80 mm` uniform flat block** (`R 2.00 mm` corners, `2.00 mm` L/R & `3.60 mm` T/B inactive border, full-face `1.00 mm` soft PU), **`1.50 × 49.75 mm` centred PZT-4 bar**, `1` centre gold spot + **2 back gold ground pads** (`3.0 × 1.6 mm` at ends, front→back `GND` by vendor's method). Rated `50–200 Vpp`, `1.5 ms` `16.8 kHz` CHIRP |
| Quantity & test data | 3 RX plates + 2 TX strips + 6 loose elements; per-element `C` (`1 kHz`), `tan δ`, `fr/fa`, `|Z|`, TX sweep `450–580 kHz`, thickness map, crosstalk sample |

## 3. Follow-on option: 128-ch one-piece RX plate (`194.72 × 57.20 × 6.80 mm`, ADR-0027/0033/0035)

- **`194.72 × 57.20 × 6.80 mm ± 0.10 mm`** (`190.72 × 50.00 mm` active + `2.00 mm` L/R & `3.60 mm` T/B border, `R 2.00 mm` corners, full-face `1.00 mm` continuous soft PU armoring the entire `194.7 mm` ground web during shipping, `128` gold element spots + `16` back gold ground pads).
