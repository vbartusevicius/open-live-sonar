# tx1: battery input, 5 V supply and transmitter on one 31.2 x 100 mm board

Status: **drawn and simulated, never built.** Do not order it: nobody has bought or measured anything (ADR-0005/0040).
One board serves either fixed head, next to the [receiver boards](../rx8/README.md).

```text
M18 -> reverse polarity switch -> cut-off at 15 V -> 5 V converter -> receivers, LED-wall card, router
                                              \-> 12 V store -> two driver chips -> ring coil 10:50 -> ceramic sender
```

`tx_chain.py` holds the calculations, `schematic.py` the circuit, `board.py` the layout. `build.sh` runs everything into `build/tx1/`
(not committed): `docker compose run --rm -T eda "sh hardware/pipeline/tx1/build.sh"`.

## Simulated results

The sender is eight split strips, 30 x 23 mm, curved, of the same ceramic as the receivers. Its impedance comes from the
[finite element model](../../../sim/head/ceramic_fem.py); the directivity (21 dB) is an estimate. The fish simulations need about 182 dB (est.: 50 dB/rtHz of river noise).

| Case | Loudness | Over need | Peak at the sender |
|---|---|---|---|
| As calculated, 386 to 430 kHz | 193 dB | 11 dB | 72 V |
| Strips ring 5 % lower or higher, sweep not moved | 193 dB | 11 dB | 63 to 83 V |
| Strips ring 10 % lower, sweep moved with them | 193 dB | 11 dB | 73 V |

| Fault or condition | Result |
|---|---|
| Battery low | off at 15.1 V (14.7 to 15.4 with part tolerance), on again at 16.5 V (16.1 to 16.9) |
| Switched on in air | 123 V peak, 58 mW on average; nothing overheats in this model |
| Signal stuck on or off | the series capacitor blocks it |
| Signal stuck pulsing | the 12 V regulator limits it to about 0.1 A (from its data sheet class, not simulated) |
| One pulse | the 12 V store drops by 0.23 V |

## Rule checks (KiCad 10)

Circuit: 0 errors, 0 warnings. Board: 0 errors, 0 warnings, 0 open connections, and it matches the circuit. 4 layers, parts on one side, resistors and
capacitors 0805 or larger, no legs finer than SOT-23 (0.95 mm).

## Choices

- **Epoxy front layer, about 1.45 mm, on sender and receivers.** Without it the response is much narrower.
- The strength of the pulse is set by sliding the two drive signals against each other. No high-voltage supply is needed.
- The ribbon has the order of the receiver boards: pins 3 and 7 drive the sender. The small head uses a free connector of the LED-wall card. The large head
  has none free, so this board shares the ribbon of receiver board 8, whose R3 and R6 are left out.
- Pin 8 carries a 2.05 MHz clock (24.576 MHz / 12) that times the 5 V converter and keeps it clear of the sonar band and the mixer. Without the clock it runs by
  itself near 1.85 MHz, with a tolerance too wide to trust. Confirm that the card version drives pin 8.
- After the cut-off the board still draws about 1.1 mA (calculated: R10, R11, R1 and R2). **Take the pack off after use.**
- A fuse of 3 A belongs at the battery adapter, not on this board.
- The TL431 must have the leg order of TI's DBZ package (1 cathode, 2 reference); some makers swap these two.

## Not checked

- **The strips' own frequency.** The model says about 408 kHz. One cut plate and a network analyser decide this before any board is ordered; then sweep, mixer clock and coil capacitors follow.
- Converter noise reaching the receivers, heat, the real ring coil, and 5 V start-up with everything connected.
