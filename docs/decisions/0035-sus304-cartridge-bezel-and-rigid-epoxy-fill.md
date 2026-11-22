# 0035. 5 m mechanical & Z-stack baseline: FDM ASA shell, SUS304 L-bezel + Hard-PU fill, rectangular carrier

- Status: Accepted (consolidated from 0025, 0028, 0029, 0030, 0031, 0035)
- Date: 2026-11-21

## Context

1. **Cartridge front seal without ceramic preload or vendor edge-grinding:** Face gaskets overload brittle PZT, and bare
   plate-edge O-rings require precision ground PU edges. Resting the uniform `6.80 mm` PU-faced vendor plate on a flat
   `1.00 mm` `SUS304` `L`-lip (`7.80 mm` bezel height) and pouring **rigid Shore-D 80 Hard PU (`E ≈ 2,000 MPa`, e.g.
   `Smooth-On Task 4` / `Wevo PU 552`)** into the `1.00 mm` rear perimeter channel bonds the plate in shear (`> 20 kN`),
   provides `1.00 mm` (`> 15 kV`, `≥ 100 MΩ @ 500 VDC`) perimeter insulation, and puts the `2.50 mm` radial O-ring on a
   CNC-machined `SUS304` outer groove (`17–31 %` squeeze).
2. **Rib-path crosstalk & 5 m load path:** Supporting element ends via a `0.30 mm` RTV silicone bond line onto laser-cut
   `SUS304` ribs (`RTV → steel` impedance mismatch gives **`−48 dB` rib-path crosstalk**, vs `−28 dB` on plastic) routes
   5 m hydrostatic + spring-pin forces (`~295 N/module`) through `rx-front-32` → `M2 × 3 mm` standoffs → `rx-adc-32` →
   `M2 × 3 mm` standoffs → `2 × SUS304` stacked stiffener bars (`sag < 0.10 mm`) → shimmed shell posts with brass inserts.
3. **Manufacturable rectangular `carrier` PCB & verified Z-stack:** Rounded PCB outlines and internal milled cutouts add
   CAM cost and weaken thin bridges; low-profile `5.2 mm` SODIMM sockets leave only `~1.6 mm` under `Colorlight i9`
   bottom SMDs.

## Decision

1. **Enclosure & Cartridge Bezels (`build/mechanical/<32ch|128ch>/`):**
   - **Shell & rear lid:** Owner-printed **FDM `ASA` (`32-ch`)** and low-CTE **`ASA-CF` (`128-ch`, `CTE ≈ 20 ppm/K`)** at
     `100 %` infill, `≥ 5` perimeters, wet-sanded O-ring bores, epoxy-sealed interior, `4.0 mm` rear lid radial O-ring,
     and rear `WetLink` M10 Cat6 penetrator (`5 m` depth rating; never nylon).
   - **Bezels, ribs & bars:** JLCCNC `SUS304` (`rx-bezel-32ch.step`, `rx-bezel-128ch.step`, `tx-bezel.step`).
2. **Pure Rectangular `carrier` PCB (`70.10 × 72.80 mm` on 32-ch; `213.14 × 72.80 mm` on 128-ch):**
   - Sharp rectangular outline (`r = 0`, `4 × Ø2.7 mm` corner standoff holes only, **zero internal slot cutouts**):
     clears the `R12` ASA bore corners (`≥ 0.50 mm`) and stops `≥ 0.55 mm` left of `tx-board` `J10` (`X_cad = 74.21 mm`),
     leaving a `14.2 mm` open right-side channel for the `250 V` `J10` HV jumper to rise cleanly to `carrier` `B.Cu`.
3. **Full Z-Axis Clearance Stack (`Z = 0` water face → `Z = 41.7 mm` lid inner face):**
   - Plate back (`7.8 mm`) ↔ `rx-front-32` `F.Cu` (`11.1 mm`, `3.3 mm` pin/rib working height, `≥ 2.2 mm` SMD air gap) ↔
     `rx-adc-32` (`15.7..17.3 mm`, `≥ 1.1 mm` SMD air gap) ↔ `SUS304` bars (`20.3..26.3 mm`, `1.8 mm` air gap) ↔
     `carrier` (`29.3..30.9 mm`, `12.0 mm` `J1` stacker).
   - **`J5` SODIMM (`TE 1827341-4` `8.0 mm` high-profile Standard-Key `1.8 V` DDR2-200 socket + `MP1/MP2` spring-latch
     SMD solder pads):** Gives **`5.60 mm` under bare `Colorlight i9` (`67.6 × 35.5 mm`)** and **`4.30 mm` clear beneath
     its `1.30 mm` bottom SMDs**; **zero `B.Cu` HV parts and zero `J*` wire headers** are permitted under the SOM overhang
     (all `J6, J7, J8, J10` sit in full `10.8 mm` open headroom along the outer edges).

## Consequences

- Every inter-board Z gap (`≥ 1.1–4.3 mm`), bore corner clearance, and zero-interference 3D solid check (`46` CAD tests +
  `test_pcb_gate.py`) is verified automatically from `mechanical/fls_mech/params.py`.
