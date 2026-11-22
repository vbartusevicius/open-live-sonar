# Lessons from the previous projects

Analysed 2026-11-15 at their `main` HEADs: `weather-station` (`e0b168b`), `knx-dali-gateway` (`265475c`),
`esp-measurement-platform` (`f229595`). All three are by the same author and share one recipe:

> `spec.yaml` → SKiDL-generated schematics → scripted KiCad placement → Freerouting → JLCPCB/EasyEDA checks →
> CadQuery 3D-printed enclosure → Seeed XIAO ESP32-C6 firmware (PlatformIO/ESP-IDF) with a vanilla-JS web UI,
> MQTT/Home Assistant → Docker-pinned CI → a release per commit.

The recipe is good at small, slow, hand-solderable IoT devices. A live sonar is a **high-channel-count,
high-voltage, high-bandwidth, wet** instrument, and most of the recipe's weak points sit exactly on its critical
path. This file lists what to keep, what to drop, and why, with evidence.

## 1. Metrics

| | weather-station | knx-dali-gateway | esp-measurement-platform |
| --- | --- | --- | --- |
| Age (first → last commit) | 2026-10-17 → 11-11 (31 commits) | 2026-10-10 → 11-11 (66) | 2026-04-12 → 11-11 (56) |
| Tracked files | 650 | 566 | 410 |
| C++ / Python LOC | 19.1 k / 10.0 k | 24.6 k / 16.6 k | 9.1 k / 11.3 k |
| Native C++ / Python test cases | ~87 / ~55 | ~580 / ~229 | ~182 / ~122 |
| `.git` size | **203 MB** | 94 MB | 70 MB |
| Lines inserted / deleted over history | **9.4 M / 8.2 M** | 5.4 M / 3.9 M | 5.4 M / 4.5 M |
| AGENTS.md | 93 lines, but lines up to **1,388 chars**, > 16 KB (agents truncate it) | **794 lines**, 47 dated "user decision" entries | 43 lines (healthy) |
| Built and tested on real hardware | **no** ("NOT ready to order") | **no** ("Nothing has yet been tested on physical hardware") | **no** ("no board has been built or tested yet") |

## 2. Flaws, ranked by how much they would hurt a sonar

### F1. Model-first, physics-last (critical)

All three have hundreds of passing tests and **zero hardware validation**. The weather-station's own review skill
says it: *"A green test suite is NOT evidence: the existing tests compare the model with itself"*. Its
`REVIEW_CHECKLIST.md` lists blocker-class electrical errors (E1 RS-485 RX impossible on one GPIO, E4 3.3 V logic into
5 V CMOS, E6 ultrasonic link "likely 20+ dB short", E8 AS3935 antenna was a shielded power inductor, E11 surge
clamp above the regulator's rating) that were found by review, not by a bench. Its ultrasonic link budget, the
one part most similar to sonar, is still "an estimate until measured".

**For this project:** the transducer, AFE noise and link budget *are* the product. Nothing is laid out, ordered or
enclosed until a bench measurement retires the risk (`docs/roadmap.md`, phase gates). Tests that matter are tests
against **recorded real echoes** and **tank measurements**, not against the model that generated them.

### F2. Generator-centric EDA (SKiDL + scripted placement + Freerouting) does not scale to this class of board

- Evidence: `knx-dali-gateway/AGENTS.md` notes *"Freerouting is deterministic but chaotic, so a one-part move can
  change the unrouted count a lot"*. Helper scripts were added to repair its output: `track_joints.py` (43 + 11
  hairline GND joints on v3 rev D), `shift_near_miss_tracks()` (tracks 1–2 µm inside clearance),
  `resolve_overlaps.py`, `remove_dead_ends`.
- A sonar needs 260-pin 0.8 mm BGAs (TX7332), 289-ball NFBGA (AFE5832LP), an FPGA/SoM, LVDS lanes with length
  matching, controlled impedance, ±100 V pulser rails next to µV-level LNAs, and split analog/digital return paths.
  An autorouter cannot do this, and generated schematics are hard for a human reviewer to read.

**For this project (ADR-0008, owner decision: fully automated):** keep automation, but fix its root causes.
Use physics-aware layout backends (Quilter/DeepPCB) behind an adapter, not a grid autorouter. Shape the
architecture for automation (SoM, replicated 16-ch tile, bounded board size). Replace every repair script with
a *check* in the verification gate (grazing joints, near-misses, overlaps, dead ends, impedance, skew,
creepage), so bad output is rejected and re-run instead of patched.

### F3. Wrong compute platform reused by default

Every project is built around a **socketed Seeed XIAO ESP32-C6**: single-core 160 MHz RISC-V, ~512 KB SRAM, 4 MB
flash, 2.4 GHz Wi-Fi 6 only, no Ethernet MAC, no high-speed parallel/LVDS input. The data path in
`docs/acoustics.md` needs ~9 Gbit/s of raw ADC data reduced to ~200 Mbit/s and ~1.7 G complex MAC/s of
beamforming. That is FPGA + application-processor territory for the Pro head. The castable Float (ADR-0003/0010) is designed
the other way round: a low-rate coherent I/Q front end, so an ESP32-S3 *module* only frames and streams, and the
phone does the DSP. The lesson is to size the compute from the data budget, not to reuse the familiar board.

### F4. Fragile inter-board links

The weather station sends I²C over a **260 mm cable** to a coprocessor (2.2 k pull-ups still gave ~335 ns rise, so
the bus was dropped to 100 kHz, `REVIEW_CHECKLIST.md` E14/N11). That is fine for 1 Hz telemetry and fatal for
sonar. **For this project:** differential links only between boards and over cables (LVDS/JESD/SerDes inside the
head; Ethernet over the cable); single-ended buses stay on one board.

### F5. Generated and regenerated artifacts committed to git

- `weather-station` commits `station/src/firmware/WebAssets.hpp` (2,584 lines of gzip bytes),
  `CrownImage.hpp` (1,401 lines of STM32 firmware bytes), `.cache/clangd/index/*` (154 files) and
  `compile_commands.json`. Every hardware change regenerates `hardware/releases/v*` (Gerbers, ODB++, STEP,
  renders): 9.4 M lines inserted in 31 commits, `.git` at 203 MB in four weeks.
- **For this project:** commit sources only. Generated code is produced at build time. Fab packages and firmware
  images are **CI artifacts / GitHub Release assets**, built from a tagged commit. Large binary sources (STEP of
  bought parts, recorded sonar datasets) go to **Git LFS** or external storage with a manifest + checksum.
  Recorded datasets will be GBs per session: decide this before the first recording (ADR-0006).

### F6. AGENTS.md used as a changelog and decision log

`knx-dali-gateway/AGENTS.md` is 794 lines with 47 dated decisions interleaved with rules. `weather-station`
packs a whole board description into single 1,000+-character lines and exceeds the 16 KB that agent tooling
injects, so the tail is **silently truncated**. Rules, facts and history are mixed, so you cannot tell which rule is
still current.

**For this project:** AGENTS.md holds only *current* rules, structure, commands and pointers (< 12 KB, wrapped at
120 columns). Decisions go into numbered ADRs (`docs/decisions/`), design facts into `docs/*.md`, history into git.

### F7. Copy-pasted, diverging tooling across repos

`hardware/scripts/layout.py` exists in all three (1,048–1,070 lines, three different hashes, an 834-line diff
between two of them). `panelize.py` (351–525 lines), `jlc_parts.py`, `build.py`, `render_assembly3d.py`,
`test_print_rules.py` have also forked. Fixes landed in one copy only (`track_joints.py` and
`resolve_overlaps.py` exist only in knx-dali-gateway; `fab_outputs.py` is missing from esp-measurement-platform).

**For this project:** do not copy those scripts in. If any are reused, depend on them as a **versioned package**
(pinned git tag) with its own tests, never as a vendored fork.

### F8. God files and global state despite the stated rules

- `weather-station/station/src/firmware/main.cpp`: 1,281 lines with file-scope mutable globals (`g_lock`, `g_raw`,
  `g_events`, `g_derived`, `g_cfg`, `g_pipeline` …), while the rule says "composition root only".
  `tests/unit/test_station/test_main.cpp` is 1,747 lines; native tests do not compile `src/firmware/` at all.
- `knx-dali-gateway/gateway/docs/architecture-review.md` (self-review, not implemented): `LightingService`
  ~1,050 lines, a 24-alternative `Command` variant dispatched through one `if constexpr` chain, **47 C-style
  `void*` callbacks**, the worker loop implemented twice (firmware and lab), so the lab does not test the firmware
  loop.

**For this project:** rules are enforced by CI, not prose: a file-length budget (e.g. 400 lines production,
600 tests) with an explicit allow-list, no mutable globals outside the composition root (clang-tidy), and the
**same** processing code in firmware, simulator and replay tool.

### F9. Hand-solder-first parts policy

All three require 0805+ passives and iron-solderable parts ("Hand assembly (user 2026-11-11): parts must be
iron-solderable"), and changed part choices to satisfy it (knx-dali-gateway TPS2121 mux → leaded discrete path; weather-station crown compass → MMC5983MA LGA-16).
The AFE, pulser and FPGA are BGA-only; HV and LNA layouts need 0402/0603 placement density. **For this project:**
professional PCBA (BGA with X-ray inspection) for the head electronics; hand-solderable rules apply only to the dry
box and accessories, if anywhere.

### F10. 3D-printed nylon as the pressure/water boundary

MJF/SLS PA12 is porous unless impregnated, absorbs water, creeps under O-ring load, and has no defined acoustic
properties. It was a fine choice for a rain-exposed roof station and a dry DIN case. A transducer head lives
**submerged**, takes impacts from rocks and ice, and its front face is an **acoustic component**. **For this
project:** potted polyurethane acoustic window + matching layer, machined/cast (aluminium or POM/PEEK) or moulded
body, IP68 tested at ≥ 2 m with thermal cycling. Printing is for brackets, jigs and prototypes.

### F11. One giant pipeline and release-per-commit

`weather-station` CI runs the full EDA + CAD + release pipeline (~1–2 h) on every push and publishes a release for
every commit to `main`. The longest commit subjects run 337–509 characters. **For this project:** path-filtered CI jobs, fast
(< 10 min) default lane, hardware exports only on hardware changes or tags; semantic version tags; short commit
subjects with bodies.

### F12. Supply-chain coupling to one fab and scraped data

Parts selection is bound to JLCPCB/LCSC and to scrapers that the docs say are bot-blocked (LCSC search, findchips,
Mouser, Digi-Key; GitHub runners blocked by lceda.cn, hence a committed `jlc_reference.json`). Sonar-critical parts
(TI AFEs, pulsers, FPGAs, SoMs, piezocomposite) are mostly **not** JLC basic parts. **For this project:** a BOM
with MPN + ≥ 2 distributors, stock checked through an official API (Nexar/Octopart or distributor APIs) where
available, and **lifecycle/long-lead review** at every gate.

## 3. Patterns worth keeping

| Pattern | Where it worked | How to apply here |
| --- | --- | --- |
| Single source of truth for geometry/pinouts (`spec.yaml`) | all three | `spec/` YAML for array geometry, frequencies, pinouts, mechanical envelope; read by firmware config, simulator, CAD and docs |
| Ports-and-adapters core, injected time, deterministic native tests | knx-dali-gateway, esp-measurement-platform | DSP/beamforming/tracking core is platform-free C++ (or Rust) tested on host with recorded and synthetic echoes |
| Simulator that serves the same API as the device | weather-station `mock_webui_server.py`, esp `webui_mock.py` | `sim/` streams synthetic or **recorded** frames over the real protocol, so the display app is developed without water |
| ngspice models asserted by tests | weather-station `hardware/sim/crown_us_link.py` | SPICE for TX/T-R/LNA; plus an acoustic array model (Field II / k-Wave class) for beam patterns |
| Parametric CadQuery with fit/print-rule tests | all three | brackets, mounts, test-tank fixtures and the dry box; fit tests against vendor STEP |
| Docker-pinned toolchains, reproducible builds, SHA256 manifests | all three | same, plus FPGA toolchain container (Vivado/Yosys) pinned |
| CRC-protected, versioned wire protocol in one shared header | weather-station `crown_protocol.hpp` | one versioned protocol spec (`docs/protocol.md` + generated codecs) for head ↔ display |
| Independent pre-order review skill that demands evidence | `.claude/skills/*review*` | `.devin/skills/` review per gate; "quantify everything; tests are not evidence" kept verbatim |
| OTA with rollback, merged first-flash image | weather-station, knx-dali-gateway | same for the head application processor (A/B rootfs or A/B app) and FPGA bitstream |
| Explicit safety/regulatory section | knx-dali-gateway AGENTS.md | `docs/risks.md`: HV, battery, RED/EMC, patents |
