# Risks and open questions

Reviewed and updated 2026-11-21 against the consolidated `v2-1row-120deg` baseline (ADRs 0003–0037). Score: likelihood
(`L`) × impact (`I`), `1–5` each. The legacy `v2-1row-120deg` head was archived 2026-12-27 (ADR-0041); its risks
remain as fallback reference.

## 1. Risk register

| ID | Risk | L | I | Mitigation | Retire at |
| --- | --- | --- | --- | --- | --- |
| R-SHALLOW-1 | Perspective reach in 1–2 m river water limited by surface ripples, bed boulders, or sidelobes | 3 | 4 | Fixed 50 mm (`~2.8°`) tall row + Hann taper + pole tilt UI (`±0.1°` `ICM-42688-P`); measure reach in G1/G2 | G2 |
| R-LEVEL-1 | Pole/clamp vibration or current strumming blurs thin `2.8°` slab | 3 | 4 | Rigid stake, rounded bezel/shell, `32.768 kHz` TCXO-locked `ICM-42688-P` gyro + `64 MB` HyperRAM multi-ping stabilization | G3 |
| R-XDCR-1 | Vendor diced `6.80 mm` PZT plate quote/MOQ exceeds budget or crosstalk `> −30 dB` | 3 | 5 | Quote 4 vendors (`docs/rfq-array-plate.md` v7); mutual-coupling matrix in `dsp/`; `110 µm` PVDF-on-PCB fallback (ADR-0019) | G1 |
| R-PIN-1 | SMD spring-pin contact noise, fretting, or loss of stroke on PZT back pads | 3 | 3 | Gold crown pins on Ni/Au spots, shimmed `0.70 mm` nominal stroke, `0.30 mm` RTV on `SUS304` ribs (`−48 dB`), live `1 pF` `CAL` check | G2 |
| R-SEAL-1 | Water ingress at `SUS304` bezel Hard-PU joint, sanded FDM `ASA` O-ring bore, or `WetLink` potting | 3 | 5 | `100 %`-infill `ASA`/`ASA-CF` + wet-sanded bores + internal epoxy coat, `2.5 mm` / `4.0 mm` radial O-rings, `1.5 bar` pot + `≥ 100 MΩ @ 500 VDC` test | G3 |
| R-EMI-1 | `2.048 MHz` bucks, `75 V` flyback, or Cat6 PoE ripple couples into `µV` `OPA2836` LNAs | 3 | 4 | `LMR14030` PLL-locked to `2.048 MHz`, `TPS7A2045` `+5V_ANA` LDO (`> 67 dB` @ `2 MHz`), `HV` boost blanked during RX, `Quiet` `3W` trace spacing, FTP shield grounded at dry pod only | G2 |
| R-HV-1 | `50–200 Vpp` CHIRP pulser over-voltage, dry-air TX heating, or slow rail bleed | 2 | 4 | Hardware `TLV1702` `+110.3 V / −110.2 V` latch-off (`D606`), `99.8 kΩ` `< 3.6 s` bleed, `20 × 40 mm` top-wall capacitive foil (`J8`), `PZT-4` (`tan δ ≤ 0.4 %`) + `RT1` NTC | G1/G2 |
| R-ECP5-1 | `Colorlight i9 v7.2` board revision variance across sellers | 3 | 2 | Order 2+ pcs, inspect `v7.2` silkscreen & `3.3 V` `VCCIO`, leave `SODIMM Pin 41` unconnected (`i5` compatible), use `TE 1827341-4` `8.0 mm` Standard-Key socket | G1 |
| R-LINK-2 | `1000BASE-T` bit errors or Wi-Fi 6 drop between the dry-side router and Android app | 2 | 3 | `G2474CE` `1.5 kVrms` magnetics + Bob-Smith termination, `< 2.5 mm` pair skew, `5 GHz` AP bridge (router not chosen, ADR-0042), Capacitor network-binding foreground service | G2 |
| R-AUTO-3 | Autorouter or schematic generator introduces subtle layout/pinout defect missed by KiCad DRC | 2 | 4 | Datasheet pin-by-pin assertions, `clean_tracks.py` + `test_zero_same_layer_trace_overlaps`, 3D `J1`/`J5`/Z-clearance checks in `test_pcb_gate.py` | Continuous |
| R-WADE-1 | Wading hazard in fast `0.6–1.9 m/s` stony Neris current | 2 | 5 | Prefer bank-reach pole (`2–4 m`); wading belt + PFD; never wade in rapids | Always |
| R-BATT-1 | Li-ion safety in cold sealed Float puck (`P2`) or the bought head battery | 2 | 5 | Bought `12.8 V` LiFePO4 pack with BMS, its own charger and a `3 A` fuse for the head (ADR-0042); hardware protection IC + NTC `0–45 °C` window + relief on Float (`PWR-3`) | G3 / P5 |
| R-BUDGET-1 | Total prototype + instrument spend exceeds `≈ €1,000` | 3 | 3 | Used `AD2`, `32-ch` 1-slot first build, single-pass gate-verified PCBA | Each gate |

## 2. Open questions & locked defaults

All primary Stake-head architecture questions (`Q-1..Q-3`, `Q-5..Q-8`, `Q-13..Q-16`: `512 kHz`, `120°` 1-row, `32 → 128`
modular `2×4` split, `Colorlight i9 v7.2` + `64 MB` HyperRAM, `Xiaomi Redmi Note 12 Pro 5G` target
phone) are answered and locked in ADRs `0009`–`0037`. Remaining open items use these defaults until measured:

| ID | Question | Default assumed |
| --- | --- | --- |
| Q-4 | Lowest winter air temperature & Float cast mass (`P2`) | `−20 °C` air (`−2 °C` water); `≤ 150 g` castable Float |
| Q-10 | Portable `dsp/` & firmware language | `C++20` (`dsp/` compiled native + WebAssembly) |
| Q-17 | Order `32-ch` plate first vs `128-ch` one-piece plate up front | Decide on vendor quotes (`32-ch` first unless `128-ch` plate `< 2.5×` `32-ch` price) |
