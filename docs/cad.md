# Mechanical CAD & PCB Pipeline Commands (Docker)

Prerequisite: Docker Desktop running. Always pass `-T` (no TTY) and keep terminal output concise. Design rationale and
tolerance/load budgets live in `docs/mechanical-fixing.md` (ADR-0023/0035/0037).

| Step | Command |
| --- | --- |
| Download the shared CAD and board images | `docker compose pull eda cad` |
| Generate `mimo-4x64` CAD STEP parts, preview & BOM | `docker compose run --rm -T cad "python3 mechanical/scripts/build_mimo_enclosure.py"` |
| Run all CAD geometry, interference & 3D fit tests | `docker compose run --rm -T cad "python3 -m pytest -c mechanical/pytest.ini mechanical/tests -q"` |
| Route a `mimo-4x64` board with FastRoute 0.1.14 (`FANOUT=false`) | `hardware/pipeline/route_mimo.sh <board> 180` |
| Export `mimo-4x64` layer SVGs | `docker compose run --rm -T eda "python3 hardware/pipeline/export_views.py"` |
| Export `mimo-4x64` JLCPCB Gerbers, BOM/CPL & combined `order_lcsc`/`order_elsewhere` | `docker compose run --rm -T eda "python3 hardware/pipeline/export_mimo_fab.py"` |
| Run all automated PCB DRC/SI/HV/3D/BOM/pinout/SPICE gate tests | `docker compose run --rm -T eda "python3 -m pytest -c hardware/pytest.ini hardware/pipeline/tests -q"` |

## Mandatory PCB, 3D-Printing & CNC Finishing Specs

- **PCB surface finish (`mimo-rx-32`, `mimo-tx-4ch`, `mimo-carrier`):** **ENIG-RoHS mandatory** (fine-pitch `X2QFN-8` `ADS7046`, `QFN-12` `MD1213`, `0.5 mm` B2B stackers, `LGA-14/16` IMU/Mag). 4-layer, `1.6 mm` FR-4.
- **PCB conformal coating:** **Mandatory non-silicone polyurethane (PU) or acrylic conformal coat** on `mimo-tx-4ch` (`±100 V` HV `0.45 mm` IPC-2221B B4 clearance requires coated board; mask B2B/JST headers before spraying). Recommended on `mimo-rx-32` & `mimo-carrier` for submerged condensation margin.
- **3D-printed wet housing (`shell-mimo-4x64`):** **Own calibrated FDM ASA (`100%` infill, `≥ 5` perimeters, sanded O-ring groove, brushed internal 2-part epoxy seal) — NEVER Nylon/PA12** (hygroscopic/porous at 5 m depth, ADR-0035). Optional pole clamps (`clamp-10mm-*`): FDM `ASA-CF` or CNC `6061-T6` Al.
- **CNC metalwork (`lid-al-mimo-4x64`, `datum-plate-mimo-4x64`):** **`6061-T6` Aluminum, bead-blasted + anodized** (corrosion barrier for fresh water; mask thermal-pad contact area if bare Al needed). Legacy `v2` bezels: `SUS304` stainless steel.
- **FR-4 retainer (`tx-retainer-g10-mimo-4x64`):** Unclad `1.5 mm` FR-4 / G10 CNC-routed plate.

## Generated `build/` directory structure

- **`build/mechanical/mimo-4x64/`:** head shell, lid, datum plate, retainer and clamp STEPs, exploded view, `mechanical_bom.csv`.
- **`build/pcb/mimo-4x64/`:** `mimo-rx-32/`, `mimo-tx-4ch/`, `mimo-carrier/` — routed PCBs, fab packages, views (pre-prototype; not orderable).
- **`build/drawings/fpga/`:** `fpga-signal-flow.svg` (repointed from the archived `v2-1row-120deg/` drawings folder).
- The legacy `32/64/128`-ch `build/mechanical/<32ch|128ch>/`, `build/pcb/v2-1row-120deg/<legacy-board>/`, and
  `build/drawings/v2-1row-120deg/` outputs are archived in `archive/legacy-32-128ch-2026-12-27.zip` (ADR-0041).
