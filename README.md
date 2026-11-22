# Open Live Sonar

> **Work in progress (Phase 0):** Active design, CAD, PCB, and simulation repository. No physical hardware has been
> fabricated or bench/water-validated yet; schematics, BOMs, gateware, and enclosure details are still evolving.

A modular **512 kHz live phased-array imaging sonar** built for wading, bank-reach poles, and boats on shallow stony
rivers (**Neris**: ≈ 90–100 m wide, mostly 0.75–2 m deep, 0.6–1.9 m/s) and lakes. Unlike single-beam castables
(Deeper, STRIKER Cast), it forms a live **120° phased-array sector** (`~2.8°` thin elevation slab for 15–40 m shallow
reach in **Perspective** mode; **Forward/Down** by rotating 90° in the pole clamp) on an Android phone or tablet.

- **Modular 32 → 64 → 128 channels:** Start with one 32-channel slot (`0.74°` center resolution at 128 ch) using a
  uniform `6.80 mm` vendor-diced PZT plate + `SUS304` `L`-bezel, `2×4` split RX module (`rx-front-32` + `rx-adc-32`),
  separate `50–200 Vpp` CHIRP PZT-4 TX strip (`tx-board`), and `Colorlight i9 v7.2` (`LFE5U-45F`) + `64 MB` HyperRAM
  `carrier` over potted Cat6 (`1000BASE-T` + `12–24 V` passive PoE) to a splash-proof `Wi-Fi 6` wader-pocket pod.
- **Secondary Float puck (P2):** Castable 16 → 32 ch ±30° down-looking puck sharing the front-end circuit, `dsp/`, and
  Capacitor Android app.

**Status:** Phase 0 (design & automated CAD/PCB/SPICE foundations; all 5 Stake-head PCBs routed `0/0` DRC-clean,
3D-fit & end-to-end `ngspice` verified in Docker). No physical hardware has been built or validated yet. Personal
project, ≈ €1,000 budget.

- Limits & physics: [docs/feasibility.md](docs/feasibility.md), [docs/acoustics.md](docs/acoustics.md)
- Architecture & modular costs: [docs/architecture.md](docs/architecture.md), [docs/modular-design.md](docs/modular-design.md)
- First 32-ch build, PZT RFQ & CAD: [docs/build-plan-32ch.md](docs/build-plan-32ch.md), [docs/rfq-array-plate.md](docs/rfq-array-plate.md), [docs/mechanical-fixing.md](docs/mechanical-fixing.md), [docs/cad.md](docs/cad.md)
- Decisions, requirements, roadmap & risks: [docs/decisions/](docs/decisions/), [docs/requirements.md](docs/requirements.md), [docs/roadmap.md](docs/roadmap.md), [docs/risks.md](docs/risks.md)
- Rules & commands for contributors and agents: [AGENTS.md](AGENTS.md)
