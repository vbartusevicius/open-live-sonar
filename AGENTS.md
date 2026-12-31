# Open Live Sonar: agent guide

A custom **live (phased-array) imaging sonar** for angling, built for the owner's water: the **Neris river**
(≈ 90–100 m wide, mostly 0.75–2 m deep, fast, stony) and lakes. Targets: salmon, asp, barbel; vendace under ice.
Not another Deeper: a Deeper is a single-beam echosounder with no angular resolution.

- **Primary: `4×64` wideband FDM-MIMO** (ADR-0039/0040): PVDF-on-PCB RX + four PZT-4 TX bands, ECP5 DDC,
  Cat6/1000BASE-T to the dry side, Android app. Legacy modular 32 → 64 → 128 PZT Stake head is archived
  (ADR-0041: code in `archive/legacy-32-128ch-2026-12-27.zip`, info in `docs/legacy-32-128ch.md`) and remains a
  fallback restorable from the ZIP.
- Secondary: castable **Float** puck (ADR-0003/0009/0010), sharing front-end, `dsp/` and app.
- Personal use, fresh water, ≈ €1,000 budget. Limits: `docs/feasibility.md`.

Status: **pre-first-prototype**. No hardware exists. Nothing here is validated; one measurement-first `4×64` PCB set
is allowed only after pre-order gates pass (ADR-0040).

This file holds only current rules, structure and pointers. Keep it under 12 KB with lines ≤ 120 chars
(`python3 tools/check_docs.py`). Decisions go to `docs/decisions/`, facts to `docs/`, history to git.

## Read first

| File | What it holds |
| --- | --- |
| `docs/market/competitive-analysis.md` | competitor specs, LT/EU prices, features (M-*), gaps (G-*), components |
| `docs/redesign-trade-study.md` | commercial resolution, wading readiness, SpaceX ranking, rejected options |
| `docs/mimo-virtual-array.md` | **PRIMARY: `4×64` 3-D Wideband FDM-MIMO** (`ADS7046` + PVDF + ECP5) |
| `docs/medical-asic-64ch.md` | **Medical ASIC 64-ch**: `AFE5832LP`/`TX7332` vs Zero-BGA & BGA mitigation |
| `docs/feasibility.md` | **plain-language limits**: castable (§1–7), stake head in the Neris (§8), decisions |
| `docs/cad.md` | Docker CAD & PCB pipeline commands and `build/` layout |
| `docs/mechanical-fixing.md` | 5 m cartridge load path, Z-axis clearance stack, budgets, assembly (ADR-0023/0035) |
| `docs/simplification-review.md` | researched off-the-shelf fixes for cost/manufacturing pains (ADR-0024) |
| `docs/rfq-array-plate.md` | (legacy) `32 × 1` / `128 × 1` array plate + PZT-4 TX strip purchase spec |
| `docs/acoustic-stack.md` | (legacy) vendor plate + `SUS304` L-bezel + Hard-PU fill (ADR-0026/0035) |
| `docs/build-plan-32ch.md` | (legacy) 32-ch build plan, JLCPCB + external BOMs, hand assembly |
| `docs/modular-design.md` | (legacy) 32 → 128 design, per-module price breakdown |
| `docs/legacy-32-128ch.md` | **archived legacy head**: board/enclosure/BOM data, ZIP path + sha256, restore steps |
| `docs/requirements.md` | requirement IDs, priority P0/P1/P2, acceptance, verification method |
| `docs/acoustics.md` | physics and budgets: resolution, element count, absorption, ping rate, data/compute rates |
| `docs/architecture.md` | block diagram, subsystem specs, software layering, repository layout |
| `docs/roadmap.md` | phases 0–5, gate criteria, budget plan |
| `docs/risks.md` | risk register; owner answers; open questions with assumed defaults |
| `docs/lessons-learned.md` | flaws F1–F12 of the previous three projects and the patterns kept |
| `docs/decisions/` | consolidated ADRs (index in its README) |
| `tools/acoustics/array_budget.py` | generates every number in `docs/acoustics.md` |

## Baseline (see ADRs for the reasoning)

- Primary array (ADR-0039/0040): `64×1` PVDF-on-PCB RX + `4×` corner PZT-4 TX, `400–795 kHz`. The legacy
  `32/64/128`-ch head (ADR-0034/0035/0036: split RX module, SUS304 bezel, ECP5 carrier, 50–200 Vpp pulser) is
  archived (ADR-0041); full specs in `docs/legacy-32-128ch.md`, code in the ZIP.
- Power (ADR-0042): bought 12.8 V LiFePO4 pack with built-in BMS and its own charger, 3 A fuse at the pack, two-core
  cable beside the Cat6 to the carrier's 12 V connector; bench supply 12 V 3 A for first tests. No own battery board.
- Dry side & app (ADR-0011/0042): Wi-Fi router as bridge (model open) → TypeScript + WASM `dsp/` Capacitor Android
  app; phone GPS (ADR-0012).
- Modes follow head orientation (IMU ±0.5° level): Perspective (horizontal, thin slab), Forward/Down (rotated 90°).
- Float (secondary, ADR-0003/0010): 16 → 32 ch, ±30° down-looking, Li-ion + Qi, iCE40UP5K + ESP32-S3, phone WASM.
- Automated PCB pipeline (ADR-0008/0037): schematic-as-code → OR-Tools CP-SAT → FastRoute 0.1.14 (`FANOUT=false`) +
  `clean_tracks.py` loop pruning → `test_pcb_gate.py` → per-board views, Gerbers & BOMs.

## Non-negotiable rules

### Evidence and process

1. **Bench evidence** (ADR-0005/0040). Gates needing the prototype pass only on measured data in `bench/results/`;
   a test that checks a model against itself is not evidence. Exactly one measurement-first `4×64` PCB set may be
   ordered before G1 data after electrical, assembly, supply, firmware and owner-safety gates pass. No housing/CNC,
   second spin, extra set, production spend, or performance claim before measured G1 data.
2. Every numeric claim in docs is either measured (cite `bench/results/...`), computed by a committed script (cite
   it), or taken from a datasheet/spec (cite the URL). Mark inferences as **(est.)**.
3. Requirements are referenced by ID in code, tests, bench procedures and commits where relevant.
4. Do not mark a requirement done on simulation alone (verification T/B/R in `docs/requirements.md`).
5. Never silently weaken a requirement, gate criterion or test to make it pass. Propose the change and record it
   (ADR or requirement revision with date).
6. **Automation first.** Every design, verification and analysis step runs from one command and in CI—no GUI or
   manual edits to generated files. Only physical actions (payment, assembly, potting, water tests) need hands, with
   scripted procedures and automatic data capture.

### Physics and safety

1. Speed of sound always comes from measured water temperature (+ salinity setting), never a constant in code.
2. Design range and SNR at **4 °C fresh water** (worst-case absorption), not at 15 °C.
3. TX must be inhibited out of water and on over-temperature; HV rails discharge on disable (PWR-4/5).
4. Switching regulators must be synchronised and kept out of the 0.3–1.2 MHz receive band and its aliases.
5. No single-ended buses over cables. Board-to-board only through short B2B connectors with interleaved grounds.
6. Li-ion safety is a hard requirement: protection IC, NTC, charge window 0–45 °C, pressure relief (PWR-3).
7. Coherence first: one LO and one ADC clock for all channels; any change that affects channel phase needs a
   re-run of the calibration procedure and its test.

### Electronics and mechanics (ADR-0008/0037)

1. Boards come only from `hardware/pipeline/`. Never hand-edit generated schematics or layouts; fix the generator,
   constraints or architecture and re-run.
   - Automatability: buy compute/RF modules (ECP5, ESP32-S3), one replicated 32-ch FE module, ≤ ~1,000 airwires and
     ≤ 8 layers per board, or split it.
   - Preferred stack: OR-Tools CP-SAT placer + FastRoute 0.1.14 (`FANOUT=false`) + `clean_tracks.py` (prunes same-net
     serpentine crossings missed by KiCad DRC), gated by `test_pcb_gate.py`. Never use blind retries or lower gates.
2. Electronics use professional PCBA (fine-pitch QFN/TQFP, 0402 allowed). Hand-solderable rules do not apply.
3. BOM lines carry MPN + ≥ 2 distributors (Mouser/DigiKey/TME SKUs in `*_external_bom.csv`); check lifecycle/stock.
4. Acoustic path: never printed. Water boundary: FDM ASA (32 ch) / ASA-CF (128 ch) on calibrated own printer
   (ADR-0035: 100 % infill, ≥ 5 perimeters, sanded bores, epoxy inside). Never nylon. 5 m.
5. The verification gate (DRC/ERC, impedance, skew, reference planes, HV creepage, crosstalk, 3D fit, BOM SKUs) must
   pass with zero open findings before ordering.
6. The mass and buoyancy budget lives in `spec/`; every build is weighed and the budget updated (MEC-1/2).
7. Front layout or case changes update the drawings in the same change: they read `fls_mech/params.py` and the
   CAD build regenerates them (`mechanical/tests/test_drawings.py`).

### Software

1. `dsp/` is pure/portable (no OS, I/O, clocks, mutable globals; time/geometry/settings are inputs). It is the
   FPGA reference (golden vectors) and runs in app (WASM), `tools/replay`, `sim/`, and Float.
2. FPGA gateware (ECP5/iCE40, open toolchain) is verified with cocotb + Verilator against golden vectors from `dsp/`.
3. `bank/` (optional ESP32-P4) and `puck/` (Float) firmware own drivers/tasks; composition roots hold no logic.
4. File budget: ≤ 400 lines/prod file, ≤ 600 lines/test file, unless allow-listed with a reason.
5. Protocol is versioned (`docs/protocol.md`) with a Python reader in `tools/`; breaking changes bump major.
6. Use maintained libraries over homegrown infrastructure. Pin versions; do not add dependencies published less
   than 7 days ago.
7. Comments only for non-obvious reasons (errata, timing, physics). No narrating comments.

### Repository hygiene (ADR-0006)

1. Sources only: never commit generated code, bitstreams, firmware, fab packages, renders, IDE caches,
   `compile_commands.json`, `.cache/`, or `__pycache__/`.
2. Datasets: commit `test-data/<set>/manifest.yaml` (conditions, sha256, size, location); binary data in LFS/object
   storage.
3. Create a directory only when real work starts in it. No placeholder scaffolding.
4. Do not copy tooling from previous repos (`weather-station`, `knx-dali-gateway`, `esp-measurement-platform`).
5. Commit subject ≤ 72 chars (imperative) + body for why. Releases build from tags, not per commit.
6. Keep CI path-filtered with a fast default lane (< 10 min). Slow hardware/FPGA jobs run on change or tag.

## Repository layout

```text
AGENTS.md  README.md  .gitignore
docs/        market/  decisions/  requirements, acoustics, architecture, roadmap, risks, lessons-learned
tools/       acoustics/array_budget.py   drawings/*.py   check_docs.py
mechanical/  fls_mech/  scripts/build_mimo_enclosure.py  tests/      docker/ (FPGA/app images)
hardware/    pipeline/  fls_pcb/  tests/
```

## Commands

| Purpose | Command |
| --- | --- |
| Regenerate acoustic budgets | `python3 tools/acoustics/array_budget.py` |
| Check AGENTS.md size/line length and ADR index | `python3 tools/check_docs.py` |
| Concept & RFQ drawings (`build/drawings/`) | `python3 tools/drawings/mimo_4x64_front.py` |
| CAD parts + previews | `docker compose run --rm -T cad "python3 mechanical/scripts/build_mimo_enclosure.py"` |
| CAD tests | `docker compose run --rm -T cad "python3 -m pytest -c mechanical/pytest.ini mechanical/tests -q"` |
| 4x64 PCB build | `docker compose run --rm -T eda "python3 hardware/pipeline/build_mimo_boards.py"` |
| 4x64 board SVGs | `docker compose run --rm -T eda "python3 hardware/pipeline/export_views.py mimo-4x64"` |
| Route a 4x64 board | `hardware/pipeline/route_mimo.sh <board> 180` |
| PCB gate tests | `docker compose run --rm -T eda "pytest -c hardware/pytest.ini hardware/pipeline/tests -q"` |

## Working agreements for agents

- Start each task by reading the relevant `docs/` file and requirement IDs.
- Ask the owner when `docs/risks.md` Q-* blocks a decision; until answered, use and state the documented default.
- Record decisions in an ADR and update its index; edit AGENTS.md only when a rule changes.
- Claiming a phase gate requires listing each criterion + evidence file; missing evidence keeps it open.
- Independent reviews (pre-order) must quantify (mm, V, mA, dB, °C), cite files/datasheets, and list physical tests.
- Keep sessions lightweight for the GUI: redirect verbose PCB/CAD/router/DRC output to `build/` and print ≤ 30
  summary lines; make small targeted edits; stop after the single task so the owner can start a fresh session.
