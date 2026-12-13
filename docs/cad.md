# Mechanical CAD & PCB Pipeline Commands (Docker)

Prerequisite: Docker Desktop running. Always pass `-T` (no TTY) and keep terminal output concise. Design rationale and
tolerance/load budgets live in `docs/mechanical-fixing.md` (ADR-0023/0035/0037).

| Step | Command |
| --- | --- |
| Build CAD or PCB/Router images once | `docker compose build cad pcb router` |
| Generate 32-ch & 128-ch CAD STEP parts + SVG drawings | `docker compose run --rm -T cad mechanical/scripts/build_enclosure.py` |
| Print mechanical tolerance, stroke, force & seal report | `docker compose run --rm -T cad mechanical/scripts/build_enclosure.py --report` |
| Run all 55 CAD geometry, interference & 3D fit tests | `docker compose run --rm -T cad -m pytest -c mechanical/pytest.ini mechanical/tests -q` |
| Generate & CP-SAT place PCBs (`all` or `<board>`) | `docker compose run --rm -T pcb hardware/pipeline/build_boards.py [carrier]` |
| Route a PCB with FastRoute 0.1.14 (`FANOUT=false`) | `hardware/pipeline/route.sh <board> 180` |
| Export layer SVGs + 3D GLBs and JLCPCB + `order_lcsc`/`order_elsewhere` BOMs | `docker compose run --rm -T pcb hardware/pipeline/export_views.py && docker compose run --rm -T pcb hardware/pipeline/export_fab.py` |
| Export `mimo-4x64` JLCPCB Gerbers, BOM/CPL & combined `order_lcsc`/`order_elsewhere` | `docker compose run --rm -T pcb hardware/pipeline/export_mimo_fab.py` |
| Run all automated PCB DRC/SI/HV/3D/BOM/pinout/SPICE gate tests | `docker compose run --rm -T pcb -m pytest -c hardware/pytest.ini hardware/pipeline/tests -q` |

## Mandatory PCB, 3D-Printing & CNC Finishing Specs

- **PCB surface finish (`mimo-rx-32`, `mimo-tx-4ch`, `mimo-carrier`):** **ENIG-RoHS mandatory** (fine-pitch `X2QFN-8` `ADS7046`, `QFN-12` `MD1213`, `0.5 mm` B2B stackers, `LGA-14/16` IMU/Mag). 4-layer, `1.6 mm` FR-4.
- **PCB conformal coating:** **Mandatory non-silicone polyurethane (PU) or acrylic conformal coat** on `mimo-tx-4ch` (`±100 V` HV `0.45 mm` IPC-2221B B4 clearance requires coated board; mask B2B/JST headers before spraying). Recommended on `mimo-rx-32` & `mimo-carrier` for submerged condensation margin.
- **3D-printed wet housing (`shell-mimo-4x64`):** **Own calibrated FDM ASA (`100%` infill, `≥ 5` perimeters, sanded O-ring groove, brushed internal 2-part epoxy seal) — NEVER Nylon/PA12** (hygroscopic/porous at 5 m depth, ADR-0035). Optional pole clamps (`clamp-10mm-*`): FDM `ASA-CF` or CNC `6061-T6` Al.
- **CNC metalwork (`lid-al-mimo-4x64`, `datum-plate-mimo-4x64`):** **`6061-T6` Aluminum, bead-blasted + anodized** (corrosion barrier for fresh water; mask thermal-pad contact area if bare Al needed). Legacy `v2` bezels: `SUS304` stainless steel.
- **FR-4 retainer (`tx-retainer-g10-mimo-4x64`):** Unclad `1.5 mm` FR-4 / G10 CNC-routed plate.

## Generated `build/` directory structure

- **`build/mechanical/<32ch|128ch>/`:**
  - `shell-*.step`, `lid-*.step` — owner-printed FDM `ASA` (`32ch`) / `ASA-CF` (`128ch`) water housing (top `+Y` `0.20 mm` `J8` foil pocket opposite the bottom `-Y` clamp pad + `J7/J8/J10` wire clips) and rear lid (single `WetLink` M10 port + Cat6 strain relief + desiccant cage).
  - `rx-bezel-*.step`, `tx-bezel.step` — JLCCNC `SUS304` `L`-shaped cartridge bezels (ADR-0035).
  - `rx-rib.{step,dxf}`, `tx-rib.{step,dxf}`, `module-stiffener-bar.{step,dxf}`, `tx-stiffener-bar.{step,dxf}`, `empty-slot-spacer.{step,dxf}` — standalone JLCCNC `SUS304` internal parts (`18.20 mm` spacers let all `2 × 8 = 16` `carrier-128` sandwich bolts torque solid with 1–3 RX modules).
  - `clamp-base-plate.{step,dxf}`, `clamp-tilt-swivel.{step,dxf}`, `clamp-jaw-fixed.{step,dxf}`, `clamp-jaw-cap.{step,dxf}` — bottom-mounted (`-Y`) `SUS304` `360°` swivel + `±30°` (`≤ 0.2°` fine-screw) mount threading into the `Ø7.0 mm` pole's top `M8` female socket or hugging the `Ø7.0 mm` shaft.
  - `mechanical_bom.csv` — complete O-ring (`ID × CS`), brass insert, stainless fastener/shim, `WetLink` M10, `Task 4` / `PU 552` resin, RTV, and desiccant BOM with Mouser/DigiKey/TME/JLCMC/Blue Robotics SKUs.
  - `exploded-*.step`, `exploded-*.svg`, `section-*.svg` — material-colored 3D fit-check assemblies and cross-sections.
- **`build/mechanical/pocket-pod/`:** `pocket-pod-shell.step`, `pocket-pod-lid.step`, `exploded-pocket-pod.step` — slim (`156 × 112 × 46 mm`) plug-and-play `4S 606090` (`59.2 Wh`, `~4.8 h @ 128-ch` / `~7 h @ 32-ch`) printed `ASA` pocket pod (`OBO V-TEC VM16` FTP gland + `IP67` 6-wire USB-C bulkhead + `IP67 M12` ON/OFF switch + `Amphenol LTW M12` IP68 vent, `2 ×` `0.40 mm` monolithic lid LED windows, naked `Cudy TR3000` + `6 mm` `0805` `BQ25798` `pocket-poe` PCB w/ onboard `4S` balancer & `11.5 V` hard UVLO; ADR-0038 & `docs/pocket-pod-wiring.md`).
- **`build/pcb/v2-1row-120deg/<board>/`** (`rx-front-32`, `rx-adc-32`, `tx-board`, `carrier`, `carrier-128`, `pocket-poe`):
  - `<board>.kicad_pcb`, `<board>-routed.kicad_pcb`, `.dsn`, `.ses`, `.score.json`, `.drc.json`, `<board>_components.csv`.
  - `fab/` — `*_gerbers.zip`, `*_bom_jlc.csv`, `*_cpl_jlc.csv`, `*_external_bom.csv`, and **`order_lcsc.csv`** (`LCSC Part Number,Quantity,Manufacturer Part Number,Value,Footprint,Designators`).
- **`build/pcb/v2-1row-120deg/order_elsewhere.csv`:** One unified non-LCSC ordering list (`Item,Quantity,Part,Mouser,Digi-Key,TME,Other sources`) covering Stake-head off-board/piezo/mechanical items + all Pocket Pod components.
  - `views/<board>/` — `front`, `back` (`+Y` SODIMM at top, `HV` at bottom-right matching `exploded-*.step`),
    `inner1-gnd`, `inner2-power`, `overlay` SVGs + `.glb`.
- **`build/drawings/v2-1row-120deg/`:** `array-plate-32-rfq.svg`, `array-plate-128-rfq.svg`, `front-128-layout.svg`,
  `seal-cross-section.svg`, `stake-head.svg`.
