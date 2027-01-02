# Concept study, 2027-01-01: the cheapest sonar that sees 25 cm fish at 50 m

**Newer recommendation: [a small fixed head on a 2 cm pole](bank-pole-2027-01-01.md).** The owner rejected the turning head and its ladder.
The figures below are for that turning head.

Status: **waiting for the owner's choice.** Everything here is simulated or estimated; nothing was measured in water
(ADR-0005). Nothing was ordered. Simulator, limits and commands: [`sim/concepts`](../../sim/concepts/README.md).

## What the owner asked for (2027-01-01)

At least 15 pictures a second, fish from 25 cm, up to 50 m from the sonar, fish clearly apart from rock, at the lowest
cost. EUR 1,000 is much easier to spend than EUR 1,500.

## Result

**No product near EUR 1,000 does this. A custom head with 18 receivers in 25 cm may, for about EUR 1,100 to 1,700 (est.).**

| | 18 receivers, 25 cm | Ready-made PingLive Mini |
|---|---|---|
| Resting 25 cm fish at 48 m | 85 % (n 20, two power levels) | 0 % (n 8) |
| Swimming 25 cm fish at 48 m | 90 % | 0 % |
| Resting 72 cm salmon at 48 m | 100 % | 63 % (n 24, older score) |
| Swimming 50 cm asp at 48 m | 100 % | 9 % (35 to 48 m, older score) |
| Sideways spot at 10 / 25 / 48 m | 0.17 / 0.42 / 0.80 m | 0.38 / 0.96 / 1.84 m |

"Found" means above a threshold that gives one false mark per 50 m2 of fish-free river. n is 10 rivers per cell unless
given, so each figure is uncertain by 10 to 15 points. The custom head was tested on rivers not used for tuning.
The Mini figures use its real limits as far as known: 25 W, no access to raw data.

## What makes it work

1. **Software:** in swirling water, still stones flicker in proportion to their brightness. Dividing the change by that
   flicker raised resting 25 cm fish at 48 m from 0 of 8 to 4 of 8 rivers with the same hardware (0.5 m head).
2. **Power and pitch:** 450 kHz and about 200 W in a 1 ms coded pulse. Ten times less power changed nothing.
3. **Flat beam:** 3 degrees tall. With 10 degrees and less power, resting fish fell from 75 to 38 % (n 8).
4. **Steady and high:** 1.7 m above the bed in 2 m of water, 0.03 degrees of shake. At 0.15 degrees: 60 % if the software
   knows the angle exactly, 20 % if not (corrected after the bank runs).
5. **Not size:** heads of 0.12, 0.25 and 0.5 m with 17 to 71 receivers found about the same fish. Size buys a sharper spot.

## Where it still fails

| 18 receivers, 25 cm fish resting at 48 m | Found |
|---|---|
| Bed with humps (rms 25 cm) | 30 %: the fish lies in a sound shadow |
| Strong swirls (0.25 m/s rms) with bubbles | 10 % |
| Fish that does not move at all | 0 % |
| Strong swirls alone | 10 % |
| Ten times more particles and bubbles alone | 80 % |

Larger fish hold up better: resting barbel (55 cm) 100 %, resting salmon 70 % over humps and 60 % in strong swirls with
bubbles. A salmon that does not move at all: 10 %. Resting 25 cm fish at 10 and 25 m: 100 %.

- **Frame rate:** sound limits one pulse per picture to 14.5 a second at 50 m (10 C water). 15 a second needs 48 m or less.
- **View:** 13 degrees wide, so it must be turned. It is 5.7 m wide at 25 m.
- **Height:** the 3 degree beam covers 0.5 m of height at 10 m, so it must be tilted for near fish.
- **Species:** no. It shows a spot, its size and its movement.

## Cost (estimates, one head, VAT included)

| Part | 18 receivers, 25 cm | 35 receivers, 50 cm |
|---|---|---|
| Receiver chips | 100 | 190 |
| FPGA module and controller | 50 | 50 |
| Transmitter and high-voltage supply | 60 | 60 |
| Ceramic elements | 80 | 140 |
| Boards, assembled, smallest order | 180 | 280 |
| Small computer and Wi-Fi link | 100 | 100 |
| Case, seals, cable | 110 | 170 |
| Battery and charger | 62 | 62 |
| Stand, tilt head, motion sensor | 110 | 110 |
| Shipping | 60 | 60 |
| Reserve, 25 % | 228 | 306 |
| **Total** | **1,140** | **1,528** |
| Scaled from the itemised estimate of 2026-12-31 (EUR 2,335 for 64, EUR 14.4 per receiver, two board sets) | 1,673 | 1,917 |

Test tools (EUR 700 to 950 in the 2026-12-31 review) are extra. Only some chip prices were checked. The repository's
boards failed the [circuit audit](circuit-audit-2026-12-31.md), so the electronics must be drawn again.

## Against the earlier options

| | Cost | Result |
|---|---|---|
| PingLive Mini on a stand | about EUR 840 to 950 | salmon to about 10 m; no 25 cm fish far out |
| Half-metre head, 35 receivers | EUR 1,530 to 1,920 (est.) | same fish as 18 receivers, spot half as wide |
| 64 scattered receivers, 12 cm square, same power | EUR 1,200 to 1,500 before, 2,335 itemised | at 48 m: 50 % resting, 70 % swimming 25 cm fish, 100 % salmon |
| Motor boat, 2 crossed rows | EUR 3,265 (2026-12-31) | salmon within 2 to 3 m beside it; salmon avoid boats within 4 to 7 m ([2008](https://doi.org/10.1139/f08-128)) |
| ARIS Explorer 1800 | [EUR 122,705](https://www.fisheriesireland.ie/sites/default/files/2026-11/ARIS_report_Final.pdf) | used to count passing salmon, at up to about 34 m in the report |

## Further savings and what they cost

- **12 cm head, 17 receivers:** saves perhaps EUR 50. Resting fish the same, swimming 25 cm fish 60 %, spot twice as wide.
- **Weaker pulse:** ten times less power looks safe, so the transmitter can be simple.
- **Cheap stand:** the worst place to save. Shake costs detections.

## Before building: a river test in two steps

First log the water temperature (about EUR 105), then listen to a dead fish at 25 m with a bought transducer (about EUR 480).
Parts, prices and the results that mean build or stop: [river test plan](river-test-2027-01-01.md).

**Mounting:** nobody wades, no ladder, no motor. A 2 cm pole lies down the bank: [bank pole design](bank-pole-2027-01-01.md).

## Swirling water, product options within 12 m

Mini on its side on a pole, 72 cm salmon, 40 rivers each: calm 82 %, silty 85 %, bubbly 80 %, strong swirls 80 %,
strong swirls and bubbles 78 %, heavy bubbles as below a weir 48 %, large temperature differences 57 %, no fish movement
20 %.

## Not checked

Real Neris temperature, bubble and bed data; weeds; rain and boat noise; cavitation at the transmitter; the effort to
write and debug the electronics and software; a depth other than 2 m; a bed that slopes.
