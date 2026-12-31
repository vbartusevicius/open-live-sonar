# Concept review, 2026-12-31: which sonar to build

Status: **waiting for the owner's choice.** Nothing here has been measured on hardware. Figures are calculated or
simulated unless a source is linked; "est." is an estimate.

## The scene that decides

Owner on the river bank, water about 1 m deep, head on a pole in the river bed, turned to the river centre. They want
to see salmon near stones and the bed, the layers in which other fish swim, and separate fish. A 90° view is
enough. Assumed range: 2–12 m must work, 15 m is the goal (not yet confirmed by the owner).

## Recommendation

1. **Stop the present `4×64` design** (four frequency bands from four corners). Order none of its boards.
2. **If we build, build the crossed layout:** one band near 600 kHz, a horizontal row of 64 receivers and a vertical row
   of 8 transmitters that sends height beams in turn. 12 transmitters are the option for finer height.
3. **Before any large board:** try a ready-made live sonar at the same spot, then build a small 8-receiver,
   4-transmitter test board.
4. **Treat it as a personal project for now.** The margin at 50 units is about 42 % (est.) and no demand is proven.

## Why the present design goes

It gets its sharpness by adding four bands as if each echo kept a fixed phase between them. That holds for one point.

| At 20 m, 600 kHz region | Sideways beam | False echoes beside the object |
|---|---|---|
| Present, single point | 0.90° | −33 dB |
| Present, object 1 cm deep in range | 1.80° | −16 dB |
| One transmitter, 64 receivers, any depth | 2.10° (1.64° with a better weighting) | −31 dB (−30 dB) |

- Height from the four bands is also unreliable: at 10 m a compact fish gives 2 cm median error, but 33 cm in the worst
  10 % of cases.
- Its receivers are 50 mm tall and see only about 2.4° in height, so about one layer.
- Limit of this result: it assumes independent echoes, which is too pessimistic for a fish seen exactly side-on.

## Can height be separated in 1 m of water?

Own image-source simulation: direct, surface and bed paths, four pings averaged, head at 0.5 m, no electrical noise.
Share of cases in which two equal fish, one above the other, show as two (rippled surface / calm surface):

| Transmit row | Distance | 30 cm apart | 40 cm | 50 cm | 60 cm |
|---|---|---|---|---|---|
| 4 bars, 48 mm, 2.8° | 5 m | 6 / 5 % | 95 / 99 % | 100 % | 100 % |
| | 10 m | 0 % | 0 % | 0 % | 9 / 20 % |
| | 15 m | 0 % | 0 % | 0 % | 0 % |
| 8 bars, 80 mm, 1.7° | 5 m | 100 % | 100 % | 100 % | 100 % |
| | 10 m | 0 % | 20 / 11 % | 100 % | 100 % |
| | 15 m | 0 % | 0 % | 0 % | 45 / 65 % |
| 12 bars, 100 mm, 1.4° | 5 m | 100 % | 100 % | 100 % | 100 % |
| | 10 m | 6 / 0 % | 100 % | 100 % | 100 % |
| | 15 m | 0 % | 1 / 0 % | 42 / 35 % | 99 / 100 % |

**A salmon 20 cm above the bed, directly over a stone 10 dB brighter, at 10 m:** seen in 15–38 % of cases with every
row, where 10 % would be chance. Height cannot show it. Movement, shadow or a gap to the side must. With the fish 50 cm
above the bed, 8 or 12 bars show it at 10 m in all cases, also over a stone 20 dB brighter.

### Deeper water

The owner fishes the Neris, where fish stay deeper than 1 m. The 8-bar case was repeated at 1.5, 2 and 3 m, head 1 m above
the bed, tilted to fish centred 0.6 m above it (60 cases each). Depth changes the results by at most 10 points:

| Distance | Two fish 30 / 40 / 50 / 60 cm apart | One fish 20 / 30 / 40 / 50 cm above the bed, stone +10 dB |
|---|---|---|
| 5 m | 100 % for all | 30–37 / 100 / 100 / 100 % |
| 10 m | 0 / 23–32 / 100 / 100 % | 22–32 / 25–52 / 100 / 100 % |
| 15 m | 0 / 0 / 0 / 22–32 % | 5–12 / 25–38 / 40–50 / 87–97 % |

New limits from depth: the view is only about 8° tall (0.7 m at 5 m, 1.4 m at 10 m, 2.1 m at 15 m), so the head needs a
tilt joint; a ledge hides fish behind it; a longer pole shakes more.

A 90° view (−3 dB at ±45°) allows transmit bars only about 1.5 mm wide (calculated). Cutting and matching them is a
stage 2 risk beside the film.

## Second round: eleven concepts in one 3-D simulation

Same scene for all: bed sloping to 2.5 m, cobbles, surface echo, noise, pole shake. Smallest gap = at least 95 % of 40
cases. Salmon columns: 5 % false alarms, 18–26 cases. Simulated only; costs are estimates.

| At 10 m | Side gap | Height gap | Salmon 25 cm up, still | 15 cm up, bed learned | Parts, est. | Pictures/s |
|---|---|---|---|---|---|---|
| Floating board, 32 receivers, looks down | 20 cm | ≤ 5 cm | 100 % | wrong, see third round | €650–900 | 20+ |
| 64 scattered receivers + 8-bar column | 40 cm | 25 cm | 100 % | 81 % | €1,200–1,500 | 6 |
| Turning mirror 240 × 180 mm, 8 feeds | 25 cm | 30 cm | 100 % | 92 % | €600–850 | 0.3–1 |
| Fluid ball lens, 110 mm | 60 cm | 60 cm | 8 % | 69 % | €1,100–1,600 | 3 |
| Frequency-steered strips, 175 mm | 60 cm | 60 cm | 72 % | 89 % | €600–850 | 6 |
| Crossed layout, nine height beams | 50 cm | 50 cm | 12 % | 81 % | €1,200–1,500 | 6 |

Rejected: coded mask, 12-receiver tracker, scattered receivers without the column, bed rope. Spare: turning flat strip.

**Corrections to this memo:** the crossed layout needs 50 cm sideways at 10 m, not 29 cm, for reliable separation. With
five fixed height beams it needs 80 cm in height; 50 cm needs nine beams, so about 6 pictures/s, not 11.

**New recommendation:** floating board first, tried with a bought live sonar; then the scattered disc in place of the
crossed row, from two of the same 32-receiver boards. The owner has not chosen yet.

## Third round: present design, rows, motor boat

Same simulator, 10 m, nothing measured. The owner leans towards the scattered receivers with a column, and keeps the boat.

- **Present 4×64:** 40 cm sideways, no reliable height. Copies of each fish about 1.8° above and below, −1 dB. Salmon
  25 cm above stones found in 12 % of still pictures.
- **Rows instead of a disc (64 receivers):** height comes from spreading them over about 100 mm. One row 8 %, two rows
  25 mm apart 4 %, four rows over 99 mm 100 %. Even spacing makes a false echo of −5 dB at 26°; uneven spacing brings it
  to −21 dB (disc −24 dB). **Proposed: four rows of 16, uneven spacing**, 40 cm sideways and 20 cm in height.
- **Motor boat, 120° × 90°:** 64 receivers across, 16 transmitters along. In 2.5 m of water a salmon shows from 25 cm
  above stones below the boat and 2 m aside, from 40 cm at 3.5 m aside or 1 m ahead. At 1.5 m ahead: not reliable.
- **Holding the spot:** two motors, bow upstream, plain satellite position: 1.3 m typical error up to 1.3 m/s, 35 W at
  1 m/s. The Neris was measured at 0.3–0.7 m/s in summer low water
  ([study](https://lmaleidykla.lt/ojs/index.php/energetika/article/download/3254/2059)).
- **Correction:** the earlier 100 % for a salmon 15 cm above stones below the floating board was wrong. The test cut off
  the bed below the board. The limit is 25 cm.

## Fourth round: square pole head, one flat boat picture

The owner chose the scattered receivers for the pole, as a square instead of a disc, and one flat map from the boat with
colour for height. Still simulation only.

- **Pole head:** 64 pads of 1.3 × 10 mm in 120 × 120 mm, places found by simulated annealing (minimise the strongest false
  echo over the view and the chirp; 1.5 mm free beside a pad, 32 per half). Six runs ended between −20.9 and −21.4 dB; the
  old disc scores −13.5 dB. After the agreement check −32 dB (disc −24 dB). At 10 m: 30 cm sideways, 25 cm in height, salmon
  25 cm above stones 100 %. At 15 m: 50 and 40 cm, 42 %.
- **Boat front:** two crossed rows of 32 receivers, each with a crossed row of 16 transmitters. An echo counts only where
  both views see it. The scattered square fails under the boat: the bed leaks everywhere. A single row of 64 smears fish
  lengthwise. About 4 pictures/s.
- **Boat result:** salmon 35 cm above the bed shown in 164 of 168 pictures within 2.7 m, 2 of 24 at 3.1 m aside, 5 of 12
  within 50 cm of a big boulder. Over a boulder's edge it cannot be told from the boulder (same mark in the empty river).
  About two false marks per picture.

## Fifth round: 64, 96 or 128 receivers, pole against boat

All in random rough rivers (3.75 stones per m2, boulders, dunes, sound shadows), a 72 cm salmon 35 cm above the bed at
random places. Seen = louder than 95 % of the same places without fish. Simulated only. 136 to 320 fish per pole number.

| Salmon in one picture | 5 m | 10 m | 15 m | Strongest false echo | Price with VAT |
|---|---|---|---|---|---|
| Present 4×64 | 88 % | 55 % | 20 % | | |
| Square, 64 | 98 % | 88 % | 56 % | −32 dB | €2,335 |
| Square, 96 | 99 % | 90 % | 64 % | −35 dB | €2,715 |
| Square, 128 | 99 % | 96 % | 71 % | −35 dB | €3,255 |

- Beam width stays 0.7° to 0.8° and pictures per second stay the same: both do not depend on the receiver count.
- Learning the bed adds little in this river (58 % against 56 % at 15 m), unlike the simpler river of the round before.
- At 5 m the 8° view is 70 cm tall. 17 height beams instead of 9 raise small fish 1 m above the bed from 27 to 83 %.
- Boat with the real map software, 8 new random rivers, salmon 0-1 / 1-2 / 2-3 m aside:
  2×32 receivers 14 of 16 / 13 of 16 / 9 of 16 (€3,265), 2×64 receivers 15 of 16 / 11 of 16 / 4 of 16 (€4,185).
  False marks per picture: 1.9 and 0.4.
  The map settings were made for 2×32, so the 2×64 result may improve; nothing shows yet that it is worth its price.
  The 98 % within 2.7 m of the round before came from 16 hand-picked places on two riverbeds and was too good.
- Prices contain two sets of each board, because the assembler builds at least two. Chips checked at JLCPCB on
  2026-12-31; boards, FPGA module, case, cut ceramic and boat are estimates. Test piece and tools (€700 to 950) are
  extra.
- 96 receivers just exceed the free pins of the FPGA module; 128 need a second module and probably six layers.

Recommended: pole, 64 receivers; 128 only if 15 m matters. The test piece is the same for all three.

## What others do

- **ARIS 1200/1800** (salmon counting): 28° × 14° view, 48 or 96 beams, 3–15 pictures/s
  ([1200](http://www.soundmetrics.com/products/aris-sonars/ARIS-Explorer-1200/016623-A-ARIS-Explorer-1200-Specifications),
  [1800](http://www.soundmetrics.com/products/aris-sonars/ARIS-Explorer-1800/016622-A-ARIS-Explorer-1800-Specifications)).
  One tall beam: no height for each fish.
- **Alaska river practice:** at shallow sites the beam fills the water from bed to surface, aimed 1–1.5° down, and 4° down
  where the surface echo was strong. The authors expect a narrower vertical beam to help there
  ([ADF&G 2009](https://www.adfg.alaska.gov/fedaidpdfs/fms09-03.pdf)). A 2° lens is used on the Sheenjek River to reduce
  surface and bed echoes ([ADF&G 2025](https://www.adfg.alaska.gov/FedAidPDFs/FDS25-25.pdf)).
- **Water Linked Sonar 3D-15:** 90° × 40°, 0.85° × 1.6°, 15 m, 5 pictures/s at 1.2 MHz
  ([datasheet](https://waterlinked.com/datasheets/sonar-3d-15)), listed at
  [$32,790, "not available for sale"](https://waterlinked.com/shop/wl-21045-2-sonar-3d-15-689).
- **Crossed rows** are an established way to get 3-D ([IEEE](https://ieeexplore.ieee.org/document/7003133/),
  [Seapix](https://arxiv.org/pdf/2303.17979)).
- **Open source:** no other open imaging-sonar hardware was found. Useful software and data: 1,500 annotated ARIS salmon
  videos ([Caltech](https://data.caltech.edu/records/1y23m-j8r69)) and simulators with approximate multipath
  ([survey](https://arxiv.org/pdf/2606.06130)).

## Options

| | Present, repaired | Crossed layout (B) | Crossed, 4 bars (A) | Ready-made live sonar |
|---|---|---|---|---|
| Sideways at 10 m | 16–32 cm, false echoes | 29 cm | 29 cm | not checked |
| Height | unreliable | two fish 50 cm apart at 10 m | 60 cm often fails at 10 m | slice or fan, not both |
| View | 90° | 90°, about 11 pictures/s at 12 m | 90° | 39° (PingLive Mini) |
| Parts, est. | €1,100–1,400 | €1,200–1,500 | €1,100–1,300 | €750–2,700 |
| Works first time, reviewer's guess | 10 % | 45 % | 45 % | 85 % |
| Verdict | reject | **ADOPT, in stages** | fallback | **try first** |

Three structural taxes of the present design: phase between bands (drives five boards and 737 Mbit/s), hand-fitted and
off-board parts at 30 % of cost, and a full board set before any acoustic measurement.

## Steps and stop rules

| Step | Money, est. | Continue if | Stop if |
|---|---|---|---|
| 1. Ready-made live sonar at the spot | borrow, or about €750 and resell | it leaves out what the owner needs | it already shows salmon and layers well enough |
| 2. Small board, 8 receivers, 4 transmitters | €450–550 | film at least 16 µV/Pa and ±2 dB; neighbours −25 dB; noise ≤ 12 nV/√Hz; ball height within 5 cm at 5 m | film fails twice |
| 3. 64 receivers, 8 transmitters, lake | €600–800 | two balls 50 cm apart in height seen at 10 m | side lobes above −22 dB after calibration |
| 4. River, braced pole | €100 | fish-sized target 40 cm above stones seen at 10 m | the bed hides it even when it moves |

Changed from the reviewer's plan: the €110 test of phase between bands is left out. It only serves the design we drop.

## Not checked

- Patents: needed before any sale or kit. EP3945347B1 (Navico) is one to screen.
- Using sonar for salmon in Lithuania in closed periods: ask AAD in writing.
- Ready-made units in 1 m of stony river: no report found. Shop prices come mostly from search results.
- Bubbles, plants, pole shake, uneven bed and electrical noise are not in the height simulation.
- PVDF film on a circuit board near 600 kHz: no published measurement found.

Circuit faults of the present boards: `circuit-audit-2026-12-31.md`.
