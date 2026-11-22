# 0024. Off-the-shelf substitutions and design simplifications

- Status: Accepted (each item verified in phase 1 before its first order)
- Date: 2026-11-15
- Detail and sources: `docs/simplification-review.md`

## Decision

1. **Array plate:** catalogue PZT plates diced and backfilled by a dicing job shop (Loadpoint UK, xtalab FR) as
   the first sourcing route. Vendor-made plates (TJ Piezo, Sparkler) are the alternative quote.
2. **Housing ≤ 64 ch:** Blue Robotics aluminium watertight enclosure (4″ for 32 ch, 6″ for 64 ch) with a machined
   blank flange cap carrying the acoustic frame, plus WetLink penetrators. A custom housing only for 128 ch.
3. **Levelling clamp:** a photographic 3-way geared head (0.1° micro-adjust) on a rod adapter. No designed clamp.
4. **Front end:** one LNA stage per channel (OPA2836 section) + passive C0G band-pass; post-mixer gain from the
   ADS131M08 PGA. Saves 16 op-amps per module.
5. **Calibration injection:** a CAL tone from the ECP5 into every LNA input through 1 pF C0G, for automatic
   gain/phase calibration at boot and on temperature change. The tank calibrates elements once per array.
6. **Gateware:** generate the spatial FFT with ZipCPU `dblclockfft`, mapped to ECP5 `MULT18X18D`.
7. **TX driver default:** boost + 3-level pulser IC (ADR-0021 option B). Off-the-shelf ultrasonic transformers
   stop at ≈ 300 kHz.
8. **Bench reference:** a used 0.5–1 MHz immersion transducer as the tank reference source.

## Consequences

- Fewer custom parts: the remaining custom items are the PCBs, the frame, and (for 128 ch) the long housing.
- Module electronics ≈ €220 first / €165 additional (est.).
- The passive band-pass and the single LNA stage must still meet the noise and harmonic-rejection targets at G1.
