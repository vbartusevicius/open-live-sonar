# Mechanical fixing, cartridge sealing, Z-stack, and assembly

Status: Phase 0 baseline, updated 2026-11-21 (ADRs 0023, 0026, 0034, 0035, 0036). Computed numbers come from
`docker compose run --rm -T cad "python3 mechanical/scripts/build_enclosure.py --report"`. Requirements: `MEC-1` (5 m depth),
`MEC-6` (−2…+30 °C water), `R-PIN-1`.

## 1. 5 m load path & cartridge front seal (zero ceramic clamping preload)

```text
water ─► 1.0 mm soft PU ─► 6.8 mm diced PZT plate ══ 0.3 mm RTV ══ SUS304 ribs ─► rx-front-32 ─► M2×3 standoffs
            │                                                                                        │
            ├─ 1.0 mm Shore-D 80 Hard-PU rear perimeter fill (>20 kN shear, ≥100 MΩ @ 500 VDC)       ▼
            └─ SUS304 L-bezel (1.0 mm front lip + external 2.5 mm radial O-ring)               rx-adc-32 ─► M2×3
                      │                                                                                      │
                      ▼ (radial squeeze only; axial plate motion 0.14 mm @ 5 m does not affect seal)         ▼
               FDM ASA (32ch) / ASA-CF (128ch) shell ◄── brass heat-set inserts + shims ◄── 2× SUS304 bars (2×8×3 mm)
```

- **Statically determinate support:** Each `49.75 mm` tall element bar rests at its top and bottom inactive borders on
  laser-cut `SUS304` ribs through a `0.30 mm` RTV silicone bond line (`RTV → steel` step gives **`−48 dB` rib-path
  crosstalk** vs `−28 dB` on bare plastic).
- **L-bezel + Hard-PU pour (ADR-0035):** During bench potting, the vendor plate's `1.00 mm` soft PU rim rests on the
  greased `1.00 mm` `SUS304` `L`-lip while rigid Hard PU (`Smooth-On Task 4` / `Wevo PU 552`) fills the `1.00 mm` rear
  perimeter gap (`z = 1.0–7.8 mm`). The radial `2.50 mm` O-ring seals on the CNC `SUS304` outer groove against the
  wet-sanded `ASA` shell pocket; the rear dry lid seals radially with a `4.0 mm` O-ring.

## 2. Verified Z-axis stack (`Z = 0` water face → `Z = 41.7 mm` lid inner face)

| Z Layer / Interface | Z Range (mm) | Mating / Tallest SMDs | Guaranteed Clear Air Gap |
| --- | --- | --- | --- |
| Vendor PZT plate + `SUS304` `L`-lip | `0.00 .. 7.80` | Back Ni/Au element & ground pads at `z = 7.80` | — |
| Plate back ↔ `rx-front-32` `F.Cu` | `7.80 .. 11.10` (`3.30`) | Pogos (`3.30` compressed), `SUS304` ribs + RTV; `OPA2836` (`1.10`) | **`2.20 mm`** above ICs |
| `rx-front-32` PCB | `11.10 .. 12.70` | `B.Cu`: Stage-2 `OPA2836` (`1.10`) | — |
| `rx-front-32` `B.Cu` ↔ `rx-adc-32` `F.Cu` | `12.70 .. 15.70` (`3.00`) | `J2` `100P` B2B + `10×` `M2×3` standoffs; `CBT3253` (`0.80`) | **`≥ 1.10 mm`** |
| `rx-adc-32` PCB | `15.70 .. 17.30` | `B.Cu`: `ADS131M08` (`1.20`), `LVC125` (`1.20`), `J1` `50P` | — |
| `SUS304` stiffener bars (`2 × 3.0 mm`) | `20.30 .. 26.30` | `3.00 mm` standoffs below (`adc`) & `3.00 mm` above (`carrier`) | **`1.80 mm`** below & above |
| `carrier` PCB (`70.10 × 72.80 mm` rect) | `29.30 .. 30.90` | `F.Cu`: `LVC74/125` (`1.20` over bars); `1812` HV caps (`2.50` over `tx-bar` `21.7`) | **`≥ 1.80 mm`** (`5.10 mm` at HV) |
| `carrier` `B.Cu` ↔ `Colorlight i9` underside | `30.90 .. 36.50` (`5.60`) | `TE 1827341-4` `8.0 mm` socket; `i9` bottom SMDs (`1.30`) → `z = 35.20`; `U20/21` (`1.20`), `NR4018` (`1.80`); **`0` HV & `0` `J*` under SOM** | **`2.50–3.10 mm`** |
| `Colorlight i9` top ↔ rear lid inner face | `36.50 .. 41.70` | `i9` PCB (`1.2`) + top FPGA/heatsink (`2.0`) = `39.70`; `J10` (`7.0`) in open `10.8 mm` edge zone | **`≥ 2.00 mm`** (`3.80 mm` over `J10`) |

## 3. Tolerance & load summary (`build_enclosure.py --report`)

- **Lateral pin-to-pad registration:** `±0.30 mm` worst-case (`±0.12 mm` RSS) vs `±0.35 mm` electrode / `±0.23 mm` gold-spot limit (`0.90 mm`
  Ni/Au spot, `0.45 mm` tip Ø).
- **Pin working stroke:** `0.70 mm` nominal (`0.41–0.92 mm` across shimmed post + PCB bow + 5 m sag, inside `0.35–1.05 mm`
  spring-pin window; `13–31 N` pin force per 1-row 32-ch module).
- **5 m hydrostatic load:** `169 N` (`32-ch`) / `590 N` (`128-ch`); module + rib sag `< 0.08 mm`; lid `5.5 mm` sag `0.46 mm` (`5.8 MPa`).

## 4. Assembly sequence (32-ch Stake head)

1. **Shell & bezels:** Print `shell-32ch.step` and `lid-32ch.step` in `ASA` (`100 %` infill, `≥ 5` perimeters), wet-sand
   O-ring bores (`P400 → P1000`), coat interior with thin epoxy (`MG 832HD`), press-fit melt-in `M2.5`/`M3`/`1/4"-20` brass
   inserts (clamp insert in bottom `-Y` pad), and leak-test empty shell (`0.6 bar`) via the single rear-lid M10 port.
2. **Pot front cartridges:** Seat vendor `32×1` RX plate and `TX` strip onto greased `SUS304` `rx-bezel` / `tx-bezel`
   `L`-lips, pour degassed Shore-D 80 Hard PU into the `1.0 mm` rear perimeter channels, cure, verify `≥ 100 MΩ @ 500 VDC`
   plate-ground-to-bezel isolation, and epoxy the insulated `TDK B57861S0103F040` NTC bead (`MG 8329TCM`) to the dry rear
   corner of `rx-bezel`.
3. **Submersion foil (top `+Y`, opposite bottom `-Y` clamp):** Pre-tin a `20 × 40 mm` `3M 1181` copper EMI foil pad off-shell,
   solder the `J8` `Pin 1` wire, and seat the foil into the `0.20 mm` dry-side locator pocket on the top `+Y` water-surface
   `ASA` wall (`≥ 5.0 mm` clear of all grounded metal, opposite the bottom `-Y` `Ø7.0 mm` / `M8` pole clamp).
4. **Mount cartridges & RX/TX stack:** Grease `2.5 mm` bezel O-rings, press RX and TX cartridges into the front pockets,
   dispense `0.30 mm` RTV (`RTV162` / `DOWSIL 3145`) on `SUS304` ribs (`rx-rib.step`, `tx-rib.step`), seat `rx-front-32` +
   `rx-adc-32` + `SUS304` stiffener bars (`module-stiffener-bar.step`) and `tx-board` + `tx-stiffener-bar.step` onto shimmed
   posts (fitting `empty-slot-spacer.step` at all 4 posts of any empty slot on `carrier-128`), and run the `CAL` check.
5. **Mount `carrier`, wiring & rear lid:** Snap the `tx-board` `J10` `250 V` HV pigtail (`+X` clips), bezel NTC `J7` (`-Y` clips),
   and top-wall foil `J8` (`+Y` clip) leads into their printed wall channels; seat `carrier` (`4` bolts) or `carrier-128`
   (**all `2 × 8 = 16` RX post bolts** straight through the sandwich) and torque down. Latch `Colorlight i9 v7.2` (**FPGA facing
   up**, notch top-right) into `J5`, zip-tie the `WetLink` M10 Cat6 cable to the lid's internal strain-relief boss, plug `J10`,
   `J7`, `J8`, and `J6` (`T568B`), verify `U54` (`HDC2080DMBR`) reads dry `< 25 %RH` with `1 g` desiccant (`BR-100019`) in the
   lid cage, and close the `4.0 mm` O-ring rear lid.
