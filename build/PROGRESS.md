# Build Artifacts & Progress Summary (`v2-1row-120deg` Baseline)

> **Archived 2026-12-27 (ADR-0041):** the legacy `32/64/128`-ch stake head (`v2-1row-120deg`) is removed from the
> working tree; code + generated output are in `archive/legacy-32-128ch-2026-12-27.zip` (see `docs/legacy-32-128ch.md`).
> The surviving `build/` serves the `4×64` MIMO design: `build/pcb/mimo-4x64/`, `build/mechanical/mimo-4x64/`,
> `build/drawings/fpga/`. The pocket pod outputs were deleted on 2026-12-31 (ADR-0042). The historical
> content below describes the archived legacy baseline.

Updated: 2026-11-20 (`carrier` ECP5 PCB designed, placed with OR-Tools CP-SAT, routed 0/0 DRC-clean, 3D-fit-verified; `build/` organized per board/head folder).
Authoritative ADRs: `docs/decisions/0021-transmit-chain-single-clock.md`, `0032`, `0033`, `0034`, `0035`, `0036`, `0037`.

## 1. Active `build/` Layout

- `build/drawings/v2-1row-120deg/` — 2D concept & RFQ SVGs (`stake-head.svg`, `array-plate-32-rfq.svg`, `array-plate-128-rfq.svg`, `front-128-layout.svg`, `seal-cross-section.svg`)
- `build/mechanical/` — organized per head variant (`46/46` CAD, seal, bezel stiffness, PZT & carrier 3D alignment pytest; redundant `assembly-*.step` dropped):
  - `32ch/` — `shell-32ch.step`, `lid-32ch.step`, `rx-bezel-32ch.step`, `tx-bezel.step`, `exploded-32ch.step`, `exploded-32ch.svg`, `section-32ch.svg`
  - `128ch/` — `shell-128ch.step`, `lid-128ch.step`, `rx-bezel-128ch.step`, `tx-bezel.step`, `exploded-128ch.step`, `exploded-128ch.svg`, `section-128ch.svg`
- `build/pcb/v2-1row-120deg/` — 4-layer KiCad 10 + OR-Tools CP-SAT + `fastroute 0.1.14` (`7/7` PCB gate pytest), organized per board:
  - `rx-front-32/` (incl. `fab/`) — `581` parts, `0` unrouted, `0` DRC violations (`4,907` tracks, `607` vias)
  - `rx-adc-32/` (incl. `fab/`) — `415` parts, `0` unrouted, `0` DRC violations (`6,987` tracks, `888` vias)
  - `tx-board/` (incl. `fab/`) — `4` parts, `0` unrouted, `0` DRC violations (`8` tracks, `1` via, `>= 1.0 mm` HV clearance)
  - `carrier/` (incl. `fab/` and `carrier_components.csv`) — pure `70.10 x 72.80 mm` rectangle (`0` internal slot cutouts), `170` parts, `0` unrouted, `0` DRC violations (`2,322` tracks, `432` vias, `>= 1.0 mm` HV clearance, `0.25 mm` 3W crosstalk shield on clocks/analog)
  - `carrier-128/` (incl. `fab/` and `carrier-128_components.csv`) — pure `213.14 x 72.80 mm` rectangle (`6` M2.5 standoffs), `228` parts, `0` unrouted, `0` DRC violations (`4,571` tracks, `927` vias), supporting any `1, 2, 3, or 4` connected RX modules (`32/64/96/128 ch`) with per-slot EEPROM/DRDY auto-detection, per-slot `300 mA` `+5V_ANA` LDOs, per-slot `VCM` `R_iso`, and `Hi-Z` clock gating on empty slots
  - `views/<board>/` — per-board `front`, `back`, `inner1-gnd`, `inner2-power`, `overlay` SVGs

## 2. ECP5 Carrier (`carrier`) Highlights

1. **Placement & Routing (`ADR-0037`):** Two-stage Google OR-Tools CP-SAT `AddNoOverlap2D` (`fls_pcb/cpsat_carrier.py`) on `F.Cu`, `B.Cu`, tall-part envelopes (`SUS304` bars, `WetLink` M10 nut, overhanging `Colorlight i9` card), and cross-face `F<->B` ICs (`0` opposing IC overlaps) + `FastRoute 0.1.14` (`FANOUT=false`, `--tune`) -> **`0` unrouted / `0` DRC violations / `0` silk warnings**.
2. **Compute & Memory (`ADR-0036`):** `Colorlight i9 v7.2` (`J5` 200-pin DDR2 SODIMM, Pin 41 left open for `i5` fallback) + `64 MB` (`2 x 256 Mbit`) `3.3 V` `HyperRAM` (`U20`, `U21` `BGA-24`, `12` FPGA pins, `8.6 mm` bus length span).
3. **Coherent Clocking (`ADR-0021`):** `16.384 MHz` TCXO (`Y1`) on dedicated LDO (`U30`) + hardware synchronous `74LVC74A` `/2` `CLKIN` divider & `LO_S0/S1` + `SYNC` crystal-edge retimers (`U31`, `U32`) + source-terminated (`27 R`, stubs `<= 5.9 mm`) `74LVC125A` star fan-out to `J1` (`50/50` pad-for-pad CAD parity with `rx-adc-32`).
4. **Controlled `50-200 Vpp` CHIRP TX Pulser (`ADR-0021`):** Isolated `HV_BOX` (`>= 1.0 mm` KiCad `HV` netclass clearance, `In1.Cu` `GND` kept `>= 1.3 mm` clear), `30 uF / 250 V` (`>= 22 uF`) storage per rail, `Q = 11.8 <= 12` matching (`880 uH` + `240 R`), independent `+-110.3 V` hardware comparator (`U62`) disabling boost & `MD1213` without firmware, `3.6 s < 5.0 s` passive bleeders + HV-present LED, feeding `J10` next to the `Edge.Cuts` TX wire-chute cutout.
5. **Link, Power & Sensors (`ADR-0036`):** `1000BASE-T` PoE magnetics (`T1`, MDI skew `<= 2.1 mm`) + `12-24 V` reverse-protected passive PoE bridge + `2.048 MHz`-synchronised `5 V` / `3.3 V` bucks (`U40`, `U41`), `ICM-42688-P` IMU (`U50`), `MMC5983MA` magnetometer (`U51`), `16-bit` telemetry/NTC ADC (`U52`), bezel NTC header (`J7`), and top-wall capacitive submersion relaxation sensor (`J8` + `U53`).
