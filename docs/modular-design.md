# Modular Stake head: 32 → 64 → 128 channels (`512 kHz`, `120°` 1-row baseline)

Updated 2026-11-21 (ADRs 0009, 0021, 0023, 0026, 0034, 0035, 0036, 0037). Physics: `tools/acoustics/array_budget.py`
(`docs/acoustics.md`). Prices marked **(est.)** exclude VAT/shipping until formal vendor quotes land.

> **2026-12-31 (ADR-0042):** the pocket pod named below was dropped; the head runs from a bought 12.8 V LiFePO4 pack.

## 1. Architecture for modular growth (`32 → 64 → 128 ch`)

```text
 WET HEAD (FDM ASA for 32-ch prototype; FDM ASA-CF for 4-slot 128-ch head)
 ┌───────────────────────────────────────────────────────────────────────────────────────────────┐
 │ FRONT CARTRIDGE: 32×1 (51.7×57.2 mm) or one-piece 128×1 (194.7×57.2 mm) in SUS304 L-bezel     │
 │                  + separate PZT-4 TX strip (5.5×57.2 mm) in SUS304 tx-bezel                   │
 │ RX SLOTS (1..4): [rx-front-32 + rx-adc-32] × N  (32 pogos → 2×OPA2836 → CBT3253 → 8×ADS131M08)│
 │ CARRIER:         Colorlight i9 v7.2 (LFE5U-45F) + 64 MB HyperRAM · 16.384 MHz TCXO clock star │
 │                  50–200 Vpp CHIRP pulser (Q≤12, ±110V OVP) · GbE + 12–24V PoE · IMU/Mag/NTC   │
 └───────────────────────────────────────────────────────────────────────────────────────────────┘
        │ 5–10 m potted Cat6 FTP (T568B; 1000BASE-T UDP + 12–24 V passive PoE; shield grounded at dry pod only)
 WADER-POCKET POD (IP65 printed ASA): CH224K 12V USB-C PD trigger + PoE tee + naked MT7981 AX3000 Wi-Fi 6 AP bridge
        │ 5 GHz Wi-Fi 6 (500+ Mbit/s)
 ANDROID APP (Capacitor + WASM dsp/): TVG, clutter, IMU tilt/heading, CFAR, tracking, WebGL2 fan & recording
```

1. **One replicated 32-ch slot (`47.3 × 75.0 mm`):** Each slot is a `2×4` board pair (`rx-front-32` + `rx-adc-32`,
   `64` ADC inputs across `8 × ADS131M08` for `32 × (I, Q)`).
2. **Shared digital/power/TX sized for 128 on day one:** `Colorlight i9 v7.2` (`34 / 72` DSPs = `47 %` at 128 ch) +
   `64 MB` Carrier `HyperRAM` (`32–64` uncompressed `1.0 MB` Doppler/stabilization frames), `16.384 MHz` clock star,
   `1000BASE-T` + PoE, and the `Wi-Fi 6` pocket pod all move directly from the 32-ch prototype into the 128-ch housing.
3. **Recommended acoustic growth path:** Build the `32-ch` prototype first (`51.68 × 57.20 mm` plate in `ASA` shell) to
   retire G1/G2 physics at minimum cost; then build the one-piece `194.72 × 57.20 mm` `128-ch` cartridge + `ASA-CF`
   shell (ADR-0026/0035) and transplant the proven `rx-front-32`/`rx-adc-32` module(s) and `i9` SOM.

## 2. Per-module & system cost breakdown (est.)

### 2.1 One 32-ch RX module pair (`rx-front-32` + `rx-adc-32`)

| Item | Qty | Unit / Source | Cost (est.) |
| --- | ---: | --- | ---: |
| `ADS131M08IPBSR` 24-bit 8-ch simultaneous ADC | 8 | ~$10.6 (LCSC / DigiKey) | $85 |
| `OPA2836IDGSR` dual low-noise op-amp (Stage 1 LNA + Stage 2 MFB LPF) | 32 | ~$3.7 (LCSC) | $118 |
| `SN74CBT3253CRGYR` dual Tayloe mixer + `SN74LVC125A` + EEPROM | 18 | LCSC | $8 |
| `36` gold SMD spring pins (`KTR40003UT01-R`), `J2` 100P B2B, `J1` 50P B2B | — | LCSC | $14 |
| C0G mixer/filter passives, `BAV99` clamps, `M2 × 3 mm` spacers | ~990 | LCSC / Mouser | $18 |
| 2 × 4-layer JLCPCB PCBs + Economic PCBA setup/feeders/joints | — | JLCPCB | $57 first / $8 add'l |
| **32-ch RX electronics pair** | | | **≈ €275 first / €220 add'l** |

*(Cost-down option after G1 phase-stability test: cheaper dual op-amp on Stage 2 saves ≈ €40/module → €235 / €180.)*

### 2.2 Fixed Stake-head subsystems (bought once, reused at 128 ch)

| Item | Est. Cost |
| --- | --- |
| `carrier` 4-layer PCBA (`64 MB` HyperRAM, `16.384 MHz` TCXO, `TE 1827341-4`, `LMR14030`×2, `TPS7A2045`, `LM5001`+`MD1213`, `G2474CE`, `ICM-42688-P`, `MMC5983MA`, `ADS1115`) | ≈ €65–80 |
| `Colorlight i9 v7.2` (`LFE5U-45F`) × 2 (1 active + 1 spare) | ≈ €60 |
| `32×1` vendor PZT plate + `PZT-4` TX strip (`docs/rfq-array-plate.md`) | ≈ €110–250 (quote) |
| JLCCNC `SUS304` `rx-bezel` + `tx-bezel` + ribs/bars, FDM `ASA` shell/lid, Hard PU, `WetLink` M10, O-rings, pole clamp | ≈ €95–140 |
| Wader-pocket `Wi-Fi 6` + PoE pod (`Cudy TR3000` bare PCB + `CH224K` PD + `5–10 m` Cat6 FTP + `74–99 Wh` PD bank) | ≈ €90–130 |
| Bench instruments (used AD2/AD3, NanoVNA, `38.1 mm` WC target sphere, bench PZT discs) | ≈ €390–520 |
| **Total 32-ch Stake head + instruments** | **≈ €1,045–1,455** (`< €1,000` with existing PD bank & Stage-2 cost-down) |
