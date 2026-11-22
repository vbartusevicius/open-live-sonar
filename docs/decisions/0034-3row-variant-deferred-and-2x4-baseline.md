# 0034. Stake head array & RX module baseline: 1-row 50 mm, 512 kHz, 120° fan, 2x4 split PCB

- Status: Accepted (consolidated from 0014, 0016, 0032, 0033, 0034)
- Date: 2026-11-21

## Context

1. **Shallow-river physics (`tools/acoustics/array_budget.py` at 4 °C, `c = 1424.8 m/s`):** In `1.0–1.5 m` Neris water,
   reach is bounded by vertical beam spread hitting surface and stony bed rather than absorption (`8.5 dB` two-way at
   `40 m`). A single `50 mm` tall row at `512 kHz` forms a **`~2.8°` vertical beam** (`30–40 m` clear geometry) while
   `1.49 mm` column pitch supports a **`120°` (`±60°`) grating-lobe-free horizontal fan** and still fits `1.0 mm` SMD
   spring pins on `0.90 mm` pads.
2. **Modularity (`32 → 64 → 96 → 128 ch`):** Electronics scale in `32-ch` (`47.3 × 75.0 mm`) slots up to `4` slots on
   `carrier-128` (`213.14 × 72.80 mm`, `6` M2.5 standoffs), supporting **any `1, 2, 3, or 4` populated slots** via
   per-slot `S1..S4_SDA` EEPROM presence ACK (`NACK` = skipped), `S1..S4_DRDY` `10 kΩ` idle-high pull-ups + live `32 kSPS`
   heartbeat, per-slot `300 mA` `TPS7A2045` `+5V_ANA_S1..S4` LDOs (`6.5 µA` idle if empty), per-slot `10 Ω` `VCM` `R_iso`,
   and per-slot `S1..S4_CLK_EN_N` `Hi-Z` star-clock gating on empty slots. Each populated module uses **`8 × ADS131M08`
   (64 ADC inputs)** for `32 × (I, Q)`.
3. **PCB partitioning (`2×4` split vs unsplit):** Unsplit 4-layer and 6-layer 32-ch boards failed autorouting due to
   analog/digital congestion, whereas splitting each 32-ch slot into two stacked 4-layer `47.3 × 75.0 mm` boards mated by
   a centered `100-pin` `0.4 mm` B2B (`J2`, `3.0 mm` stack height) routed **`0` unrouted / `0` DRC violations** cleanly.

## Decision

1. **Lock `v2-1row-120deg` (`32 × 1` per slot, `50 mm` row, `512 kHz`, `1.49 mm` pitch, `120°` fan) as sole active baseline:**
   - Defer the `3-row` switchable-elevation variant (`~3° / ~9°`, `U100..U115` switches) to a future deep-lake boat head;
     `params.py` and `circuit.py` retain parameterized `rows` support.
2. **Split each 32-ch RX module into `rx-front-32` + `rx-adc-32` (`2×4` JLCPCB 4-layer stackups):**
   - **`rx-front-32` (`581` parts):** `32` signal + `4` ground SMD spring pins, `100 Ω` `R_prot` + `BAV99` clamps,
     2-stage `OPA2836IDGSR` (`+20 dB` LNA + `+20 dB` 2nd-order MFB LPF `< 700 kHz`), `VCM` bias, and `1 pF` `CAL` network.
     Zero digital clocks (`CLKIN`, `SCLK`, `LO`) enter `rx-front-32`.
   - **`rx-adc-32` (`415` parts):** `16 × SN74CBT3253CRGYR` quadrature Tayloe mixers + `128` C0G integrating caps,
     `8 × ADS131M08` (`32 kSPS`, `PGA=1`), `SN74LVC125A` local clock buffer, slot ID EEPROM, and `50-pin` `0.5 mm` B2B
     `J1` (`12.0 mm` stack height, `27` interleaved `GND` pins) up to `carrier`.

## Consequences

- Eliminates `64` spring pins and `16` analog row switches per module, isolates µV piezo inputs from digital switching
  edges across two solid `In1.Cu` `GND` planes, and reduces `tx-board` to a single `TX1_HV` + `TX_RTN` channel.
