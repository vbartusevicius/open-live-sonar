# Decision records

Consolidated active Architecture Decision Records (obsolete and intermediate ADRs folded into their topic records on
2026-11-21 so every topic has one authoritative source).

| ADR | Decision | Status |
| --- | --- | --- |
| 0003 | Float compute platform: iCE40UP5K + ESP32-S3 module | Proposed (secondary Float puck only) |
| 0005 | Bench-first phase gates | Accepted |
| 0006 | Generated artifacts and datasets live outside git history | Accepted |
| 0008 | Fully automated electronics design pipeline | Accepted (engine locked in 0037) |
| 0009 | Product family: Stake head primary (512 kHz, 120°, 32→128 ch), castable Float secondary | Accepted |
| 0010 | Float puck: coherent Tayloe I/Q baseband over Wi-Fi, beamforming on phone | Proposed (Float only) |
| 0011 | Display: one TypeScript + WASM `dsp/` codebase in a Capacitor Android app shell | Accepted |
| 0012 | Position from the phone; no GNSS in wet head or puck | Accepted |
| 0019 | Fallback transducer candidate: PVDF film on PCB pads if vendor PZT plate fails G1 | Proposed (fallback) |
| 0021 | Coherent 16.384 MHz TCXO timing, +5V_ANA LDO, 2.048 MHz synced bucks, 50–200 Vpp CHIRP pulser & dual OVP | Accepted (bench-confirm G1) |
| 0023 | Spring-contact (pogo-pin) interconnect & X/Y/stroke tolerance stack | Accepted |
| 0024 | Off-the-shelf substitutions (WetLink penetrator, geared clamp, etc.) | Accepted |
| 0026 | Finished vendor PZT plate: co-diced conductive λ/4 matching, soft PU face, one-piece 128-ch dicing | Accepted |
| 0034 | Stake head array & RX module baseline: 1-row 50 mm, 512 kHz, 120° fan, 2×4 split PCB (3-row deferred) | Accepted |
| 0035 | 5 m mechanical & Z-stack: FDM ASA/ASA-CF shell, SUS304 L-bezel + Hard-PU fill, rectangular carrier, 8 mm SODIMM | Accepted |
| 0036 | ECP5 Carrier digital, 64 MB HyperRAM, sensors, Cu/Al submersion foil, T568B FTP & Wi-Fi 6 + PoE pocket pod | Accepted (pocket pod and PoE dropped by 0042) |
| 0037 | OR-Tools CP-SAT placement, FastRoute 0.1.14, planar loop pruning, +Y-up views & organized build/BOM layout | Accepted |
| 0038 | Wader-pocket pod architecture (`Cudy TR3000` + `pocket-poe` PCB, single IP65 ASA shell) & unified ordering BOMs | Superseded by 0042 (ordering list formats still apply) |
| 0039 | Clean-sheet `4×64` Corner-Symmetric Wideband Simultaneous FDM-MIMO prototype branch (`PVDF + OPA2810 + ADS7046 + ECP5`) | Accepted (primary architecture per 0040) |
| 0040 | `4×64` MIMO primary model; one measurement-first PCB set allowed before G1 bench data | Accepted |
| 0041 | Archive the legacy 32/64/128-channel stake head from the working tree (ZIP exception to ADR-0006) | Accepted |
| 0042 | Drop the pocket pod; bought 12.8 V LiFePO4 pack with BMS on the carrier's 12 V connector | Accepted |
