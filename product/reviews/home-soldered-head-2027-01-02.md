# Home-soldered head, 2027-01-02: eight small identical boards

Status: **waiting for the owner.** Costs are estimates, nothing was designed in detail, built or ordered (ADR-0005).
The owner has a PCB heating table and hot air, finds 0805 parts easy and owns a Milwaukee M18 battery. This changes how the
[cheaper fixed head](cheap-head-2027-01-01.md) should be built. Detection figures stay as they were.

## Result

| Fixed head | Factory-assembled | Soldered at home | If one board order must be repeated |
|---|---|---|---|
| Small: 32 receivers, 11 cm | EUR 690 | **EUR 595** | EUR 655 (was 880) |
| Large: 64 receivers, 25 cm | EUR 745 | **EUR 740** | EUR 800 (was 940) |

Soldering hardly lowers the price of the large head, because the chips and ceramics cost the same. It lowers the **loss when something
goes wrong**: a board mistake costs about EUR 60 instead of 190, and the first river test comes after EUR 415 instead of 515.

## The plan: eight boards of eight receivers

One small board, about 31 x 100 mm, carries 8 receivers. Four of them make the small head, eight the large one. Order ten bare boards and a
stencil once; fill **one** board first.

- It fits the LED-wall card: that card has [eight connectors](https://github.com/q3k/chubby75/tree/master/5a-75b), one 16-wire ribbon per board. Each board returns four data wires.
- A dead board is swapped, not repaired inside the head. Two spare bare boards are included.
- At 100 mm or less the [stencil costs USD 3](https://jlcpcb.com/resources/small-stencil) plus shipping.

| Part | Choice | Why |
|---|---|---|
| Converter, 2 per board | TI [PCM1865](https://www.lcsc.com/product-detail/C181312.html), from USD 3.64 for 4 receivers, 552 in stock on 2026-12-14 | Legs are visible, so a bad joint can be seen and fixed. The cheaper TLV320ADC5140 (USD 2.78) hides its joints underneath |
| Preamplifier | OPA1678 in the 8-leg SOIC case | large legs |
| Resistors, capacitors | 0805 | as the owner prefers |
| Coil, 1 per receiver, after the preamplifier | 100 uH with 1.2 nF | small enough for 0805 or 1008; a coil directly at the ceramic would need about 600 uH |

The PCM1865 datasheet lists four channels at 192 kHz and passes sound up to 0.454 of the rate, 87 kHz
([datasheet](https://www.ti.com/lit/ds/symlink/pcm1863.pdf)). Calculated loss: 0.7 dB, the same as before (`sim/concepts/cheap_rx.py`).
**Place the filter slightly high:** 5 % too low costs 2.3 dB, 5 or 10 % too high only 0.4 dB. Aim for about 460 kHz.

Work: about 160 small parts per board (estimate), so about 1,300 for the large head. The factory could still place them if that is too dull.

The LED-wall card needs its output chips swapped for two-way ones (20 legs, hot air), a [known change](https://zeromips.org/posts/2022-05-29-5a-75b/).

## Milwaukee M18 battery

The sonar should draw about 10 W (estimate: receivers 3, card 2, router 3, losses 2). With 15 % kept in reserve:

| Pack | Running time (calculated) |
|---|---|
| 2 Ah | 3 h |
| 5 Ah | 7.5 h |

The phone uses its own battery. **The pack must not be connected bare:** M18 tools read the pack's low-voltage signal and switch themselves off
([forum report](https://forum.allaboutcircuits.com/threads/5s-bms-strictly-for-undervoltage-protection.184717/post-1705390)), so a sonar that does not can ruin it.
Add a fuse and a cut-off at 15 V. A plain [adapter](https://www.ebay.de/itm/202832968801) was about EUR 16 delivered;
[one with a cut-off](https://www.partsbuilt.com/battery-adapter-with-low-voltage-protection-milwaukee-dewalt-compatible) is USD 24.95 before shipping. The pack stays on dry ground.

## Cost

| Part | Large | Small |
|---|---|---|
| Ten bare boards, stencil, transmitter board, small parts | 65 | 53 |
| Receiver chips with spares | 110 | 55 |
| Ceramic plates | 119 | 89 |
| Case, seals, cable | 60 | 45 |
| Transmitter | 30 | 30 |
| Pole, stake, clamps, weight | 60 | 60 |
| Router | 15 | 15 |
| M18 adapter, fuse, cut-off | 20 | 20 |
| Shipping | 60 | 60 |
| LED-wall card | 29 | 29 |
| Reserve, 30 % | 170 | 137 |
| **Total** | **738** | **593** |

Tools on top: about EUR 120 (network analyser, used USB oscilloscope, solder paste). Board prices are my estimate, not a quote.

## Spending steps, large head

| Step | Spend (est.) | Total | Go on if |
|---|---|---|---|
| 1. Temperature log | 105 | 105 | as in the [river test](river-test-2027-01-01.md) |
| 2. One ceramic plate, network analyser | 110 | 215 | a cut piece rings cleanly near 450 kHz |
| 3. Ten bare boards, parts for one, LED-wall card, sender, battery adapter | 200 | 415 | it hears a ping-pong ball at 25 m in a lake, then a dead fish in the river |
| 4. Parts for the other boards, ceramics, case, pole | 305 | 720 | |

The reserve (EUR 170) and the oscilloscope come on top. After step 3 the choice between small and large is still open.

## Not checked

Noise and crosstalk on a real board, the card's wiring with eight ribbons, and whether the chips stay in stock.
