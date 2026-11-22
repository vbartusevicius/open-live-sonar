# 0008. Fully automated electronics design pipeline

- Status: Accepted (consolidated with 0004; layout engine locked in 0037)
- Date: 2026-11-15 (updated 2026-11-21)
- Gate: G0 (pipeline proven on a low-risk board), G2 (first head board produced by it)

## Context

The owner wants every design step to run automatically, with no expected human intervention. The previous
projects automated design with SKiDL + scripted placement + Freerouting and hit its limits (lessons F2): Freerouting
is grid-based and physics-blind, "chaotic" under small placement changes, and needed repair scripts
(`track_joints.py`, `shift_near_miss_tracks()`, `resolve_overlaps.py`, `remove_dead_ends`). The head needs BGA
fanout, LVDS length matching, controlled impedance and ±100 V next to µV inputs.

Automated layout tools available today (checked 2026-11-15):

| Tool | KiCad | Does | Does not (per vendor docs) |
| --- | --- | --- | --- |
| Quilter (cloud, commercial) | native in/out | placement + routing from schematic + outline; diff pairs with impedance (Simbeor solver); BGA fanout (beta, square ball patterns); returns several candidates | symmetric multi-channel layout; multi-drop pairs; co-planar waveguide; reads clearance rules from Altium only so far |
| DeepPCB (cloud, RL, $30/h) | plugin, API, MCP | routing (and placement in the web app) to net classes; diff pairs; blind/buried vias; ≤ 8 layers | DDR, length matching, complex BGA fanout; completion falls past ~1,200 airwires |
| Freerouting (open source) | via DSN/SES | simple digital/power boards | everything physics-aware |
| KiCad 9/10 `pcbnew` Python + IPC API, `kicad-cli` | native | deterministic scripted placement, rules, DRC/ERC, all exports | IPC API needs a running GUI before KiCad 11 headless mode; SWIG bindings still work headless |

No single tool lays out a 32-channel AFE + pulser + LVDS board unattended. Full automation is achievable only if
the **architecture is shaped for automation** and every quality judgement a human reviewer would make is an
**automated, quantitative check**.

## Decision

### 1. Design for automatability

- **Buy the hardest layouts.** The FPGA/CPU, DDR and PMIC come as a SoM on board-to-board connectors (ADR-0003
  must pick a SoM with a documented connector pinout). We never lay out DDR.
- **One channel tile, replicated.** Design one 16-channel AFE + TX tile (one AFE quarter/half, its pulsers, T/R,
  LDOs, LVDS out), lay it out once, and instantiate it N times as identical boards (64 ch = 4 tiles,
  128 ch = 8). Smaller problem per layout run, identical channel matching, and multi-channel symmetry is not needed
  inside one run (Quilter does not support it).
- **Bounded board complexity.** Each board stays under the routers' published ceilings (≤ ~1,000 airwires,
  ≤ 8 layers), otherwise it is split.
- **Prefer parts with reference layouts** (EVM files) whose critical geometry can be copied by script.

### 2. Pipeline (one command, runs in CI)

```text
spec/*.yaml ─► schematic generator (code, versioned) ─► ERC + netlist assertions + circuit-physics tests
           └─► constraint generator: net classes, diff pairs, length groups, impedance targets, HV creepage
               regions, rooms/keepouts, decoupling-distance rules ─► .kicad_pro / .kicad_dru
           └─► deterministic critical placement (script): connectors, BGA, HV region, analog chain order,
               decoupling within N mm, reference-layout copies
           ─► layout backend (pluggable): Quilter | DeepPCB | Freerouting, several candidates per run
           ─► post-process (script): length tuning, stitching vias, teardrops, pours, silkscreen
           ─► verification gate (all automated, all must pass) ─► score candidates ─► best ─► fab outputs
```

- Backends are adapters behind one interface. A backend's output is never trusted: it must pass the same gate.
- Runs are reproducible: inputs, backend version/job id and candidate scores are recorded in the run report.
- Failed checks trigger automatic re-runs with changed parameters (placement seeds, layer count, room sizes), up to
  a budget. If the budget is exhausted, the pipeline fails with a structured report. It does not lower the bar.

### 3. Verification gate replaces human review

Every check is a test with a numeric threshold derived from `spec/` and datasheets:

- KiCad DRC 0 errors / 0 unconnected; ERC 0 errors.
- Previous failure modes as explicit checks: track ends inside pads/vias/zones (no grazing joints), clearance
  near-misses, part overlaps, dead-end stubs.
- Impedance per net class from the fab stackup (field-solver table or Quilter's report) within ± 10 %.
- LVDS pair skew and lane-to-lane length match within tolerance; continuous reference plane under every
  high-speed and LNA net (no split crossings).
- HV: creepage/clearance per voltage class, HV region isolation from LNA inputs, distance LNA input ↔ pulser
  output ≥ spec.
- Decoupling cap distance per power pin; switch-node loop area for each DC/DC; current density (IPC-2152) on
  power nets; thermal via count under exposed pads.
- 3D fit against the CadQuery head/enclosure model; connector mating with the SoM footprint.
- BOM: every part in stock at ≥ 2 distributors, active lifecycle, pin-for-pin footprint check.
- An automated independent review agent re-derives the checks from datasheets and writes a dated findings file.
  Any open finding blocks the release.

### 4. Physical steps that cannot be removed

Ordering/payment (real money; prepared automatically, released by the owner), mechanical assembly (PCBA is
ordered fully assembled; stacking, cable and potting remain), and tank/lake tests need physical action. They are scripted: generated order
packages, step-by-step procedures, instruments driven by `bench/` scripts, and automatic data capture and
analysis. "No human intervention" applies to all design, verification and analysis.

## Consequences

- Recurring cost and data sharing with cloud layout services (Quilter/DeepPCB). The design files leave the
  machine. Acceptable for a personal project; revisit before any sale (R-AUTO-2).
- Some boards will need more layers or more area than a hand layout. Accept the cost; area is cheap compared with
  respins.
- The pipeline lives in this repo (`hardware/pipeline/`) as one tested package. Nothing is copied from the previous
  repos' `layout.py` family. Their check ideas are re-implemented as tests here.
- If a board cannot pass the gate automatically within the retry budget, the fix is architectural (split, re-tile,
  more layers, different part), not a hand-routed exception.

## Evidence / revisit when

- G0: the pipeline produces a passing power/housekeeping board end to end with no manual step.
- G2: the 16-channel tile passes the gate and the built board meets its measured noise and crosstalk targets.
- Revisit if a vendor adds symmetric multi-channel layout or length tuning (simplifies §1), or if KiCad 11 headless
  IPC removes the GUI dependency.
