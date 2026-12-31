# 0036. ECP5 Carrier digital, sensing, FTP wiring, and Wi-Fi 6 + PoE pocket pod

- Status: Accepted (consolidated from 0015, 0016, 0017, 0036)
- Date: 2026-11-21
- Note 2026-12-31: the pocket pod and its power over the Cat6 were dropped by 0042

## Context

1. **Head FPGA & Dual-Bus Memory:** `Colorlight i9 v7.2` (`LFE5U-45F-6BG381C`, `67.6 × 35.5 mm` DDR2-200 SOM, `44k` LUT4s,
   `72` DSPs, `8 MB` `32-bit` SDRAM, dual `Broadcom B50612D` `1000BASE-T` PHYs) fits all `128-ch` simultaneous DSP blocks
   at `98.304 MHz` (`34 / 72` DSPs = `47 %`). Adding **`64 MB` (`2 × 256 Mbit` `IS66WVH32M8DBLL`) `3.3 V` `HyperRAM`** on
   the Carrier (`12` consecutive SODIMM pins `57..70` + `22 Ω` `HR_CK` series damper `R203`) creates a dedicated second
   memory bus holding `32–64` uncompressed `1.0 MB` complex beam frames for `16–32`-ping Slow-Time Tail-Beat Doppler and
   IMU stabilization with zero contention on the `8 MB` acquisition SDRAM.
2. **Dry-Side Link:** `ESP32-P4 + C6` Wi-Fi (`~36 Mbit/s`) bottlenecks `1000BASE-T`, whereas a splash-proof **3D-printed
   `ASA` wader-pocket pod** housing a naked `MT7981` `AX3000` OpenWrt Wi-Fi 6 board (AP bridge mode, internal `IPEX` FPC
   antennas) + `CH224K` `12 V` USB-C PD passive Gigabit PoE injector delivers `500+ Mbit/s` `5 GHz` Wi-Fi 6 to the phone
   with zero custom dry-box firmware (while keeping `ESP32-P4` as an optional standalone recorder).

## Decision

1. **`Colorlight i9 v7.2` Orientation & Global Clocks on `J5` (`TE 1827341-4` Standard-Key):**
   - Mount `J5` at the top (`+Y`) of `carrier` `B.Cu` in **TE Standard-Key orientation** (`Pin 1` & `1.8 V` notch on
     top-right of `B.Cu`, `MP1/MP2` side spring-latch tabs reflow-soldered to `GND`) so `Colorlight i9` inserts with its
     **main `LFE5U-45F` FPGA & heatsink facing UP (`+Z` toward rear lid)**. Leave `Pin 41` unconnected (`i5` compatible).
   - Route `FPGA_CLK16M` (`16.384 MHz`) to **`J5` Pin `89` (`J20 = PCLKT2_0`)** and `SUB_OSC` to **`J5` Pin `91`
     (`J19 = PCLKT2_1`)** — verified Lattice `CABGA381` **True** primary clock inputs (`K20` Pin `85` is `PCLKC2_0`
     complementary and must not be used for single-ended global clocks).
2. **IMU, Magnetometer, Submersion Foil (`J8`) & Bezel NTC (`J7`):**
   - **`U50` (`ICM-42688-P`):** Lock I2C (`CS = +3V3`, `AD0 = GND` → `0x68`) and drive `Pin 9` (`CLKIN`) with exact
     **`32.768 kHz` (`16.384 MHz ÷ 500`)** from ECP5 to cut gyro timebase drift from `±2 %` to `±10 ppm`.
   - **`U51` (`MMC5983MA`):** Lock I2C (`SPI_CS = +3V3` → `0x30`), `10 µF` SET/RESET degaussing cap on `Pin 10`, placed
     `≥ 14 mm` clear of power/TX inductors.
   - **`J8` Water-Emergence Capacitive Foil (`PWR-4`):** **`20 × 40 mm`** (`15 × 15 mm` min, `≥ 5 mm` clear of internal
     `GND` metal, `ΔC ≈ +6.8 pF` in water shifting `U53` `SN74LVC1G14` oscillator `~250 → ~85 kHz`) stuck on the dry
     inside of the `3.0 mm` top `ASA` wall:
     - *Recommended:* `3M 1181` solderable copper EMI foil tape (pre-tinned off-shell).
     - *Alternative:* `3M 425` dead-soft aluminum HVAC tape terminated via crimped M2 ring lug + brass screw or `MG 8331`
       silver epoxy + RTV seal (**never plain SAC305/SnPb solder on `Al₂O₃`**).
   - **`J7` Bezel Water-Temp NTC (`Physics Rule 1`):** Active PTFE-insulated `10 kΩ ±1 %` bead NTC (`TDK B57861S0103F040`,
     replacing EOL Murata `NXFT15`) bonded to the dry rear corner of `rx-bezel` with `MG 8329TCM` insulating thermal epoxy,
     read alongside `+HV`, `−HV`, and pulser `RT1` by `16-bit` `ADS1115` (`U52`, open-drain `ALERT` pulled up via `R504`).
3. **`J6` Cat6 FTP Wiring (`TIA/EIA-568B` + Passive Gigabit PoE):**
   - `G2474CE` (`T1`) `1000BASE-T` PoE magnetics + Bob-Smith termination + `D400..D403` polarity-insensitive PoE bridge +
     `SMBJ28A` surge clamp. On `J6` (`2×4` `2.0 mm` THT, viewed on `B.Cu` with `Pin 1` dot top-left): Row 1 (`1/2`) =
     `Wht/Org, Org` (`RJ45 1/2`), Row 2 (`3/4`) = `Wht/Grn, Grn` (`RJ45 3/6`), Row 3 (`5/6`) = `Blu, Wht/Blu` (`RJ45 4/5`,
     `PoE+`), Row 4 (`7/8`) = `Wht/Brn, Brn` (`RJ45 7/8`, `PoE−`). **Bond the FTP foil drain wire at the dry box ONLY**
     (insulate/float inside the wet head so DC PoE return current never flows on the cable shield).

## Consequences

- Full `128-ch` CHIRP + Fresnel-FFT + CF + Slow-Time Doppler runs cool (`~2.6 W`) inside the head with zero custom OS.
