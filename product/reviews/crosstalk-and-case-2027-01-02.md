# Crosstalk and case of the large fixed head, 2027-01-02

Status: **calculated and drawn, nothing built or measured** (ADR-0005). Asked by the owner: analyse crosstalk and echoes, show where the connectors go, show the case.

## Result

**The boards are not the problem, the ceramics are.** Sound creeps from strip to strip at least five times more strongly than signals leak on the boards.
The plan until today, cut strips set in epoxy, would have lost 11 dB at the edges of the 36 degree view. Two changes cure it: cork or foam in the gaps, and a second cut down
the middle of every strip. The cut strips ring near 408 kHz, not 450, so both boards were retuned. Fish detection stays the same in simulation.

| Leak into a neighbour | Level | Verdict |
|---|---|---|
| Strip to strip through the gaps, epoxy filled, no middle cut (old plan) | -12 to -23 dB, view loses 11 dB at 18 degrees | **bad** |
| Strip to strip, cork filled, middle cut (new plan) | -20 to -27 dB, view loses 1 to 3 dB at 18 degrees | fine; calibration should remove much of it (not simulated) |
| Coil to coil on the board | -35 dB | fine |
| Shared 2.05 V line | -45 dB | fine |
| Copper tracks | -54 dB | fine |
| Data lines into the amplifiers | 0.05 nV against 6 nV of own noise | fine |
| An amplifier's output back to its own input | -51 dB after 16 times gain | stable |
| Sender into receivers, front glued to the case | -35 dB | too much |
| Sender into receivers, soft silicone ring round both | -47 dB or lower | fine |

How much -20 dB matters: one tenth of the neighbour's signal. It is the same for all receivers except the last ones at each end, so it mostly changes the shape of the view.

## Echoes inside the head

- **Behind the ceramics:** 3 mm of foam throws the sound back before it can reach boards or case. An inner echo is 50 dB down after 40 microseconds (3 cm of range). Potted in epoxy it
  would be 35 dB down. So the boards stay in dry air and nothing is potted.
- **After the sender's pulse** the receivers recover within 0.12 ms. With the 1 ms pulse the sonar is blind for about the first metre.
- **Board to board:** the boards stand in air, so they exchange no sound. Their ribbons carry only digital signals.

## What changed

| Item | Before | Now |
|---|---|---|
| Strip | 3.3 x 5 x 23 mm, in epoxy | the same with a 0.4 mm cut down the middle, gaps filled with cork or foam |
| Sweep | 427 to 472 kHz | 386 to 430 kHz |
| Switch clock | 409.6 kHz | 361.4 kHz (24.576 MHz / 68) |
| Filter capacitor on rx8 | 1.2 nF | 1.5 nF |
| tx1 ring coil, series coil | 10:30, 33 uH | 10:50, 150 uH |
| Sender | 195 dB, +13 dB | 193 dB, +11 dB over need |
| 5 V converter clock | 1.89 MHz | 2.05 MHz, clear of the new switch clock's harmonics |

The new sweep also avoids the converters' frame clock: twice 192 kHz is 384 kHz, just below the band.

Resting fish at 408 kHz, large head, 10 simulated rivers each: salmon 100 % at 25 and 48 m; 25 cm fish 100 % at 25 m and 90 % at 48 m. The same as at 450 kHz.

## Connectors

| Connector | Goes to |
|---|---|
| tx1 J1 | battery cable through gland 1 to the M18 adapter |
| tx1 J2 | 5 V for all eight receiver boards and the LED-wall card |
| tx1 J3 | the sender, 72 V in water, 123 V if switched on in air: **do not touch** |
| tx1 J4 | an extra plug on ribbon 8 |
| rx8 J1 | 8 receivers: a signal wire each and two shared ground wires, soldered |
| rx8 J2 | its own ribbon socket on the LED-wall card |
| rx8 J3 | 5 V from tx1 |
| Card, network socket | network cable through gland 2 to the router on the bank |

The router needs its own 5 V on the bank: a USB charger on the battery adapter, about EUR 5 (est.), was missing in the plan.

## Case

**Changed the same day:** ledge, gasket, lid, size and wiring are now in [wiring and sealing](wiring-and-sealing-2027-01-02.md).

Drawing in [`mechanical/fixed_head`](../../mechanical/fixed_head/README.md): 278 x 77 x 145 mm, dry, lid with seal. It floats by about 1.2 kg and needs ballast of about 1.5 kg.
Sender above, receivers below, 10 mm apart. The pole clamps underneath, and a hinge sets the tilt.

## How it was calculated, and limits

- `sim/head/ceramic_fem.py`: two-dimensional finite elements with ceramic, filler, epoxy and water. A finer grid changes the results by at most 1 dB. The uncut 5 mm plate comes out at 455 kHz, where theory puts
  it. Material data are textbook values; cork and foam are typical values.
- `hardware/pipeline/crosstalk.py`: field solution between tracks, summed over the real copper of `rx8`. Leaks between part bodies and through the ground layer are left out. Coils are treated as small magnets (est.).
- Measuring one cut piece stays the first step. If it rings elsewhere, sweep, switch clock and one capacitor per receiver follow it.
- 72 strips with a middle cut mean about 150 half strips. Cutting is now the most laborious job of the build.
