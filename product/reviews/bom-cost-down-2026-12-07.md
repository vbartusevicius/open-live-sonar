# BOM Cost-Down Roadmap, Applied Swaps & Critical LCSC Audit — `fishing-live-scanner` (2026-12-07)

Executed via `/hardware-product-os:bom-cost-down --apply` with live JLCPCB API verification (`2026-12-07`) and Docker `pcb` `export_fab.py` + `test_pcb_gate.py` (`9/9 passed`).

## 1. Quick Wins Applied (Zero Respin — 24 Live-Verified JLCPCB Basic Swaps = `−$72/order`)

Updated `hardware/pipeline/fls_pcb/part_catalog.py` & `pocket_poe.py` (exact same 0402/0603/0805/1206/SOT-23 footprints, `>= 297k`–`25M` live stock):
- **0402 1% Resistors (11 Extended -> Basic = `−$33/order`):** `10R` (`C25077`), `22R` (`C25092`), `33R` (`C25105`), `100R` (`C25076`), `470R` (`C25117`), `1.5k` (`C25867`), `4.7k` (`C25900`), `10k` (`C25744`), `15k` (`C25756`), `47k` (`C25792`), `100k` (`C25741`).
- **1206 200V Resistors (3 Extended -> Basic = `−$9/order`):** `0R` (`C17888`), `120R` (`C17909`), `100k` (`C17900`).
- **MLCC Capacitors (9 Extended -> Basic = `−$27/order`):** `47pF C0G 0402` (`C1567`), `100pF C0G 0402` (`C1546`), `4.7nF X7R 0402` (`C1538`), `22nF X7R 0402` (`C1532`), `220nF 16V 0402` (`C16772`), `1uF 25V 0402` (`C52923` — upgraded from 10V!), `10uF 10V 0603` (`C19702`), `4.7uF 50V 1206` (`C29823`), `22nF 50V 0805` (`C1729`).
- **Clamp Diode (1 Extended -> Basic = `−$3/order`):** `BAV99` SOT-23 (`C240618` -> **`C2500`** `BAV99,215` Nexperia **Basic**, `1,447,141` stock, qty 34!).

- **Totals Applied:** `Basic` parts **`19 -> 43`**, `Extended` parts **`107 -> 83`** (**`−$72.00/order`** JLCPCB feeder fees across the multi-board stack!).
- **Verification:** `export_fab.py` regenerated all 6 board BOMs + `test_pcb_gate.py` **`9 passed`**.

## 2. CRITICAL BOM INTEGRITY FIXES APPLIED (`2026-12-07`)
Repaired all **28 mis-mapped, wrong-value, or zero-stock LCSC codes** in `part_catalog.py` & `pocket_poe.py` (re-exported all 6 fab BOMs; `test_pcb_gate.py` **`9/9 passed`**):
- **18 replaced with live-verified in-stock LCSC parts (exact same footprints):** `MCP4725` (`C144198`, 27k), `BAV21W` (`C113947`, 581k), `SMBJ28A` (`C5241875`, 3.6k — replaced `SMBJ11CA` that would have shorted 24 V PoE!), `LED_RED` 0805 (`C2943978`, 318k), `BSP125` NMOS (`C123756`), `BSP92P` PMOS (`C19829430`), `2.2uF 50V 0603` (`C668370`, 120k), `10nF 1kV 1206` (`C9194`, 53k), `34k 0402` (`C48939`, 29k), `60.4k 0402` (`C25911`, 289k — was 63.4k), `49.9k 1206` (`C18017`, 127k — was 18k), `36k 0805` (`C4360`, 69k — was 38.3k), `57.6k 0805` (`C163405`, 3.2k — was stk 13), `62R 1206` (`C17971`, 85k — was 75R), `0.15R 1206` (`C37936`, 105k — was 0.20R), `1.5A 1812 PTC` (`C18198333`, 130k — was 0.35A 1206), `3.0A 1812 PTC` (`C20627123`, 79k — was 0.50A 1206), `MMC5983MA` (`C404329`).
- **10 bogus/non-LCSC specialty parts cleared to `""` (routed cleanly to Mouser/DigiKey/TME instead of placing wrong SMT ICs):** `SODIMM_200`, `TPS7A2050`, `IS66WVH32M8` HyperRAM, `ASTX-H11` TCXO, `LMR14030`, `ICM-42688-P`, `LM5001`, `MD1213`, `DA2032-AL` flyback xfmr, `10uF 250V 1812`, `NR4018T2R2M`, `SWPA6045S100MT`.

## 3. Rev-B Volume Cost-Down Roadmap (See `product/reviews/design-challenge-2026-12-03.md`)
1. **Merge `rx_pad` + `2× mimo-rx-32` -> 1 `mimo-rx-64` board (`−€30–45/u`)** and use PolyK `110 µm` Cu/Ni PVDF (`$225/sheet ≈ $34/head`) instead of `$476` TE `11031469-00`.
2. **Blueprint B ("Potted Puck"):** 1 PCB + `ALINX M7020` SOM + monolithic PU potting -> drops `qty_50` COGS **`~€675 -> ~€430–500` (`57–62%` GM)**.
