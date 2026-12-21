<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme-banner-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/readme-banner-light.svg">
    <img alt="Open Live Sonar — 512 kHz phased-array imaging sonar painting a live 120-degree riverbed fan" src="docs/assets/readme-banner-light.svg" width="840">
  </picture>
</p>

<h1 align="center">Open Live Sonar</h1>

<p align="center">
  <strong>Open-source 512 kHz phased-array sonar that paints a live 120° fan of the riverbed on your phone — built for shallow, stony water.</strong>
</p>

<p align="center">
  <a href="https://github.com/vbartusevicius/open-live-sonar/actions/workflows/ci.yml"><img src="https://github.com/vbartusevicius/open-live-sonar/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
  <img src="https://img.shields.io/badge/Stage-Phase%200%20Pre--Hardware-d97706" alt="Stage: Phase 0 Pre-Hardware">
  <img src="https://img.shields.io/badge/Frequency-512%20kHz%20%C2%B7%2032%2F128--ch-0e7490" alt="512 kHz 32 and 128 channel">
  <img src="https://img.shields.io/badge/DSP-C%2B%2B20%20WASM%20%2B%20ECP5-2ea043" alt="C++20 WASM and ECP5 FPGA">
</p>

<p align="center">
  <a href="#try-it-in-60-seconds">Try It in 60s</a> ·
  <a href="#live-app">Live App</a> ·
  <a href="#how-it-works">How It Works</a> ·
  <a href="#hardware">Hardware</a> ·
  <a href="#build-one">Build One</a> ·
  <a href="#development">Development</a>
</p>

<table>
  <tr>
    <td width="46%"><img src="docs/images/hero-enclosures.png" alt="Open Live Sonar 32-ch, 128-ch Stake heads and Pocket Pod 3D render"></td>
    <td width="54%"><img src="docs/images/app-live-sim.gif" alt="Live 120-degree sonar fan rendered from C++20 simulator via FLS1 UDP and WebAssembly"></td>
  </tr>
</table>

> [!NOTE]
> **Phase 0 pre-hardware baseline (`0` physical units built, `bench_results: []`).** Verified by C++20 DSP &amp; WebAssembly tests, cocotb/Verilator ECP5 gateware checks, end-to-end Gate G0 acoustic simulation (`sim/ -> dsp/ -> app/`), KiCad 10 DRC/DFM/SPICE checks, and CadQuery fit/seal checks. Range and beamwidth figures are computed (`tools/acoustics/array_budget.py`) and untested in water (`product/state.yaml`).

---

## Try It in 60 Seconds

Launch the C++20 shallow-river acoustic simulator streaming `FLS1` UDP packets into the live WebGL2 + WebAssembly sonar app:

```bash
bash app/scripts/dev_sim.sh 128 neris-fish
# Open http://127.0.0.1:5173/?ws=ws://127.0.0.1:8080
```

*Switch `128` to `32` to compare the 32-ch (`2.96°`) vs. 128-ch (`0.74°`) beamwidth on the exact same Neris river scene.*

---

## Live App

One TypeScript + WebGL2 codebase ([`app/`](app/)) runs the **exact C++20 [`dsp/`](dsp/) core compiled to WebAssembly** (`161 × 238` polar grid, Marczak `c(T)`, 4 °C TVG, Color Gain/Limit, 3×3 Noise Reject, Fish Trails, MTI Doppler, 5 palettes) and packages as a sideloadable Android APK via Capacitor.

| 128-ch Stake Head (`0.74°`, Amber Gold) | 32-ch Stake Head (`2.96°`, identical Neris scene) |
| :---: | :---: |
| [<img src="docs/images/app-live-128ch.png" alt="Live 128-ch WebGL2 sonar fan showing fallen tree, salmon, asp and bait school">](docs/images/app-live-128ch.png) | [<img src="docs/images/app-live-32ch.png" alt="Live 32-ch WebGL2 sonar fan on identical shallow river scene">](docs/images/app-live-32ch.png) |
| Fallen tree limbs, 75 cm salmon &amp; 60 cm asp with trails, 18-fish school &amp; gravel bar | Honest 4× wider beamwidth from the same `BistaticFresnelFftBeamformer` |

[<img src="docs/images/app-live-menu.png" alt="Black Emerald palette with non-modal Tune rail keeping 75 percent of the live sonar visible">](docs/images/app-live-menu.png)
*Black Emerald palette with the non-modal **Tune** rail (`DSP / Color / Carrier`) keeping ~75% of the live fan visible.*

---

## How It Works

```mermaid
flowchart LR
  TX["tx-board<br/>50–200 Vpp LFM CHIRP"] --> A["512 kHz Array<br/>32 / 128-ch · 2.8° Slab"]
  A --> RX["rx-front-32 + rx-adc-32<br/>LNA · Tayloe I/Q · ADS131M08"]
  RX --> FPGA["Colorlight i9 (ECP5-45F)<br/>Capture · Fresnel-FFT · Safety"]
  FPGA -- "Potted Cat6<br/>1000BASE-T + 12–24 V PoE" --> POD["Wader-Pocket Pod<br/>4S Li-Po + Wi-Fi 6 AP"]
  POD -- "FLS1 UDP / WS" --> APP["Android Phone / Tablet<br/>WebGL2 + C++20 WASM"]
```

1. **Thin-slab illumination:** The `tx-board` fires a `50–200 Vpp` CHIRP pulse (`±110 V` HW OVP, `< 5 s` bleed, capacitive out-of-water inhibit) into a `~2.8°` elevation fan built for `0.75–2 m` shallow rivers (`Perspective` horizontal, or rotate `90°` in the pole clamp for `Forward/Down`).
2. **Coherent multi-channel capture:** Replicated 32-ch modules (`rx-front-32` + `rx-adc-32`) amplify, I/Q-demodulate, and digitize every element coherently into the `Colorlight i9` ECP5 FPGA.
3. **Real-time phone display:** Raw/beamformed frames stream over potted Cat6 to the splash-proof `Wi-Fi 6` wader-pocket pod and render at live ping rates in WebGL2.

---

## Hardware

Modular **32 → 64 → 128 channel** Stake head (plus active Branch B `4×64` wideband FDM-MIMO exploration in [`docs/mimo-virtual-array.md`](docs/mimo-virtual-array.md)) sharing one replicated 32-ch RX stack, one `Colorlight i9 v7.2` FPGA SOM, and one `Wi-Fi 6` Pocket Pod:

| Subsystem | **32-ch Stake Head** (P0) | **128-ch Stake Head** (P1/P2) |
| :--- | :--- | :--- |
| Array &amp; computed resolution | `32 × 1` (`50 mm`, `1.49 mm` pitch), `2.96°` broadside | `128 × 1` (`194.7 mm` one-piece), `0.74°` broadside |
| Sector &amp; elevation slab | `120°` live fan, `~2.8°` vertical slab (`15–40 m` target) | `120°` live fan, `~2.8°` vertical slab |
| Housing (5 m seal target, untested) | FDM `ASA` + CNC `SUS304` L-bezels + Hard-PU + O-rings | FDM `ASA-CF` + CNC `SUS304` L-bezels + Hard-PU + O-rings |
| PCB suite | `carrier`, `1× rx-front-32`, `1× rx-adc-32`, `tx-board`, `pocket-poe` | `carrier-128`, `4× rx-front-32`, `4× rx-adc-32`, `tx-board`, `pocket-poe` |
| Dry-side Pocket Pod | `4S 74 Wh` Li-Po + `pocket-poe` + `Cudy TR3000` Wi-Fi 6 AP | Same |

<details>
<summary><strong>Exploded 3D enclosures &amp; raytraced KiCad 10 PCB renders</strong></summary>

<br>

![32-ch Stake head exploded front and back isometric](docs/images/enclosure-32ch-exploded.png)

![128-ch Stake head exploded front and back isometric](docs/images/enclosure-128ch-exploded.png)

![Wader-Pocket Pod exploded front and back isometric](docs/images/enclosure-pocket-pod-exploded.png)

![32-ch Stake head and Pocket Pod PCBs raytraced 3D](docs/images/pcb-32ch.png)

![128-ch ECP5 carrier PCB raytraced 3D](docs/images/pcb-128ch.png)

| Board | Top (3D) | Bottom (3D) |
| :--- | :---: | :---: |
| `carrier` (32-ch) | [<img src="docs/images/pcb/carrier-top.png" alt="carrier 32-ch PCB top 3D render" width="320">](docs/images/pcb/carrier-top.png) | [<img src="docs/images/pcb/carrier-bottom.png" alt="carrier 32-ch PCB bottom 3D render" width="320">](docs/images/pcb/carrier-bottom.png) |
| `carrier-128` (128-ch) | [<img src="docs/images/pcb/carrier-128-top.png" alt="carrier-128 PCB top 3D render" width="320">](docs/images/pcb/carrier-128-top.png) | [<img src="docs/images/pcb/carrier-128-bottom.png" alt="carrier-128 PCB bottom 3D render" width="320">](docs/images/pcb/carrier-128-bottom.png) |
| `rx-front-32` | [<img src="docs/images/pcb/rx-front-32-top.png" alt="rx-front-32 PCB top 3D render" width="320">](docs/images/pcb/rx-front-32-top.png) | [<img src="docs/images/pcb/rx-front-32-bottom.png" alt="rx-front-32 PCB bottom 3D render" width="320">](docs/images/pcb/rx-front-32-bottom.png) |
| `rx-adc-32` | [<img src="docs/images/pcb/rx-adc-32-top.png" alt="rx-adc-32 PCB top 3D render" width="320">](docs/images/pcb/rx-adc-32-top.png) | [<img src="docs/images/pcb/rx-adc-32-bottom.png" alt="rx-adc-32 PCB bottom 3D render" width="320">](docs/images/pcb/rx-adc-32-bottom.png) |
| `tx-board` | [<img src="docs/images/pcb/tx-board-top.png" alt="tx-board PCB top 3D render" width="320">](docs/images/pcb/tx-board-top.png) | [<img src="docs/images/pcb/tx-board-bottom.png" alt="tx-board PCB bottom 3D render" width="320">](docs/images/pcb/tx-board-bottom.png) |
| `pocket-poe` | [<img src="docs/images/pcb/pocket-poe-top.png" alt="pocket-poe PCB top 3D render" width="320">](docs/images/pcb/pocket-poe-top.png) | [<img src="docs/images/pcb/pocket-poe-bottom.png" alt="pocket-poe PCB bottom 3D render" width="320">](docs/images/pcb/pocket-poe-bottom.png) |

</details>

Deep engineering docs: [Architecture](docs/architecture.md) · [Acoustics](docs/acoustics.md) · [Feasibility](docs/feasibility.md) · [Mechanical Fixing](docs/mechanical-fixing.md) · [Modular Design](docs/modular-design.md) · [4×64 MIMO](docs/mimo-virtual-array.md).

---

## Build One

1. **Order PCBs &amp; assembly:** Upload Gerbers, `*_bom_jlc.csv`, and `*_cpl_jlc.csv` from `boards/` (see [docs/build-plan-32ch.md](docs/build-plan-32ch.md)).
2. **Order PZT array plate &amp; TX strip:** Send `pzt/` (`array-plate-*-rfq.svg`, `rfq-array-plate.md`, `acoustic-stack.md`) to your piezo vendor (*never reflow PZT; spring-pin contact only*).
3. **Print &amp; CNC enclosure:** Print ASA (`32-ch`) or ASA-CF (`128-ch`) at `100%` infill / `≥ 5` perimeters + epoxy interior coat; CNC `SUS304` L-bezels and pole clamp from `*.step`/`*.dxf`.
4. **Flash &amp; connect:** JTAG-flash the multiboot bitstream once (Golden fallback + Wi-Fi OTA Primary slot), sideload `open-live-sonar-app.apk`, and join the Pocket Pod Wi-Fi 6 AP.

<details>
<summary><strong>CI Release Bundles &amp; FPGA OTA details</strong> (<a href="https://github.com/vbartusevicius/open-live-sonar/releases">Releases</a>)</summary>

<br>

| File | Use |
| :--- | :--- |
| [`open-live-sonar-32ch-hardware.zip`](https://github.com/vbartusevicius/open-live-sonar/releases/latest) | 32-ch Stake head + Pocket Pod STLs, CNC STEPs/DXFs, Gerbers, BOM/CPL &amp; PZT RFQ |
| [`open-live-sonar-128ch-hardware.zip`](https://github.com/vbartusevicius/open-live-sonar/releases/latest) | 128-ch Stake head + Pocket Pod manufacturing package |
| [`open-live-sonar-32ch-firmware.zip`](https://github.com/vbartusevicius/open-live-sonar/releases/latest) | 32-ch ECP5 multiboot JTAG `.bit` + Wi-Fi OTA `.bit` + `.lpf` &amp; utilization report |
| [`open-live-sonar-128ch-firmware.zip`](https://github.com/vbartusevicius/open-live-sonar/releases/latest) | 128-ch ECP5 multiboot JTAG `.bit` + Wi-Fi OTA `.bit` |
| [`open-live-sonar-app.apk`](https://github.com/vbartusevicius/open-live-sonar/releases/latest) | Sideloadable Android app (auto-adapts to 32-ch &amp; 128-ch over `FLS1`) |
| [`SHA256SUMS.txt`](https://github.com/vbartusevicius/open-live-sonar/releases/latest) | SHA-256 checksums of all release assets |

*Initial JTAG flash writes `fls_colorlight_<32ch|128ch>_multiboot.bit` to W25Q64 (`0x000000–0x1FFFFF` write-protected Golden slot); subsequent updates flash `fls_colorlight_<32ch|128ch>.bit` over Wi-Fi inside the Android app with CRC32 verification.*

</details>

---

## Development

| Folder | Contents |
| :--- | :--- |
| [`dsp/`](dsp/) | Pure portable C++20 sonar DSP core (Marczak `c(T)`, CHIRP FIR, bistatic DAS &amp; Fresnel-FFT, WASM C ABI) |
| [`sim/`](sim/) | Synthetic shallow-river acoustic echo simulator streaming `FLS1` UDP |
| [`fpga/`](fpga/) | Amaranth HDL ECP5 gateware (32/128-ch capture, Fresnel-FFT, safety interlocks, OTA, cocotb/Verilator) |
| [`app/`](app/) | TypeScript + WebGL2 + Capacitor Android app wrapping compiled `dsp/` WASM |
| [`hardware/`](hardware/) | Automated schematic-as-code, OR-Tools CP-SAT placer, FastRoute, KiCad DRC/DFM/SPICE gate |
| [`mechanical/`](mechanical/) | Parametric CadQuery 5 m Stake head &amp; Pocket Pod enclosures + tolerance/seal tests |
| [`tools/`](tools/) | Acoustic budgets, `FLS1` protocol reference, SVG drawings, 3D renderers, doc checks |

<details>
<summary><strong>Docker verification &amp; 3D render commands</strong></summary>

```bash
python3 tools/check_docs.py
docker compose run --rm -T cad -m pytest -c mechanical/pytest.ini mechanical/tests -q
docker compose run --rm -T pcb -m pytest -c hardware/pytest.ini hardware/pipeline/tests -q
docker compose run --rm -T --entrypoint bash fpga -c "cmake -S dsp -B build/dsp -DCMAKE_BUILD_TYPE=Release && cmake --build build/dsp -j && ctest --test-dir build/dsp --output-on-failure && python3 -m pytest tools/protocol/tests -q && python3 -m pytest -c sim/pytest.ini sim/tests -q && python3 -m pytest -c fpga/pytest.ini fpga/tests -q"
docker compose run --rm -T app "cmake -S dsp -B build/dsp-app -DCMAKE_BUILD_TYPE=Release && cmake --build build/dsp-app -j && emcmake cmake -S dsp -B build/dsp-wasm -DCMAKE_BUILD_TYPE=Release && cmake --build build/dsp-wasm -j && cd app && npm ci && npm run typecheck && FLS_DSP_SIM_BIN=/work/build/dsp-app/fls_dsp_sim npm test && npm run build"

# Refresh 3D PCB renders & CAD GLBs
docker compose run --rm -T pcb tools/render_pcb_3d.py
docker compose run --rm -T cad tools/export_cad_meshes.py
```

</details>

Rules, ADRs, requirements, roadmap, and risk register: [AGENTS.md](AGENTS.md) · [docs/decisions/](docs/decisions/) · [docs/requirements.md](docs/requirements.md) · [docs/roadmap.md](docs/roadmap.md) · [docs/risks.md](docs/risks.md).

## Licensing

Hardware designs are licensed under CERN-OHL-S-2.0
(CERN-OHL-P-2.0 for separately identified permissive documentation).
Firmware and software are dual-licensed under MIT or GPL-3.0-or-later.
Third-party GPL components remain GPL-licensed. See [LICENSE.md](LICENSE.md).
