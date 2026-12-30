# Mechanical CAD & PCB Pipeline Commands (Docker)

Prerequisite: Docker Desktop running. Always pass `-T` (no TTY) and keep terminal output concise. Design rationale and
tolerance/load budgets live in `docs/mechanical-fixing.md` (ADR-0023/0035/0037).

| Step | Command |
| --- | --- |
| Download the shared CAD and board images | `docker compose pull eda cad` |
| Generate pocket-pod CAD STEP parts | `docker compose run --rm -T cad "python3 mechanical/scripts/build_enclosure.py"` |
| Run all CAD geometry, interference & 3D fit tests | `docker compose run --rm -T cad "python3 -m pytest -c mechanical/pytest.ini mechanical/tests -q"` |
| Route the pocket-poe PCB with FastRoute 0.1.14 (`FANOUT=false`) | `hardware/pipeline/route.sh 180` |
| Export pocket-poe layer SVGs + JLCPCB + `order_lcsc`/`order_elsewhere` BOMs | `docker compose run --rm -T eda "python3 hardware/pipeline/export_views.py" && docker compose run --rm -T eda "python3 hardware/pipeline/export_fab.py"` |
| Export `mimo-4x64` JLCPCB Gerbers, BOM/CPL & combined `order_lcsc`/`order_elsewhere` | `docker compose run --rm -T eda "python3 hardware/pipeline/export_mimo_fab.py"` |
| Run all automated PCB DRC/SI/HV/3D/BOM/pinout/SPICE gate tests | `docker compose run --rm -T eda "python3 -m pytest -c hardware/pytest.ini hardware/pipeline/tests -q"` |

## Mandatory PCB, 3D-Printing & CNC Finishing Specs

- **PCB surface finish (`mimo-rx-32`, `mimo-tx-4ch`, `mimo-carrier`):** **ENIG-RoHS mandatory** (fine-pitch `X2QFN-8` `ADS7046`, `QFN-12` `MD1213`, `0.5 mm` B2B stackers, `LGA-14/16` IMU/Mag). 4-layer, `1.6 mm` FR-4.
- **PCB conformal coating:** **Mandatory non-silicone polyurethane (PU) or acrylic conformal coat** on `mimo-tx-4ch` (`±100 V` HV `0.45 mm` IPC-2221B B4 clearance requires coated board; mask B2B/JST headers before spraying). Recommended on `mimo-rx-32` & `mimo-carrier` for submerged condensation margin.
- **3D-printed wet housing (`shell-mimo-4x64`):** **Own calibrated FDM ASA (`100%` infill, `≥ 5` perimeters, sanded O-ring groove, brushed internal 2-part epoxy seal) — NEVER Nylon/PA12** (hygroscopic/porous at 5 m depth, ADR-0035). Optional pole clamps (`clamp-10mm-*`): FDM `ASA-CF` or CNC `6061-T6` Al.
- **CNC metalwork (`lid-al-mimo-4x64`, `datum-plate-mimo-4x64`):** **`6061-T6` Aluminum, bead-blasted + anodized** (corrosion barrier for fresh water; mask thermal-pad contact area if bare Al needed). Legacy `v2` bezels: `SUS304` stainless steel.
- **FR-4 retainer (`tx-retainer-g10-mimo-4x64`):** Unclad `1.5 mm` FR-4 / G10 CNC-routed plate.

## Generated `build/` directory structure

- **`build/mechanical/pocket-pod/`:** `pocket-pod-shell.step`, `pocket-pod-lid.step`, `exploded-pocket-pod.step` — slim (`156 × 112 × 46 mm`) plug-and-play `4S 606090` (`59.2 Wh`, `~7 h`) printed `ASA` pocket pod (`OBO V-TEC VM16` FTP gland + `IP67` 6-wire USB-C bulkhead + `IP67 M12` ON/OFF switch + `Amphenol LTW M12` IP68 vent, `2 ×` `0.40 mm` monolithic lid LED windows, naked `Cudy TR3000` + `6 mm` `0805` `BQ25798` `pocket-poe` PCB w/ onboard `4S` balancer & `11.5 V` hard UVLO; ADR-0038 & `docs/pocket-pod-wiring.md`).
- **`build/pcb/mimo-4x64/pocket-poe/`:**
  - `pocket-poe.kicad_pcb`, `pocket-poe-routed.kicad_pcb`, `.dsn`, `.ses`, `.score.json`, `.drc.json`, `pocket-poe_components.csv`.
  - `fab/` — `*_gerbers.zip`, `*_bom_jlc.csv`, `*_cpl_jlc.csv`, `*_external_bom.csv`, and **`order_lcsc.csv`** (`LCSC Part Number,Quantity,Manufacturer Part Number,Value,Footprint,Designators`).
  - `views/pocket-poe/` — `front`, `back`, `inner1-gnd`, `inner2-power`, `overlay` SVGs.
- **`build/pcb/mimo-4x64/pocket-poe/order_elsewhere.csv`:** Non-LCSC ordering list (`Item,Quantity,Part,Mouser,Digi-Key,TME,Other sources`) for the Pocket Pod components.
- **`build/pcb/mimo-4x64/`:** `mimo-rx-32/`, `mimo-tx-4ch/`, `mimo-carrier/` — routed PCBs, fab packages, views (pre-prototype; not orderable).
- **`build/drawings/fpga/`:** `fpga-signal-flow.svg` (repointed from the archived `v2-1row-120deg/` drawings folder).
- The legacy `32/64/128`-ch `build/mechanical/<32ch|128ch>/`, `build/pcb/v2-1row-120deg/<legacy-board>/`, and
  `build/drawings/v2-1row-120deg/` outputs are archived in `archive/legacy-32-128ch-2026-12-27.zip` (ADR-0041).
