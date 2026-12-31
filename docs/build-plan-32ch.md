# Fallback 32-channel Stake head build plan (who makes what, what you do by hand)

Updated 2026-12-26: this is the **fallback** `32/64/128` plan, not the primary build. The primary `4×64` MIMO head is
defined by ADR-0039/0040. Exactly one measurement-first MIMO PCB set may be ordered before G1 data only after the
electrical, assembly, supply, firmware and owner-safety gates pass; this fallback plan must not be ordered as a
production build.

> **Archived 2026-12-27 (ADR-0041):** the legacy `v2-1row-120deg` code and generated output are removed from the
> working tree and preserved in `archive/legacy-32-128ch-2026-12-27.zip`; see `docs/legacy-32-128ch.md` for the
> board/enclosure data and restore steps. This build plan stays as the fallback reference.

> **2026-12-31 (ADR-0042):** the pocket pod named below was dropped; the head runs from a bought 12.8 V LiFePO4 pack.

## 1. Where to order every subsystem

All PCB Gerbers, JLCPCB SMD BOM/CPL CSVs, and external BOM CSVs (with verified **Mouser, DigiKey, and TME** SKUs) are
generated automatically under `build/pcb/v2-1row-120deg/<board>/fab/`.

| Subsystem / File | Supplier | Assembled by | Notes |
| --- | --- | --- | --- |
| **`rx-front-32` & `rx-adc-32`** (`47.3 × 75.0 mm` 4-layer) | **JLCPCB** PCB + PCBA | JLCPCB (SMD pogos, `OPA2836`, `CBT3253`, `ADS131M08`, `J2`/`J1`) | Add `M2 × 3 mm` spacers (`rx-front-32_external_bom.csv`) |
| **`tx-board`** (`17.5 × 75.0 mm` 4-layer) | **JLCPCB** PCB + PCBA | JLCPCB places 3 SMD pogos; **you** solder `J10` THT | `J10` (`B2B-XH-A` 250 V) in `tx-board_external_bom.csv` |
| **`carrier`** (`70.1 × 72.8 mm` pure-rect 4-layer) | **JLCPCB** PCB + PCBA | JLCPCB places 168 SMDs (`HyperRAM`, `J5` `8.0 mm` SODIMM + `MP1/MP2` latch tabs, clocks, bucks, `MD1213`, `T1`, `T2`, `J7`, `J8`); **you** solder `J6` & `J10` THT | Off-board items & SKUs in `carrier/fab/carrier_external_bom.csv` |
| **`Colorlight i9 v7.2`** (`LFE5U-45F`, `67.6 × 35.5 mm`) × 2 | Muse Lab / AliExpress | Plugs FPGA-side UP into `J5` | Verify `v7.2` silkscreen on arrival |
| **`32×1` PZT plate + `PZT-4` TX strip** (`6.80 mm` uniform) | **TJ Piezo / Sparkler / Smart Material** (`docs/rfq-array-plate.md` v7) | Piezo vendor (co-diced conductive `λ/4` + `1.0 mm` soft PU) | Zero heated soldering or dicing by hand |
| **`SUS304` bezels, ribs & bars** (`build/mechanical/32ch/`) | **JLCCNC** (`rx-bezel-32ch.step`, `tx-bezel.step`, laser-cut `3.0 mm` `SUS304` ribs/bars) | Machined / laser-cut | Radial O-ring grooves machined in `SUS304` |
| **Shell, lid & pocket pod** (`shell-32ch.step`, `lid-32ch.step`) | **Own FDM printer** (`ASA` for 32-ch, `ASA-CF` for 128-ch) | Owner (`100 %` infill, `≥ 5` perimeters, sanded bores, epoxy inside) | Never nylon |
| **Submersion foil (`J8`), bezel NTC (`J7`), Cat6 + WetLink, O-rings** | **Mouser / DigiKey / TME / Blue Robotics** (`carrier_external_bom.csv`) | Owner hand-fit | `20 × 40 mm` `3M 1181` Cu foil (`or 3M 425` Al w/ M2 lug), `TDK B57861S0103F040` + `MG 8329TCM`, `WetLink` M10 |
| **Wader-pocket Wi-Fi 6 + PoE pod** | Shucked `Cudy TR3000` (`MT7981`) + `CH224K` `12 V` PD trigger + `IPEX` FPC antennas | Owner | Zero custom dry-box OS/firmware |

## 2. Hand steps (no fine-pitch soldering, no PZT heating)

1. **Solder 3 THT headers (`J6`, `carrier J10`, `tx-board J10`):** Standard `2.0 mm` / `2.5 mm` through-hole pins.
2. **Pot RX & TX cartridges in `SUS304` bezels:** Seat vendor plate/strip on greased `1.0 mm` `L`-lip, pour Shore-D 80
   Hard PU into `1.0 mm` rear perimeter channel, cure at room temperature, verify `≥ 100 MΩ @ 500 VDC` isolation, and
   bond the `TDK B57861S0103F040` NTC to the dry rear corner of `rx-bezel` with `MG 8329TCM`.
3. **Install top-wall `20 × 40 mm` submersion foil:** Pre-tin `3M 1181` copper tape off-shell (so ASA never sees iron
   heat), solder `J8` `Pin 1` wire, peel-and-stick inside top `3.0 mm` `ASA` wall `≥ 5 mm` from internal metal. *(If
   using `3M 425` aluminum HVAC foil, crimp an M2 ring lug + brass screw or bond with `MG 8331` silver epoxy + RTV —
   never plain solder.)*
4. **Pot `WetLink` M10 Cat6 FTP entry & wire `J6` (`T568B`):** Bond FTP foil/drain at the dry pod **only**; insulate
   inside the head. Plug `J10`, `J7`, `J8`, and `J6` into the exposed rear (`B.Cu`) face of `carrier`, latch
   `Colorlight i9 v7.2` (FPGA facing up, notch top-right) into `J5`, and close the `4.0 mm` O-ring rear lid.
