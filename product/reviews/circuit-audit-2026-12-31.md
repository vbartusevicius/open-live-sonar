# Circuit audit of all five boards, 2026-12-31

**Verdict: NO-GO for every board.** Three independent reviews of the circuits, not of the layouts, which are replaced.
`[x]` = confirmed a second time against the netlist, gateware, datasheet or a simulation. `[ ]` = one reviewer only:
check it when the circuit is entered again. Numbers marked est. have no source.

## Receiver `mimo-rx-32` and sensor board `mimo-pvdf-array`

- [x] BAV99 pins 2 and 3 swapped on all 32 inputs. Right: 1 = A1, 2 = K2, 3 = common.
- [x] OPA320 (U_VCM) drives 1 µF directly; it is stable only to about 1 nF. Give every channel 100 nF from its gain
  network to GND; VCM then feeds only the bias resistors: 10k/10k + 1 µF, no buffer.
- [x] TS5A23159 loads the feedback node with 56 pF. Move it to the ground side: FB, Rg, NO/NC, COM, 100 nF, GND.
- [x] ADS7046 needs 3.3 µF on AVDD and 1 µF on DVDD, each; there is one shared 100 nF.
- [ ] The 5 V amplifier drives the 3.3 V ADC with 15–19 mA (limit 10 mA). R500 330R, C200 470 pF C0G; run SPICE.
- [ ] No supply capacitor at the 16 switches: 100 nF each.
- [ ] SDO is valid 25–32 ns after its clock edge (est.); the gateware samples at 12.5 or 37.5 ns. Return a buffered
  SCLK to the FPGA. `sdo_shift=0` is one bit early. The first frame needs 24 clocks for offset calibration.
- [ ] Real sample rate is 2.16 MSPS; 2.4 MSPS needs SCLK of at least 44.6 MHz.
- [ ] J_PZT and J_PZTG lead nowhere: delete them; this also removes high voltage from the sensor board.
- [ ] B0510 connectors: no drawing found, no key. Turned by 180° they put 5 V on ADC and FPGA pins.
- [x] Gaps in the case are 6.5 mm (sensor to receiver) and 17.2 mm (receiver to carrier); the connector is 8 mm.
- [ ] J_PVDF is 63 mm away from J_A/J_B in Y, which are outside the 44 mm window of the plate.
- [ ] Bias 1M to 330k; 22–33R at each clock output; 10k from SCLK_IN to GND; divide CAL by 100; DVDD from +3V3_IN;
  ground pins between the inputs of J_PVDF.
- **Layout:** one board, 4 layers, amplifiers at the sensor end, ADCs at the carrier end. An earlier trial of this plan
  removed the data noise but had only −9 dB from amplifier outputs to inputs, so keep those two apart as well.

## Transmitter `mimo-tx-4ch`

- [x] The boost transistor reaches ground only through the 1k filter resistor: +HV stops at 11.4 V in simulation.
- [x] Deadlock: HV needs TX_EN, TX_EN needs HV proven. Separate HV_EN from the pulser enable; add receive-only mode.
- [x] The −HV "present" flag is inverted (U_MON pins 5 and 6). The routed board also has the +HV flag inverted.
- [x] HV_COMP reaches a 3.3 V FPGA pin at about 7 V and reads as over-voltage whenever TX_EN is low.
- [x] The snubber (10R + 10 nF) dissipates more than 6 W in a 0.125 W resistor: 220 pF or leave it out.
- [x] INA and INB are joined, so an output is always at +HV or −HV while enabled, never off.
- [ ] Without the +10 V supply the converter runs with no control and no sign: high-side switch, off by default.
- [ ] Compensation has no zero: phase margin 0.6–2° at light load.
- [ ] One bleeder per rail and no HV lamp: two bleeders per rail and a lamp on each.
- [ ] 22 µF 250 V 2220 capacitors seem not to exist; coil saturates at 1.96 A, not 6.5 A; the shunt part is impossible.
- [ ] The over-voltage limit overlaps the normal voltage. The gateware chops the burst (27 µs on, 24 µs forced low).
- [ ] No fuse; no local HV capacitors at the pulsers; unkeyed connectors.

**Two ways on.** A: one 1:10 transformer per channel straight from 12 V (option A of ADR-0021), without a stored high
voltage; leakage ringing and bandwidth over 400–795 kHz are unproven, so test one channel first. B: repair all of the
above, at ±75 V.

## Carrier `mimo-carrier`

- [x] G2474CE pins are wrong. Right: 1 TCT1, 2/3 TD1, 4 TCT2, 5/6 TD2, 7 TCT3, 8/9 TD3, 10 TCT4, 11/12 TD4,
  24 MCT1, 23/22 MX1, 21 MCT2, 20/19 MX2, 18 MCT3, 17/16 MX3, 15 MCT4, 14/13 MX4 (+/−).
- [x] `"BS_GND{i}"` lacks its `f`: the cable-side termination is open.
- [x] Q_REV is turned round: input to D, load to S.
- [x] MMC5983 pin 9 (GND) is open. Connect parts by pin number, not by function name.
- [x] LMR16030 has no catch diode (two converters). Delete the 3.3 V one: TPS7A2033 from +5 V.
- [ ] SHTC3 pin 4 open. No supply capacitors at the IMU, no 1 µF at the compass; compass CAP needs 10 µF effective.
- [ ] Fuse rated 8 V: 3 A 24 V 1812. TVS clamps at 45 V: SMBJ15A for a 12 V LiFePO4 pack.
- [ ] 5 V coil: at least 6 A saturation; frequency and harmonics outside 400–795 kHz; 2 × 22 µF + 100 µF at the socket.
- [ ] FOIL_SNS needs an oscillator (74LVC1G14); the temperature input has no pull-up.
- [ ] Three identical unkeyed 2x4 headers: use different, keyed ones. Add a JTAG header; the socket carries no JTAG.
- [ ] 33R at SCLK and 48 MHz, 10k from SCLK to GND, 1k at TX_EN before the kill jumper.
- Buy Colorlight i9 **v7.1 or v7.2** only: v7.3 is a different FPGA. All 116 socket pins and the socket key are right.

## Pod `pocket-poe`

- [x] The guide removes the cells' protection boards and the pod does not replace them: **fire hazard**.
- [x] The output switch is supplied from REGN, which the charger turns off on battery: no output on battery.
- [x] VSYS has no capacitor. The carrier no longer takes power over the network cable.
- [ ] Eight more faults: cell plugs, cut-off, buck coil, input clamp, equal connectors, diode pin order, network
  transformer pins, unfused charger side.

## Parts list

Wrong order numbers: C17900 is 100k, C17468 15.8k, C17475 15k, C17499 18.7k, C17961 240R 1206, C19380 22 pF,
C19702 0603, C1525 16 V, C158015 22-pin, C131341 3-pin, C192576 a transistor, C22452 SS54. No record: C17112, C28277,
C5350697.

## Only a bench can prove

Source level, ring-down, clamp recovery after a burst, ADC timing margin, converter noise in the receiver, compass error
near the supply currents, heat in the closed housing.
