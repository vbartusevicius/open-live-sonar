# 0038. Wader-pocket pod architecture, `pocket-poe` PCB, router trade study, and unified ordering BOMs

- Status: Superseded by 0042 (2026-12-31); only decision 3, the ordering list formats, still applies
- Date: 2026-11-27

## Context

The Stake head requires a single splash-proof dry wader-pocket pod that accepts field power from any of three sources
(**USB-C PD `12–20 V`**, **`EC5` `12 V` battery/jump-starter**, or **`DC 5.5 × 2.5 mm` `12–24 V`**), injects
`12–24 V` passive `1000BASE-T` PoE down the `5–10 m` Cat6 FTP cable, grounds the FTP shield at the dry pod only, and
bridges UDP sonar frames over `5 GHz` Wi-Fi 6 (`≥ 500 Mbit/s`) to the Android app.

### Router trade study (`Cudy TR3000` vs MikroTik & GL.iNet alternatives)

| Candidate | Wi-Fi 6 `5 GHz` | Native `12–24 V` + PoE-out | Retail / Shucked PCB size | Power draw | Price | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| **`Cudy TR3000` (v1, naked)** | **AX3000 (`2402 Mbps`, `MT7981B`)** | No (`5 V / 3 A` USB-C; fed by `pocket-poe`) | `118 × 80 × 27.5` / **`~105 × 68 × 16 mm`** | **`~3.5–5 W`** | **`~€35–45`** | **Selected:** smallest shucked `5 GHz` PCB, lowest heat/drain, `3 × IPEX-1` antenna jacks, official OpenWrt (`cudy,tr3000-v1`), fanless |
| `MikroTik hAP ax²` (`C52iG`) | AX1800 (`1200 Mbps`) | Yes (`12–28 V`, `Ether1` Mode-B PoE-out `600 mA` max) | `120 × 101 × 37 mm` (5 ports, bulky heatsink) | `8–12 W` | `~€95–105` | Rejected for pocket: `2–3×` heat/battery burn in sealed ASA, `600 mA` PoE cap (`7.2 W @ 12 V`), soldered antennas, `2.5×` cost |
| `MikroTik hAP ax lite` (`L41G`) | **No (`2.4 GHz` only)** | No (`5 V`, no PoE-out) | Compact | `5–8 W` | `~€55` | Rejected: no `5 GHz` band |
| `MikroTik wAP ax` (`wAPG`) | AX1800 (`5 GHz`) | `12–57 V` in, no PoE-out | `185 × 85 × 30 mm` | `~9 W` | `~€85` | Rejected: too long (`185 mm`) for wader pocket |
| `GL.iNet GL-MT3000` | AX3000 (`MT7981B`) | No (`5 V / 3 A` USB-C) | `106 × 83 × 30 mm` (internal fan) | `4–6 W` | `~€80–90` | Rejected: same silicon as `TR3000` at `2×` price + fan |

## Decision

1. **Ultra-Slim Self-Powered Watertight `4S 706090` `ASA` Pocket Pod (`150 × 106 × 48 mm`, `build/mechanical/pocket-pod/`):**
   - **Internal `74 Wh` flat rectangular battery (`~6.0 h` continuous `128-ch` / `~8.8 h` `32-ch`, `~330 g`):** `4 ×`
     `706090` rectangular Li-Po pouch cells (`7.0 × 60 × 90 mm`, `3.7 V / 5000 mAh`, `2 × 2` flat stack = `122 × 90 ×
     14.4 mm`) + upright slim `4S 20 A` balancing BMS tucked beside the pack + taped `10 kΩ` NTC thermistor (`PWR-3`).
   - **Slim 3-tier stack (`48 mm` total height):** `4 × 706090` + side `4S BMS` (`14.4 mm`), naked `Cudy TR3000` bare
     PCB (`16 mm`), lid-suspended **low-profile `6.0 mm`-tall `60 × 44 mm` `pocket-poe` PCB** + `2 ×` `IPEX-1` FPC
     antennas (`2×4` `2.0 mm` T568B headers replace bulky `13.5 mm` RJ45 jacks).
   - **Only 3 round threaded IP67/IP68 ports on `-X`:** (1) `OBO V-TEC VM16+` (`2022764`) Cat6 FTP compression gland,
     (2) `IP67/IP68 100 W / 5 A` USB-C panel bulkhead (`Lucid GT11C200-01-Z1`, dust cap + short internal USB-C plug),
     and (3) **`Amphenol LTW VENT-PS1NBK-N8001` (`M12 × 1.5` IP68 ePTFE breather / pressure-relief vent, `PWR-3`)**.
   - Interlocking tongue-and-groove `2.5 mm` O-ring rim, `2 × Ø3.0 mm` flush clear-epoxy lid light-pipe windows above
     `LED1`/`LED2`, and belt clip.
   - Replaces the US-imported `WetLink M10` on the Stake head rear lids with EU/LT-stocked **`OBO Bettermann V-TEC
     VM12+` (`M12 × 1.5`, `3.5–7.0 mm` IP68 `5 bar`, `2022762`, `elietkabelis.lt` / `TME`)**.
2. **Dedicated Low-Profile `pocket-poe` Double-Sided 4-Layer PCB (`60 × 44 × 6.0 mm`, `pocket_poe.py`):**
   - **Universal `5–20 V` USB-C Buck-Boost Charger (`U6` `TI BQ25798RQMR` + `U5` `WCH CH224K` + `L3` `2.2 µH`):**
     charges the `4S` pack from **any low-power `5 V` phone wall charger** (boost mode, BC1.2 `D+/D-` current-limited)
     AND fast-charges + runs live while fishing from **any `20 V` USB-C PD power bank** (buck mode + integrated NVDC
     power path), with **`27.0 kΩ` `PROG` (`4S` standalone)** and hardware **`0–45 °C` NTC cutoff (`R31 = 7.5 kΩ`,
     `R32 = 59 kΩ`)** per `PWR-3`.
   - **`5.07 V / 3.0 A` Buck (`U2` `LMR14030SDDAR` + `1.8 mm` `L1` `2.2 µH`):** powers `Cudy TR3000` via `J5`.
   - **2 Edge-Mounted RGB Status LEDs (`LED1`, `LED2` `LTST-C19HE1WT`) under lid light pipes:**
     `LED1` shows charger status (`Red` = Charging on `5 V` wall or `20 V` PD, `Green` = Ready, `Blue` = High-power PD
     active); `LED2` shows battery/PoE status (`Green` = Healthy, `Red` = Low Battery `< 13.25 V`, `Blue` = PoE OVP).
   - **Passive `1000BASE-T` Gigabit PoE Injector (`T1` `G2474CE` + `2 × SRV05-4` ESD on `B.Cu` PHY side):**
     injects `+V_PoE` (`F2` `1.5 A` PTC + `R20` `0.15 Ω` shunt + `L2` `10 µH`) on `T568B` pins `4/5` and `GND` on `7/8`,
     with `J7` shield tabs bonded directly to `GND` (single-point FTP drain ground per ADR-0036).
3. **Standardized Ordering BOMs (`export_fab.py`):**
   - Emit **`build/pcb/v2-1row-120deg/<board>/fab/order_lcsc.csv`** for every board (`rx-front-32`, `rx-adc-32`,
     `tx-board`, `carrier`, `carrier-128`, `pocket-poe`) with exact columns:
     `LCSC Part Number,Quantity,Manufacturer Part Number,Value,Footprint,Designators`.
   - Emit **one unified `build/pcb/v2-1row-120deg/order_elsewhere.csv`** with exact columns:
     `Item,Quantity,Part,Mouser,Digi-Key,TME,Other sources`, consolidating all non-LCSC Stake-head, piezo, mechanical,
     and Pocket Pod items (`Cudy TR3000`, FPC antennas, panel connectors, Cat6 FTP, PD power bank).

## Consequences

- One compact pocket enclosure (`~138 × 94 × 38 mm`) handles USB-C PD banks, `12 V` EC5 LiFePO4/jump-starter packs,
  and `12–24 V` DC adapters with zero back-feed risk and full `0/0` DRC + `ngspice` verification.
- Ordering collapses to one LCSC upload per board (`order_lcsc.csv`) plus one consolidated `order_elsewhere.csv`.
