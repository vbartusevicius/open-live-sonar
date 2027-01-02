# Cheaper fixed heads, 2027-01-01: audio chips, one board design, used parts

Status: **waiting for the owner.** Costs are estimates, detection is simulated, nothing was built or ordered (ADR-0005).
Question from the owner: where do the costs come from, and can used electronics or medical devices lower them?

**Update 2027-01-02:** the owner can solder boards at home and has an M18 battery. The board design, converter, totals and spending steps
are replaced by the [home-soldered head](home-soldered-head-2027-01-02.md).

## Result

| Fixed head | Before | Now (est.) | If one board order must be repeated |
|---|---|---|---|
| Small: 32 receivers, 11 cm | EUR 1,400 to 1,900 | **EUR 690** | EUR 880 |
| **Large: 64 receivers, 25 cm** | EUR 2,050 to 2,350 | **EUR 750** | EUR 940 |

**Build the large one.** The factory assembles at least two boards, and two 32-receiver boards are the large head. It costs only EUR 60 more
and finds all resting 25 cm fish at 25 m and 90 % at 48 m.

The price assumes you own a phone or laptop and a power tool battery (otherwise add about EUR 60). Tools are about EUR 110 on top (network analyser EUR 46, used USB oscilloscope), and your work is free.
The electronics and software still have to be designed and debugged: **money goes down, work and risk do not.**

## Where the money went, large head

| Part | Before | Now | How |
|---|---|---|---|
| Boards, assembled | 380 | 95 | one simple board, made twice; the phone does the picture |
| Receiver chips, 64 | 360 | 95 | audio converters instead of ultrasound or fast converters |
| Ceramic elements | 260 | 119 | 4 stock plates (1 spare), cut by hand |
| Case, seals, cable | 130 | 60 | printed housing filled with epoxy |
| Transmitter | 110 | 30 | a few transistors, curved from the same ceramic |
| Pole, stake, clamps, weight | 110 | 60 | no motion sensor: the bed's echoes do that job |
| Small computer and Wi-Fi link | 100 | 15 | used travel router; your phone computes |
| Battery and charger | 62 | 10 | adapter for a power tool battery |
| Shipping | 60 | 60 | |
| FPGA module | 60 | 29 | LED-wall card |
| Reserve | 408 (25 %) | 172 (30 %) | larger share, because more is hand-made |
| **Total** | **2,040** | **745** | |

The small head needs 1 ceramic plate less and a smaller case: EUR 686. Price anchors are in the next tables; the rest are my estimates.

## The saving that matters: audio chips

The TI [TLV320ADC5140](https://www.lcsc.com/product-detail/adcs-dacs-special-purpose_texas-instruments-tlv320adc5140irtwr_C2876368.html) holds four
converters with built-in gain and costs from USD 2.78, so about EUR 0.80 per receiver with VAT. The ADS7046 in this repository's design costs USD 3.93
per receiver.

Audio chips cannot hear 450 kHz. One small electronic switch per receiver, run at 420 kHz, shifts the echo down to 7 to 52 kHz.

- **Speed:** TI confirms all four converters work at 192 kHz ([SBAA381](https://www.ti.com/lit/pdf/sbaa381)), and pass up to 57 kHz
  ([datasheet](https://www.ti.com/lit/ds/symlink/tlv320adc6140.pdf), sister chip).
- **Loss:** 0.7 dB against a perfect receiver, if each receiver has a small coil (calculated, `sim/concepts/cheap_rx.py`). Without the coil noise from
  outside the band gets in.
- **Needs a preamplifier:** for example the [OPA1678](https://www.lcsc.com/product-detail/C192421.html), two for USD 0.65, 4.5 nV, out of stock there on 2026-12-31.
  The USD 0.08 [GS8632](https://www.lcsc.com/product-detail/Low-Noise-OpAmps_Gainsil-GS8632-SR_C157703.html) is noisier (13 nV), about as loud as the water itself.
- **Not checked:** noise of the whole chain on a real board, and crosstalk from the switch clock.

Buy these chips new. They cost less than the time to unsolder them, and used ones have unknown damage.

## What scrap can give

| Source | Verdict | Why |
|---|---|---|
| **LED-wall card, Colorlight 5A-75B** | **Use**, [USD 20 to 25](https://blog.yosyshq.com/p/colorlight-part-1/) | FPGA, two gigabit ports, free tools. Its output chips must be swapped for two-way ones |
| **Old phone or laptop** | **Use** | does the picture and the display |
| **Used travel router** | **Use** | the Wi-Fi link |
| **Power tool battery** | **Use** | safe pack with charger |
| Bitcoin miner board EBAZ4205 | Only for the small head | [about USD 5 in China](https://github.com/xjtuecho/EBAZ4205), but 100 Mbit/s: 64 receivers need about 110 |
| Used side-scan transducer, 455 kHz | For tests or as a sender only | right frequency, but its beam is 55 degrees tall; receivers need 7 |
| **Hospital ultrasound scanner** | **No** | a [Mindray DP-20 "for parts"](https://www.ebay.com/itm/287510716293) is listed at USD 725. Chips are hard to unsolder and cost more than new audio chips |
| Hospital probes | No | made for 2 to 5 MHz, which water swallows within metres |
| Physiotherapy heads (1 MHz), humidifiers (1.7 MHz), cleaners and parking sensors (40 kHz) | No | wrong frequency |
| Broken live sonar heads | No | elements are cast in hard resin and break when freed |
| Loose cells from old laptop packs | No | fire risk next to water |

The frequencies of the "No" rows are general knowledge, not measured.

## Cutting your own ceramics: does it cost fish?

Stock plate: [Steminc 45 x 45 x 5 mm, 440 kHz, USD 26](https://www.steminc.com/PZT/en/piezo-plate). Two 23 mm strips per plate. A 2022 paper made good
[590 kHz transducers from cut plates in printed housings](https://pmc.ncbi.nlm.nih.gov/articles/PMC9823623/).

Hand-made elements differ. Simulated, 10 rivers per figure, resting fish, 0.15 degrees of shake:

| Elements | 25 cm fish at 25 m, small / large head | Salmon at 48 m, small / large |
|---|---|---|
| Perfect | 70 / 100 % | 100 / 100 % |
| Spread 3 dB and 30 degrees, 1 in 16 dead | 30 / 60 % | 100 / 100 % |
| Spread 6 dB and 60 degrees, 1 in 8 dead | 0 / 10 % | 80 / 100 % |
| **The first case after calibration (1 dB, 10 degrees left)** | **60 / 100 %** | **100 / 100 %** |
| Ten times weaker signal | 70 / 80 % | 100 / 100 % |
| Narrower pulse spectrum (spot 3.3 cm deep) | 80 / 100 % | 100 / 90 % |

So crude elements are fine **if** the head is calibrated once against a ping-pong ball in a lake. Skipping that loses the small fish.

**Open risk:** a 3.5 mm wide piece of a 5 mm thick plate also swings sideways, which can spoil it. Each piece may need a second cut down its middle.
Measure one piece before cutting the rest.

## Tried and not used

- **Two senders in turn** to halve the receivers: false echoes stay only 13 to 21 dB down in calm water and 7 to 10 dB in strong swirls. With receivers at about
  EUR 1.50 each it is not worth it.
- **Plastic film receivers (PVDF)**, in this repository's plan: the sheet costs about USD 476 (repository note, 2026-12-03).

## How to spend it so that little is lost

| Step | Spend (est.) | Go on if | Kept if you stop |
|---|---|---|---|
| 1. Temperature log | 105 | as in the [river test](river-test-2027-01-01.md) | the logger |
| 2. One ceramic plate and a EUR 46 network analyser | 110 | a cut piece rings cleanly near 450 kHz | the analyser |
| 3. Two boards, LED-wall card, 8 elements wired, one sender | 300 | it hears a ping-pong ball at 25 m in a lake, then a dead fish in the river | nothing else |
| 4. The other 56 elements, case, pole | 220 | | |

Step 3 replaces the EUR 480 test with a bought transducer: its parts go into the sonar. Shipping is included; the reserve comes on top.
**Pole:** the current twists the longer head about four times as hard. At 0.6 m/s a 4 m steel pole then turns about 0.13 degrees in gusts instead of 0.08 (calculated).
The large head still found 83 % of 25 cm fish at 25 m with 0.45 degrees of shake (6 rivers).

The weakness stays the same as before: large humps in the bed hide fish, whatever the head costs.
