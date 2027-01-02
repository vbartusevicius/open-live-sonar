# rx8: eight receivers on one 31.2 x 100 mm board

Status: **drawn and simulated, never built.** Do not order it: nobody has bought or measured anything (ADR-0005/0040).
One board serves eight ceramic elements. Four boards make the small fixed head, eight the large one
([plan and costs](../../../product/reviews/home-soldered-head-2027-01-02.md)).

```text
ceramic -> 220R + clamp -> x16 -> 408 kHz coil filter -> x3 -> switch at 361.4 kHz -> PCM1865 (192 kHz, 4 channels)
```

| File | What it does |
|---|---|
| `rx_chain.py` | ngspice check of one receiver: noise, gain, part tolerances, recovery after the sender's pulse, coil crosstalk |
| `schematic.py`, `sexpr.py` | writes the KiCad schematic |
| `board.py` | placement, planes, router import, soldering plan |
| `build.sh` | everything in order into `build/rx8/` (not committed): schematic, rule checks, routing, Gerbers, plots |

The boards in the owner's tool image: `docker compose run --rm -T eda "sh hardware/pipeline/rx8/build.sh"`.

## Simulated results (ngspice, amplifier and switch models built from data sheet figures)

| Check | Result |
|---|---|
| Echo lost against a perfect receiver | 0.7 dB, up to 0.9 dB with coil and capacitor 5 % off |
| Gain from ceramic to converter | 27 to 30 times over 390 to 426 kHz; unchanged up to 30 mV at the ceramic |
| After 5 V from the sender | quiet to 0.1 mV in 120 microseconds, about 9 cm of range |
| All leaks between receivers | [crosstalk review](../../../product/reviews/crosstalk-and-case-2027-01-02.md) |
| Leak between neighbouring coils (estimate) | -20 dB side by side, so coils are staggered: -35 dB |

Two things changed against the first plan. **Each receiver needs two amplifiers:** with one, about 3 dB of the echo would be lost in the converter's own noise.
The switch runs at 24.576 MHz / 68 = 361.4 kHz, because the cut strips ring near 408 kHz.

## Rule checks (KiCad 10)

Circuit: 0 errors, 0 warnings. Board: 0 errors, 0 open connections, and it matches the circuit; 4 warnings about printed text. 4 layers, tracks from 0.15 mm,
holes from 0.3 mm. The router works with chance: `build.sh` starts again from the last result until nothing is open, and may need a second run.

## Choices

- Parts on one side only, resistors and capacitors 0805. Finest pitch is 0.5 mm, on the two converters, with visible legs.
- The 16-wire ribbon follows the HUB75 pin order of the Colorlight 5A-75B. That card's output chips must first be replaced by 3.3 V two-way ones.
- The converter's second data line comes out on GPIO3, as in [TI's own design](https://www.ti.com/lit/ug/tidud37/tidud37.pdf) (register 0x11 = 0x50). If 192 kHz fails that way,
  all four channels can share one line (256 bits per frame).
- All converters share one chip select: they always get the same settings.

## Not checked

- The ceramic is modelled as 200 pF and 3 nV of noise (est.). Measure a cut piece before ordering boards.
- The converter's noise up to 69 kHz, digital noise on the board, and the real amplifiers.
- The coil (Murata LQH32MN101J23L) was out of stock at LCSC; other shops carry it.
