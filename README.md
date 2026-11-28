# Open Live Sonar

[![CI](https://github.com/vbartusevicius/open-live-sonar/actions/workflows/ci.yml/badge.svg)](https://github.com/vbartusevicius/open-live-sonar/actions/workflows/ci.yml)

Open-source modular **512 kHz live phased-array imaging sonar** built for shallow stony rivers (**Neris**: ≈ 90–100 m
wide, 0.75–2 m deep, 0.6–1.9 m/s) and lakes. Unlike single-beam castable echosounders, it forms a live **120°
phased-array fan** (`~2.8°` thin elevation slab for 15–40 m shallow reach in **Perspective** mode; **Forward/Down** by
rotating 90° in the pole clamp) streaming over potted Cat6 (`1000BASE-T` + passive PoE) to a splash-proof `Wi-Fi 6`
wader-pocket pod and an **Android phone or tablet**.

> [!NOTE]
> **Phase 0 pre-hardware baseline.** Verified by C++20 DSP & WebAssembly unit tests, cocotb/Verilator ECP5 gateware
> verification, end-to-end Gate G0 acoustic simulation (`sim/ -> dsp/ -> app/`), KiCad 10 DRC/DFM/SPICE checks, and
> exact-solid CadQuery fit & seal-budget tests. No physical hardware has been fabricated or water-tested yet.

<table>
  <tr>
    <td width="46%"><img src="docs/images/hero-enclosures.png" alt="Open Live Sonar 32-ch, 128-ch Stake heads and Pocket Pod 3D render"></td>
    <td width="54%"><img src="docs/images/app-live-sim.gif" alt="Live 120-degree sonar fan from C++20 simulator via FLS1 UDP and WebAssembly"></td>
  </tr>
</table>

<p align="center">
  <a href="#downloads">Downloads</a> ·
  <a href="#live-app">Live App</a> ·
  <a href="#hardware">Hardware</a> ·
  <a href="#building-one">Building one</a> ·
  <a href="#firmware">Firmware</a> ·
  <a href="#development">Development</a>
</p>

---

## Downloads

Every commit to `main` that passes CI publishes a UTC-timestamped release (`YYYY.MM.DD.HHMM`) on
**[Releases](https://github.com/vbartusevicius/open-live-sonar/releases)**:

| File | Use |
| --- | --- |
| [`open-live-sonar-32ch-hardware.zip`](https://github.com/vbartusevicius/open-live-sonar/releases/latest) | **32-ch Stake head + Pocket Pod** manufacturing package: `enclosure/` (STLs, CNC STEPs/DXFs, mechanical BOM, drawings), `boards/` (Gerbers, JLCPCB BOM/CPL, LCSC/external BOMs, routed PCBs & views), and `pzt/` (32-ch array plate & TX strip RFQ drawings + specs) |
| [`open-live-sonar-128ch-hardware.zip`](https://github.com/vbartusevicius/open-live-sonar/releases/latest) | **128-ch Stake head + Pocket Pod** manufacturing package: `enclosure/` (128-ch ASA-CF + pocket-pod STLs/STEPs/DXFs/BOM), `boards/` (`carrier-128`, `rx-front-32`, `rx-adc-32`, `tx-board`, `pocket-poe`), and `pzt/` (128-ch one-piece array plate & TX strip RFQ) |
| [`open-live-sonar-32ch-firmware.zip`](https://github.com/vbartusevicius/open-live-sonar/releases/latest) | **32-ch ECP5 firmware**: `fls_colorlight_32ch_multiboot.bit` (initial JTAG flash with Golden + Primary slots), `fls_colorlight_32ch.bit` (in-app Wi-Fi OTA update), `.lpf`, timing/utilization report, and signal-flow diagram |
| [`open-live-sonar-128ch-firmware.zip`](https://github.com/vbartusevicius/open-live-sonar/releases/latest) | **128-ch ECP5 firmware**: `fls_colorlight_128ch_multiboot.bit` (initial JTAG flash), `fls_colorlight_128ch.bit` (in-app Wi-Fi OTA update), `.lpf`, timing/utilization report, and signal-flow diagram |
| [`open-live-sonar-app.apk`](https://github.com/vbartusevicius/open-live-sonar/releases/latest) | **Android display app** (Capacitor + WebGL2 + C++20 `dsp/` WASM): sideloadable APK; auto-adapts to 32-ch and 128-ch Stake heads over `FLS1` |
| [`SHA256SUMS.txt`](https://github.com/vbartusevicius/open-live-sonar/releases/latest) | SHA-256 checksums of all release assets above |

---

## Live App

One TypeScript + WebGL2 codebase ([`app/`](app/)) runs the **exact C++20 [`dsp/`](dsp/) core compiled to
WebAssembly** (`161 × 238` polar resolution over `FLS1`, Marczak `c(T)`, 4 °C TVG, Color Gain, Color Limit, 3×3 Noise
Reject, Fish Trails, MTI Doppler, and 5 palettes) and ships as a sideloadable `sensorLandscape` Android APK via
Capacitor (full-bleed live fan, bottom quick-bar, non-modal **Tune** rail for `DSP / Color / Carrier`, and full-screen
**Settings** for `Connection / Recordings / Firmware`):

| 128-ch Stake Head (`0.74°`, Amber Gold) | 32-ch Stake Head (`2.96°`, identical Neris scene) |
| :---: | :---: |
| [<img src="docs/images/app-live-128ch.png" alt="Live 128-ch WebGL2 sonar fan">](docs/images/app-live-128ch.png) | [<img src="docs/images/app-live-32ch.png" alt="Live 32-ch WebGL2 sonar fan">](docs/images/app-live-32ch.png) |
| Fallen tree limbs, 75 cm salmon & 60 cm asp w/ trails, 18-fish bait school, cast lure & gravel bar | Honest 4× wider beamwidth from the same C++20 `BistaticFresnelFftBeamformer` — auto-adapts from `FLS1` |

[<img src="docs/images/app-live-menu.png" alt="Black Emerald palette with non-modal Tune rail">](docs/images/app-live-menu.png)
*Black Emerald palette with the non-modal **Tune** rail (`DSP / Color / Carrier`) keeping ~75% of the live sonar visible.*

---

## Hardware

Modular **32 → 64 → 128 channel** Stake head sharing one replicated 32-ch split RX module (`rx-front-32` + `rx-adc-32`),
one `tx-board`, one `Colorlight i9 v7.2` (`LFE5U-45F`) FPGA module, and one splash-proof `Wi-Fi 6` wader-pocket pod:

| | **32-ch Stake Head** (P0) | **128-ch Stake Head** (P1/P2) |
| --- | --- | --- |
| Array & angular resolution | `32 × 1` (50 mm row, 1.49 mm pitch), `2.96°` broadside | `128 × 1` one-piece plate (194.7 mm), `0.74°` broadside |
| Sector & elevation slab | 120° live fan, `~2.8°` vertical slab | 120° live fan, `~2.8°` vertical slab |
| Shell & 5 m IP68 seal | FDM `ASA` + CNC `SUS304` L-bezels + Hard-PU fill + O-rings | FDM `ASA-CF` + CNC `SUS304` L-bezels + Hard-PU fill + O-rings |
| Boards | `carrier`, 1× `rx-front-32`, 1× `rx-adc-32`, `tx-board`, `pocket-poe` | `carrier-128`, 4× `rx-front-32`, 4× `rx-adc-32`, `tx-board`, `pocket-poe` |
| TX Pulser & safety | 50–200 Vpp LFM CHIRP / CW, `±110 V` HW OVP, `< 5 s` bleed, foil submersion inhibit | same |
| Dry-side Pocket Pod | 4S 74 Wh Li-Po + `pocket-poe` 12 V PoE + Cudy TR3000 `Wi-Fi 6` AP bridge | same |

### Exploded 3D Enclosures (Front & Back Isometric)

![32-ch Stake head exploded front and back isometric](docs/images/enclosure-32ch-exploded.png)

![128-ch Stake head exploded front and back isometric](docs/images/enclosure-128ch-exploded.png)

![Wader-Pocket Pod exploded front and back isometric](docs/images/enclosure-pocket-pod-exploded.png)

### 3D PCB Suite (KiCad 10 Raytraced)

![32-ch Stake head and Pocket Pod PCBs raytraced 3D](docs/images/pcb-32ch.png)

![128-ch ECP5 carrier PCB raytraced 3D](docs/images/pcb-128ch.png)

<details>
<summary><b>Individual 3D PCB renders (top &amp; bottom raytraced PNGs)</b></summary>

<br>

| Board | Top (3D) | Bottom (3D) |
| --- | :---: | :---: |
| `carrier` (32-ch) | [<img src="docs/images/pcb/carrier-top.png" width="320">](docs/images/pcb/carrier-top.png) | [<img src="docs/images/pcb/carrier-bottom.png" width="320">](docs/images/pcb/carrier-bottom.png) |
| `carrier-128` (128-ch) | [<img src="docs/images/pcb/carrier-128-top.png" width="320">](docs/images/pcb/carrier-128-top.png) | [<img src="docs/images/pcb/carrier-128-bottom.png" width="320">](docs/images/pcb/carrier-128-bottom.png) |
| `rx-front-32` | [<img src="docs/images/pcb/rx-front-32-top.png" width="320">](docs/images/pcb/rx-front-32-top.png) | [<img src="docs/images/pcb/rx-front-32-bottom.png" width="320">](docs/images/pcb/rx-front-32-bottom.png) |
| `rx-adc-32` | [<img src="docs/images/pcb/rx-adc-32-top.png" width="320">](docs/images/pcb/rx-adc-32-top.png) | [<img src="docs/images/pcb/rx-adc-32-bottom.png" width="320">](docs/images/pcb/rx-adc-32-bottom.png) |
| `tx-board` | [<img src="docs/images/pcb/tx-board-top.png" width="320">](docs/images/pcb/tx-board-top.png) | [<img src="docs/images/pcb/tx-board-bottom.png" width="320">](docs/images/pcb/tx-board-bottom.png) |
| `pocket-poe` | [<img src="docs/images/pcb/pocket-poe-top.png" width="320">](docs/images/pcb/pocket-poe-top.png) | [<img src="docs/images/pcb/pocket-poe-bottom.png" width="320">](docs/images/pcb/pocket-poe-bottom.png) |

</details>

Full architecture, acoustic budgets, and mechanical tolerance stacks: [docs/architecture.md](docs/architecture.md) ·
[docs/acoustics.md](docs/acoustics.md) · [docs/feasibility.md](docs/feasibility.md) ·
[docs/mechanical-fixing.md](docs/mechanical-fixing.md) · [docs/modular-design.md](docs/modular-design.md).

---

## Building one

1. **Order the PCBs & assembly:** Upload the per-board Gerbers, `*_bom_jlc.csv`, and `*_cpl_jlc.csv` from `boards/` in
   your chosen `open-live-sonar-<32ch|128ch>-hardware.zip` (JLCPCB + `order_elsewhere.csv` for Mouser/DigiKey/TME items;
   see [docs/build-plan-32ch.md](docs/build-plan-32ch.md)).
2. **Order the PZT plate & TX strip:** Send the `pzt/` folder (`array-plate-*-rfq.svg`, `rfq-array-plate.md`,
   `acoustic-stack.md`) to the piezo vendor (never reflow PZT; spring-pin contact only).
3. **Print & CNC the enclosure:** Print `enclosure/head/stl/` and `enclosure/pocket-pod/stl/` in ASA (32-ch) or ASA-CF
   (128-ch) at 100 % infill, ≥ 5 perimeters; order the CNC `SUS304` L-bezels, laser-cut ribs, and pole clamp from
   `enclosure/head/*.step` & `*.dxf`.
4. **Flash & connect:** Flash the multiboot bitstream once via JTAG (`open-live-sonar-<32ch|128ch>-firmware.zip`),
   install `open-live-sonar-app.apk` on your Android phone/tablet, join the Pocket Pod Wi-Fi 6 AP, and connect.

---

## Firmware

Both 32-ch and 128-ch ECP5 bitstreams (`Colorlight i9 v7.2` `LFE5U-45F`) ship with a write-protected **Golden** fallback
image (`0x000000–0x1FFFFF`) and an over-Wi-Fi updatable **Primary** slot (`≥ 0x200000`, `SW-1`):

- **Initial JTAG flash:** write `fls_colorlight_<32ch|128ch>_multiboot.bit` to the W25Q64 SPI flash.
- **Field updates:** pick `fls_colorlight_<32ch|128ch>.bit` directly inside the Android app (**Wi-Fi OTA Flash** panel) —
  updates over `FLS1` `OTA_CMD` with automatic retries and CRC32 verification before rebooting.

---

## Development

| Folder | Contents |
| --- | --- |
| [`dsp/`](dsp/) | Pure portable C++20 sonar DSP core (Marczak `c(T)`, CHIRP FIR, bistatic DAS & Fresnel-FFT, TVG/MTI/palettes, WASM C ABI) |
| [`sim/`](sim/) | Synthetic shallow-river acoustic echo simulator invoking compiled C++20 `dsp/` and streaming `FLS1` UDP |
| [`fpga/`](fpga/) | Amaranth HDL ECP5 gateware (32/128-ch capture, Fresnel-FFT, Doppler, safety interlocks, OTA, cocotb/Verilator tests) |
| [`app/`](app/) | TypeScript + WebGL2 + Capacitor Android app wrapping compiled `dsp/` WebAssembly + UDP↔WebSocket bridge |
| [`hardware/`](hardware/) | Automated schematic-as-code, OR-Tools CP-SAT placer, FastRoute, KiCad DRC/DFM/SPICE verification gate |
| [`mechanical/`](mechanical/) | Parametric CadQuery 5 m IP68 Stake head & Pocket Pod enclosures + tolerance/seal tests |
| [`tools/`](tools/) | Acoustic budgets, `FLS1` protocol reference, SVG drawings, 3D renderers, release packager, doc checks |

```bash
# Live simulator -> FLS1 UDP -> WebSocket bridge -> WebGL2/WASM App preview (http://127.0.0.1:5173/?ws=ws://127.0.0.1:8080)
bash app/scripts/dev_sim.sh 128 neris-fish

# Run all verification suites in pinned Docker containers
python3 tools/check_docs.py
docker compose run --rm -T cad -m pytest -c mechanical/pytest.ini mechanical/tests -q
docker compose run --rm -T pcb -m pytest -c hardware/pytest.ini hardware/pipeline/tests -q
docker compose run --rm -T --entrypoint bash fpga -c "cmake -S dsp -B build/dsp -DCMAKE_BUILD_TYPE=Release && cmake --build build/dsp -j && ctest --test-dir build/dsp --output-on-failure && python3 -m pytest tools/protocol/tests -q && python3 -m pytest -c sim/pytest.ini sim/tests -q && python3 -m pytest -c fpga/pytest.ini fpga/tests -q"
docker compose run --rm -T app "cmake -S dsp -B build/dsp-app -DCMAKE_BUILD_TYPE=Release && cmake --build build/dsp-app -j && emcmake cmake -S dsp -B build/dsp-wasm -DCMAKE_BUILD_TYPE=Release && cmake --build build/dsp-wasm -j && cd app && npm ci && npm run typecheck && FLS_DSP_SIM_BIN=/work/build/dsp-app/fls_dsp_sim npm test && npm run build"

# Refresh 3D PCB renders & CAD GLBs
docker compose run --rm -T pcb tools/render_pcb_3d.py
docker compose run --rm -T cad tools/export_cad_meshes.py
```

Rules, ADRs, requirements, roadmap, and risk register: [AGENTS.md](AGENTS.md) · [docs/decisions/](docs/decisions/) ·
[docs/requirements.md](docs/requirements.md) · [docs/roadmap.md](docs/roadmap.md) · [docs/risks.md](docs/risks.md).
