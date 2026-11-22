# 0021. Transmit chain and single-clock coherence

- Status: Proposed (confirm at G1)
- Date: 2026-11-15

## Context

Owner question 2026-11-15: what generates the signal? The receive elements never transmit (0010/0019/0020). The
TX element and its driver must produce a wide (±50°) fan at the array frequency, **phase-locked to the receive
mixers**, without putting high voltage near the µV-level LNAs.

## Decision

1. **Timing (FPGA).** The ECP5 generates the transmit burst gate (CW, 60–200 µs, 30–100 cycles), random per-ping
   start jitter (interference rejection), optional phase coding within the ≈ 17 kHz receive bandwidth, the receive
   blanking window and the TVG start.
2. **One clock for everything.** One 8.192 MHz TCXO feeds the ADS131M08 CLKIN. The FPGA divides it to the Tayloe LO
   (4·f₀) and the TX carrier (f₀). Choosing **f₀ = 512 kHz** (= 8.192 MHz / 16, LO 2.048 MHz = CLKIN / 4) locks TX,
   mixers and ADC sampling to one crystal, so every ping starts at a known phase. Transducers are ordered for
   512 kHz (catalogue 500 kHz ± 10 kHz parts also fit).
3. **Driver, two options compared at G1:**
   - **A. Transformer push-pull (classic fishfinder):** two MOSFETs + gate driver on the 12 V PoE rail, a small
     ferrite transformer stepping up to 100–200 Vpp. The secondary inductance tunes the element capacitance at f₀.
     No HV boost converter; cheapest (≈ €5–10, est.).
   - **B. Boost + HV pulser:** a 12 → 50–100 V boost charges a few µF only before each ping. A 3-level pulser IC
     (Microchip MD1213 + TC6320 pair, or an 8-ch MAX14808-class part using one channel) drives the element through
     a series tuning inductor (≈ €10–25, est.). Gives cleaner pulse shaping and a programmable amplitude.
4. **TX element:** separate PZT strip ≈ 1.5 × 17 × 4.3 mm (±50° × ≈ 9°), same material/process as the receive
   elements, mounted next to the array in the same cast front. Estimated source level ≈ 190–196 dB re 1 µPa @ 1 m
   at 100–200 Vpp (`docs/acoustics.md` §15, est.).
5. **Isolation and safety:** the driver sits in the "TX corner" of the ECP5 carrier with its own return path and a
   shield. LNA inputs have clamp diodes and fast overload recovery. The HV/secondary is energised only during a
   ping and discharged otherwise. The TX element's impedance and ring-down are also the out-of-water detector
   (PWR-3).

## Consequences

- Average TX power is negligible (≈ 0.15 % duty cycle); peak current is ≈ 10–20 mA into ≈ 70 pF.
- Near-range blind zone is set by the burst length plus LNA recovery (≈ 0.1–0.2 ms → ≈ 0.1–0.15 m).
- A more powerful option later: drive all receive columns as a phased TX array. That needs per-channel pulsers and
  T/R switches, so it is out of scope until range proves insufficient.

## Amendment 2026-11-15: controlled drive 50–200 Vpp

**Hardware (PCB, must support the full range):**

| Item | Requirement |
| --- | --- |
| Drive range | **50–200 Vpp** at the TX element (±25…±100 V rails), set per ping |
| Rails | dual boost/charge-pump to ±25…±100 V, programmable (DAC or digital pot in the feedback), ≤ 1 V steps; settles within one ping interval (≤ 50 ms) |
| Pulser | MD1213 + TC6320 class (TC6320: 200 V complementary pair), 3-level, one per TX section |
| Component ratings | everything on the HV nets ≥ 1.5 × working voltage: MOSFETs/pulser ≥ 200 V across, HV capacitors ≥ 250 V C0G/X7R (no Y5V), resistors in series pairs or HV types |
| Hard limit | independent hardware over-voltage comparator trips at **±110 V** (10 % over max) and disables the boost + pulser without firmware |
| Clearance | HV nets ≥ 1.0 mm creepage/clearance to everything else (coated board), HV area fenced and shielded, guard ring around the LNA inputs |
| Discharge | bleeder resistors bring the rails below 30 V in ≤ 5 s after disable or power loss; HV-present LED on the carrier |
| Telemetry | rail voltage ADC (± 2 %), pulser temperature, trip flag, all in the status stream |

**Firmware:**

- `tx_vpp` setting 50–200 (default **100**), clamped in firmware and by the hardware limit. Changes ramp at ≤ 20 V per
  ping.
- Range-linked automatic mode: short range → low drive (smaller blind zone), long/deep range → high drive.
- Interlocks: out-of-water detection (TX impedance/ring-down) → 50 Vpp max or TX off; over-voltage trip → TX off
  until re-armed by the user; pulser over-temperature → step down.
- Cavitation guard: if the echo level stops rising with drive (≥ 3 dB short of the expected +6 dB per doubling) or
  broadband noise appears during the ping, step back 20 V and report it.
- Bench/tank procedure: start at 50 Vpp, step 25 V, log echo linearity, blind zone and EMI; the highest clean
  value becomes the per-site default.

## Amendment 2026-11-19: 16.384 MHz TCXO synchronous division, CHIRP sizing, and DSP focusing

- **Clocking & ADC mode:** Use a single low-jitter **16.384 MHz TCXO** on the carrier, divided synchronously via
  hardware flip-flops (never a fractional PLL) to `SCLK = 16.384 MHz` (`≤ 25 MHz` datasheet max, reading all 8 ADCs in
  `14.6 µs` over 8 parallel `DOUT` lanes with 1 shared `CS` and 1 `DRDY` per module), `CLKIN = 8.192 MHz`, and
  quadrature `LO_S0/S1` (`f₀ = 512 kHz`). **Never enable `Global-Chop` mode** on `ADS131M08` (alternating input swap
  destroys Tayloe I/Q phase coherence); subtract static DC offset per ping in FPGA/DSP.
- **Narrowband LFM CHIRP & HV reservoir sizing:** `ADS131M08` at `32 kSPS` (`sinc3` BW `≈ ±8.4 kHz` = `16.8 kHz` RF
  passband, `Δr ≈ 4.2 cm`, meeting `IMG-4 ≤ 6 cm`) supports a `1.0–1.5 ms` LFM CHIRP (`TBP ≈ 25`, `+14 dB` SNR) or
  13-bit Barker / Golay phase coding. Size the HV rail storage capacitor **`≥ 22 µF` per rail** (`< 3 V` droop at full
  `200 Vpp` `3 %` CHIRP duty; `≥ 10 µF` at default `100 Vpp`), use **PZT-4 (Navy I, `tan δ ≤ 0.4 %`)** for the TX strip
  to prevent CHIRP self-heating, and keep TX matching **`Q ≤ 12`** (`−3 dB` BW `≥ 43 kHz`) so phase does not distort
  across `16.8 kHz`. Pair a short `60–100 µs` CW ping (`< 2 m`, avoiding the `~1.1 m` CHIRP blind zone) with the
  `1.5 ms` CHIRP (`> 2 m`).
- **Near-field bistatic focusing & sidelobe control:** At `128 ch` (`190.7 mm`), Fraunhofer far field is `13.1 m` and
  the TX strip sits off to one end (`x ≈ 200 mm`), so FPGA/DSP beamforming (`dsp/`, `fpga/`) must compute **bistatic
  TX-to-pixel + pixel-to-RX delay** (not monostatic `2R`) and apply a **Hann/Hamming aperture taper** (`−31.5 dB`
  sidelobes vs `−13.2 dB` uniform).

## Amendment 2026-11-21: Carrier analog PSRR, 2.048 MHz buck PLL sync, and 75 V flyback / dual OVP

- **Ultra-low-noise `+5V_ANA` LDO & `VCM` stability:** Ferrite beads alone (`Z ≈ 15 Ω @ 2 MHz`) give insufficient ripple
  rejection where `OPA2836` PSRR drops to `~38 dB`. `carrier` filters `+5V` through ferrite `L402` into dedicated LDO
  **`U42` (`TPS7A2045PDBVR`, `6.5 µVrms`, `> 55 dB` PSRR @ `2 MHz` → `> 67 dB` total rejection)** on quiet `F.Cu`, and
  filters `REF3025` (`U38`) through a `160 Hz` RC (`< 1.5 µVrms` @ `512 kHz`) into `OPA320` (`U39`) + `10 Ω` `R_iso`
  (`> 60°` phase margin into `rx-front-32` bypass capacitance).
- **Autonomous `1.9 MHz` startup + `2.048 MHz` PLL sync (`U40`, `U41`):** Both `+5V` and `+3V3` synchronous bucks use
  **`TI LMR14030SDDAR`** (`Pin 4 = RT/SYNC`) with `18.2 kΩ` `RT` resistors (`~1.9 MHz` autonomous power-up before FPGA
  boot, strictly above `0.3–1.2 MHz`) plus `100 pF` AC-coupled `BUCK_SYNC_2M` that phase-locks both bucks to
  `2.048 MHz` (`4 × 512 kHz`) once ECP5 configures.
- **Carrier CHIRP pulser & dual hardware OVP:** `LM5001MAX/NOPB` (`U61`, `75 V` internal MOSFET switch handling
  `24 V + 100 V / 8` flyback plateau) + `MCP4725` DAC (`U60`) + `DA2032` (`T2`) charge `3 × 10 µF / 250 V` `1812` X7T
  (`30 µF ≥ 22 µF`) per `±HV` rail (`99.8 kΩ` series bleeders → `< 30 V` in `3.6 s < 5.0 s`). `TLV1702` (`U62`) trips
  `HV_TRIP_N` low in hardware at **`+110.3 V` or `−110.2 V`** (shifting `HV_SNS_N` positive via `R605 = 8.87 kΩ` to
  `VREF_2V5`), immediately disabling `U61` `EN` and `MD1213` (`U64`) `OE` via `D606` without firmware.
