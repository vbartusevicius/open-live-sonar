<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme-banner-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/readme-banner-light.svg">
    <img alt="Open Live Sonar — 512 kHz phased-array imaging sonar painting a live 120-degree riverbed fan" src="docs/assets/readme-banner-light.svg" width="840">
  </picture>
</p>

<h1 align="center">Open Live Sonar</h1>

<p align="center">
  <strong>Open-source `4×64` wideband FDM-MIMO imaging sonar for shallow, stony water — the legacy 32/64/128-channel phased-array head is the fallback.</strong>
</p>

<p align="center">
  <a href="https://github.com/vbartusevicius/open-live-sonar/actions/workflows/ci.yml"><img src="https://github.com/vbartusevicius/open-live-sonar/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
  <img src="https://img.shields.io/badge/Status-Archived-6b7280" alt="Status: archived">
  <img src="https://img.shields.io/badge/Primary-4%C3%9764%20FDM--MIMO-0e7490" alt="Primary 4 by 64 FDM-MIMO">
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

> [!CAUTION]
> **This project is stopped and archived (2026-12-31). Do not order or build the boards, including those in the
> published releases.** No unit was ever built and nothing was measured in water.
>
> - **The boards are not ready.** A circuit audit of all five boards found faults that block an order.
> - **Fire hazard: do not build the battery pod.** Its guide tells you to remove the cells' protection boards, and the
>   pod does not replace them.
> - **It costs too much.** The redesign that worked best in simulation was estimated at EUR 2,300 to 3,300 in parts,
>   too much for a home-built fishing sonar.
>
> The app, simulator, signal processing and documents stay here for anyone who wants to learn from them or reuse them.
> All range, beam and detection figures are computed, not measured. Issues and pull requests are no longer followed.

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
  TX["4× PZT-4 TX strips<br/>400–795 kHz simultaneous CHIRPs"] --> A["64× PVDF-on-PCB RX<br/>corner-symmetric virtual array"]
  A --> RX["2× 32-ch zero-BGA AFE cards<br/>OPA2810 + stepped TGC"]
  RX --> ADC["64× ADS7046<br/>2.40 MSPS synchronous"]
  ADC --> FPGA["ECP5 in-head DDC<br/>480 kSPS complex baseband"]
  FPGA -- "Potted Cat6<br/>1000BASE-T" --> POD["Wader-Pocket Pod<br/>12 V LiFePO4 + Wi-Fi"]
  POD -- "UDP / WS" --> APP["Android Phone / Tablet<br/>C++20 DSP + WebGL2"]
```

1. **Four simultaneous TX bands:** Four corner-symmetric narrowband PZT-4 strips transmit left/right-balanced `95 kHz` LFM CHIRP bands across `400–795 kHz` (ADR-0039).
2. **Wideband PVDF capture:** Sixty-four PVDF-on-PCB elements feed `OPA2810` front ends with mandatory stepped analog TGC and synchronous `ADS7046` ADCs.
3. **In-head bandwidth reduction:** An ECP5 performs multiplier-free `f_s/4` quadrature mixing and decimation, streaming complex baseband over `1000BASE-T` to the phone app.

---

## Hardware

**Primary:** the `4×64` wideband FDM-MIMO head in [`docs/mimo-virtual-array.md`](docs/mimo-virtual-array.md) (ADR-0039/0040). **Fallback:** the modular `32 → 64 → 128 channel` PZT Stake head documented below. The enclosure/PCB images are still that fallback design; no MIMO housing is approved.

| Subsystem | **Fallback 32-ch Stake Head** | **Fallback 128-ch Stake Head** |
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

1. **Do not order yet as a production build:** ADR-0040 allows exactly one measurement-first `4×64` PCB set only after the electrical, assembly, supply, firmware and owner-safety gates pass; a board audit is still open.
2. **Primary transducers:** source off-the-shelf `110 µm` PVDF film and stock PZT-4 TX strips per ADR-0039. The custom `32×1/128×1` plate RFQ belongs to the fallback path.
3. **No housing/CNC spend before measured G1 data** (ADR-0040). Fallback enclosure instructions remain in the legacy docs.
4. **Flash &amp; connect:** JTAG-flash the `4×64` MIMO ECP5 bitstream once, sideload `open-live-sonar-app.apk`, and join the Pocket Pod Wi-Fi 6 AP.

<details>
<summary><strong>CI Release Bundles &amp; FPGA OTA details</strong> (<a href="https://github.com/vbartusevicius/open-live-sonar/releases">Releases</a>)</summary>

<br>

| File | Use |
| :--- | :--- |
| [`open-live-sonar-mimo-4x64-firmware.zip`](https://github.com/vbartusevicius/open-live-sonar/releases/latest) | `4×64` MIMO ECP5 `.bit` (SRAM + SPI-flash) + `.lpf` + timing/utilization reports + signal-flow diagram |
| [`open-live-sonar-pocket-pod.zip`](https://github.com/vbartusevicius/open-live-sonar/releases/latest) | Pocket Pod STLs/STEPs + `pocket-poe` Gerbers, JLCPCB BOM/CPL &amp; external BOMs |
| [`open-live-sonar-app.apk`](https://github.com/vbartusevicius/open-live-sonar/releases/latest) | Sideloadable Android app (32/128-ch `FLS1` streams; `4×64` support not written yet) |
| [`SHA256SUMS.txt`](https://github.com/vbartusevicius/open-live-sonar/releases/latest) | SHA-256 checksums of all release assets |

*The legacy `32/64/128`-channel stake head is archived in `archive/legacy-32-128ch-2026-12-27.zip` (ADR-0041); its firmware/hardware bundles are no longer released. The `4×64` MIMO boards are pre-prototype and not shipped as orderable fab.*

</details>

---

## Development

| Folder | Contents |
| :--- | :--- |
| [`dsp/`](dsp/) | Pure portable C++20 sonar DSP core (Marczak `c(T)`, CHIRP FIR, bistatic DAS &amp; Fresnel-FFT, WASM C ABI) |
| [`sim/`](sim/) | Synthetic shallow-river acoustic echo simulator streaming `FLS1` UDP |
| [`fpga/`](fpga/) | Amaranth HDL ECP5 gateware (`4×64` MIMO capture, Fresnel-FFT, safety interlocks, OTA, cocotb/Verilator) |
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
