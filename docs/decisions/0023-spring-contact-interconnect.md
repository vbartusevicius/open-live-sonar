# 0023. Spring-contact (LGA-style) interconnect & tolerance stack from module to PZT plate

- Status: Accepted (consolidated with 0028; confirm contact noise/force at G1/G2)
- Date: 2026-11-21

## Context

Soldering or silver-epoxying a continuous back PCB onto a 32–128-element PZT plate introduces FR4-vs-PZT thermal
expansion bow (`~66–105 µm`) and makes electronics modules non-swappable. Contacting each element's back Ni/Au pad
directly with JLCPCB-assembled SMD gold spring pins ("CPU LGA socket" style) keeps elements air-backed and allows
drop-in module replacement with a screwdriver.

## Decision

1. **Direct SMD spring-pin contact (`KTR40003UT01-R`, `4.0 mm` free length, `3.30 mm` working height):**
   - `rx-front-32` carries `32` signal spring pins at **`1.49 mm` pitch** (`cols 1 & 32` shifted `0.10 mm` inward) plus
     `4` corner ground spring pins (`1` signal + `2` ground pins on `tx-board`).
   - Vendor plate back electrodes (`0.90 × 3.00 mm` Ni/Au) require zero heated bonding on the back face.
2. **Statically determinate load path & X/Y/Z registration (`docs/mechanical-fixing.md`):**
   - Pin preload (`~33–87 N` per 32-ch module) and `5 m` hydrostatic load react through `SUS304` ribs (`0.30 mm` RTV
     bond line) → `rx-front-32` → `M2 × 3 mm` standoffs → `rx-adc-32` → `SUS304` stiffener bars → shimmed shell posts.
   - Lateral worst-case tolerance stack is `±0.24 mm` (`RSS ±0.10 mm`) vs `±0.35 mm` half-pad limit; working pin stroke
     stays inside `0.38–0.92 mm` (`0.35–1.05 mm` window).
   - `1 pF` C0G `CAL` injection (`CAL_PULSE` from `carrier`) measures live per-pin contact capacitance between pings.

## Consequences

- Zero back-face soldering or depoling risk; modules swap cleanly in the dry rear compartment.
- Contact resistance, fretting under pole vibration, and thermal cycling are verified on 2–4 ch bench samples at G1/G2.
