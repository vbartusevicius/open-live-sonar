# What a castable live sonar can and cannot do

Written 2026-11-15 for the owner's "golden expectation": *Garmin/Lowrance-style professional live sonar, castable
from the shore, a few hours of battery, great resolution, great distance.* Numbers come from
`tools/acoustics/array_budget.py` (tables in `docs/acoustics.md` §10) and are **estimates until measured**.

## TL;DR

> **Direction decided (ADR-0013):** stake/wading head primary (§8), boat uses the same head, castable
> Float secondary. §1–7 below analyse the castable; §8 analyses the stake head.

1. **A live imaging sonar you can cast is possible.** Nobody sells one. A few hours of battery is easy: v1 needs
   ≈ 0.8 W, against ≈ 21 W for LiveScope.
2. **LiveScope-level sharpness in a castable is not possible.** It needs a ~100 mm array, 128 channels and ≈ 10 W,
   which means a ≈ 440 g puck. The castable ceiling is about **1.2°** (64 channels, ~150 g), against LiveScope
   Plus's ≈ 0.7°. v1 (16 channels) is **4.8°**.
3. **"Great distance" changes meaning.** A boat sonar looks 60 m ahead because the boat can't go there. From the
   shore you *throw the sensor* there (50–80 m, limited by Wi-Fi and your rod). The sonar then looks down 20–30 m
   (fan) or 100 m (deep vendace beam).
4. **The hard limits are size, wireless bandwidth and shallow water**, not battery.
5. Start at 16 channels (cheap, learn everything), keep the board outline ready for 32, and treat 64 as the
   castable maximum.

## 1. The five things that decide everything

| Lever | Physics | What it costs in a castable |
| --- | --- | --- |
| **Aperture** (array length L) | sharpness θ ≈ 0.886 · λ / L | the puck diameter. Ø 80 mm → L ≤ ~70 mm |
| **Channels** (N elements) | to steer ±30° without ghost images, pitch ≤ λ/1.5, so L = N · pitch | power (~6 mW/ch here), board area, ADC cost, data rate |
| **Frequency** | λ = c/f; higher f → smaller pitch and sharper for the same L, but more absorption | range: at 4 °C, 30 m costs 65 dB at 500 kHz vs 79 dB at 900 kHz |
| **Energy** | battery Wh = power × hours | mass: ~4 g of Li-ion per Wh, and a castable must stay ≤ ~150 g |
| **Link** | raw data = N × 2 × samples × fps | Wi-Fi from a float (assumed ~8 Mbit/s at 50 m). Above that the puck must beamform itself (+0.6 W, bigger FPGA) |

Sharpness depends on **N alone** once the pitch is set by the steering angle (16 → 4.8°, 32 → 2.4°, 64 → 1.2°),
whatever the frequency. Frequency only decides how big the array is and how far it reaches.

## 2. Side by side

| | Garmin LiveScope Plus | **Float v1** (16 ch) | Float 32 | Float 64 (castable ceiling) | "LiveScope in a puck" |
| --- | --- | --- | --- | --- | --- |
| Frequency | 530–1,100 kHz | 500 kHz | 500 kHz | 900 kHz | 1 MHz |
| Array length | ~100 mm (est.) | 32 mm | 63 mm | 70 mm | 98 mm |
| Beam sharpness θ | ≈ 0.7° | 4.8° | 2.4° | 1.2° | 0.76° |
| Two fish separable at 10 m | ≈ 12 cm | 83 cm | 42 cm | 21 cm | 13 cm |
| Field of view | 135° × 20° | 40° shown (60° formed) × ~15° | same | same | 135° |
| Frame rate at 20 m | 15–25 fps | 15–20 fps | same | same | same |
| Range-direction detail | cm | ≈ 4.4 cm | same | same | — |
| Power | 21 W typ / 58 W max | ≈ 0.8 W | ≈ 1.6 W | ≈ 1.8 W | ≈ 10 W |
| Battery for 3 h (+60 % margin) | boat battery | 15 g (fitted cell is larger: 5 h+) | 30 g | 34 g | 190 g |
| Weight | 1.0 kg head + 2.0 kg box | ≈ 110–140 g | ≈ 130 g | ≈ 150 g | ≈ 440 g |
| Beamforming | black box | phone | puck | puck | puck (5 W SoC) |
| Castable | no | **yes** | yes | yes, at the limit | **no** |
| Parts + tools cost | $1.5–3 k + plotter | ≈ €1,000 incl. tools | + ≈ €150–250 (est.) | + ≈ €500–800 (est.) | — |

Reading the table: v1 is a big step over a Deeper (13 separate beams instead of one cone) but about 6–7× coarser
than LiveScope. Float 64 gets within ~2× of LiveScope Plus (close to LiveScope XR's 22″ @ 100 ft) and is still
castable, at the cost of board area, money and an on-puck FPGA.

## 3. Constraint by constraint

### Size and weight

- Deeper is 65 mm and ~90–100 g. Our target is Ø ≤ 80 mm, ≤ 150 g. That is the castable envelope, and it caps
  the array at ~70 mm and the stack at ~4 boards.
- Each extra 16 channels adds one Ø ~70 mm board (≈ 8 g, ≈ 6–8 mm height).
- Weight is mostly shell + battery, not electronics.
- **Your rod decides the ceiling** (Q-4): a 150 g puck needs a heavy rod; a lighter one forces 16–32 channels.

### Battery and power

- Wi-Fi is the biggest consumer (~0.45 W). The 16 receive channels together take ~0.1 W.
- v1 runs ≈ 5–9 h on a 2,000–3,500 mAh cell (est.). 3 h is comfortable even at 0 °C.
- The power wall only appears with medical-style direct sampling (~25 mW/ch) plus a big processor. That is why
  LiveScope needs 21 W, and why we use a narrowband I/Q front end (~6 mW/ch).
- External power: the clip-on Qi cap or the bracket gives unlimited runtime (P1).

### Resolution (what "great resolution" can mean here)

- **Across the fan:** set by channels (see table).
- **In range (depth):** ≈ 4.4 cm, set by the 32 kSPS ADC bandwidth. Fish and lures are clearly separable; mm-class
  "structure texture" is not. A faster ADC is a later option (more data, more power).
- **Thickness of the fan:** ~15° along the drag direction. Thinner is sharper but you see less water.

### Range ("great distance")

- **Cast distance** (how far from shore you can look): 50–80 m, limited by Wi-Fi from a float a few cm above the
  water (Deeper and Garmin claim 60–120 m) and by your rod. A shore-side Wi-Fi mast is a later accessory.
- **Down-looking fan:** target 20–30 m depth (sphere at 20 m, IMG-5). Small TX element, small battery and cold
  water limit it. Measured at G1.
- **Deep beam (vendace):** a 200 kHz single beam to 50–100 m. It is a flasher-style view, not a live fan: at 100 m
  even a 64-channel fan would be 2 m wide per beam.
- **Forward 60–150 m like LiveScope / XR:** not a goal and not realistic from a float (power, size, wave motion).

### Field of view and views

- A float naturally **looks down**. v1 shows ±20° (forms ±30°, keeps ±10° to cancel rocking).
- **Shallow rivers are the weak spot:** the strip you see is 2 × depth × tan 20°, so 1.5 m wide at 2 m depth and
  3.6 m at 5 m. In very shallow water a down-looking fan sees a narrow strip. You can widen it to ±45° but lose
  sharpness (same channels), or add a **forward-down tilted fan** (LiveScope "Forward" style, looking along the
  line) as a later variant. Two arrays double the channels.
- **Perspective (top-down plan view)** needs a horizontal fan just under the surface. It is not practical from a
  rocking float.
- In the boat/pole bracket the same puck can be turned to a forward fan, with the same 40–60° width and sharpness.

### Motion

The puck bobs, rolls and yaws far more than a transducer on a trolling-motor shaft. The IMU re-steers beams every
ping (±10° reserved), but big waves or a spinning puck in current will smear images. The keel and eyelet design,
plus tow tests, decide this (R-TOW-1).

### Wireless link

- Raw I/Q: 7 Mbit/s for 16 ch, 13 for 32, 27 for 64 (at 20 m range, 15 fps). Above ~8 Mbit/s the puck beamforms
  and sends images instead (more power, more puck electronics).
- Expect occasional dropouts at long cast distances. The app shows link quality and degrades the frame rate
  before freezing.

### Display

Phone works, but **an 8–11″ Android tablet is much better** for live sonar (dealers advise ≥ 10″ for boat units).
Sunlight readability depends on the device. No dedicated display is needed.

### Position (ADR-0012)

GPS comes from the phone. On a boat or on ice that is fine. **From shore, maps and fish pins record your position,
not the puck's**, so shore mapping waits for the optional puck GNSS (footprint reserved).

### Money

The €1,000 covers tools plus a 16-channel prototype path. 32 channels is a modest add-on. 64 channels roughly
doubles the electronics and array cost and needs the on-puck FPGA. Treat it as a later, separate decision.

## 4. What you keep (not sacrificed)

- **Live** imaging at 15–20 fps: fish moving, your lure or jig in the fan, fish reacting.
- **Where** a fish is across the fan, which no castable does today.
- Castable, sealed, floating, hours of battery, phone/tablet display, recordings you can replay.
- Deep vendace mode under ice; boat/pole/ice mounting with the same puck.

## 5. What must be sacrificed (against the golden expectation)

| Golden expectation | Castable reality | Why |
| --- | --- | --- |
| LiveScope sharpness (≈ 0.7°) | 4.8° (v1) → 2.4° (32) → 1.2° (64 max) | array length is capped by the puck; channels by area/cost/data |
| 135° fan | 40–60° fan | a wide fan needs a smaller pitch, so more channels for the same sharpness |
| Forward / Down / Perspective modes | Down (v1); forward in a bracket; forward-tilted puck later; no Perspective | a float looks down and rocks |
| 60–150 m forward range | 20–30 m down (fan), 100 m down (single deep beam), 50–80 m cast distance | battery, TX size, absorption, Wi-Fi |
| mm-class range detail with wideband CHIRP | ≈ 4.4 cm | narrowband front end chosen for power |
| Wired, never drops | Wi-Fi, can drop at long range | castable |
| Shore mapping | not in v1 (no puck GNSS) | your choice to use phone GPS |

## 6. What can be added later (upgrade path)

| Upgrade | Gains | Costs |
| --- | --- | --- |
| 32 channels on the same outline | 2× sharper (2.4°) | +1 board, +~0.75 W, on-puck beamforming or compression |
| On-puck beamforming (ECP5-class FPGA) | enables 32–64 ch over Wi-Fi; more robust at range | +0.6 W, more complex gateware |
| 64 channels at ~900 kHz | 1.2° (near LiveScope XR); castable ceiling | 4 boards, ≈ 150 g, ≈ €500–800 more (est.) |
| Faster ADCs / wideband CHIRP | 1–2 cm range detail | more data and power |
| Forward-tilted fan (variant or second array) | look along the line in shallow rivers | 2× channels for down + forward |
| Puck GNSS | shore mapping and fish pins | ~30 mW, ~10 g |
| Shore Wi-Fi mast / repeater | longer cast range, stabler link | an extra gadget on the bank |
| Fish/lure tracking, strike events, size ranges | analytics | phone software only |
| **Pro head** (64–128 ch, ~1 MHz, external power) on a boat/pole | true LiveScope-class sharpness and 135° | not castable; separate budget |

## 7. Impossible (without a breakthrough)

- **LiveScope Plus sharpness and 135° in a castable on battery for hours.** The ~100 mm aperture, 128 channels
  and ~10 W mean ≈ 440 g, roughly a 10 cm puck that runs hot in air.
- **Long-range forward viewing (60 m+) from a floating puck.**
- **Mapping the puck's exact position without a GNSS in the puck.**

## 8. Wading / stake head looking across the river (owner idea, 2026-11-15)

> Update (ADR-0016): the sector is now **90°** and the head is modular 32 → 128 ch (`docs/modular-design.md`).

Idea: wade into ~1 m of water (or reach out from the bank on a pole), lower the head, and look **across** the river
with a horizontal 135° fan. That is Garmin's "Perspective" view. No casting.

### The Neris facts that matter

- Width about 90 m at Vilnius and about 100 m towards Jonava, up to 300–350 m at Paneriai. Mostly 0.75–2 m deep
  (the waterways authority quotes a 0.75 m average depth on the Kaunas–Vilnius route). Rapids are 0.8–1.3 m deep
  at 1.5–1.9 m/s, and the bed is stony with large boulders (upese.lt, vle.lt, LRT).
- In shallow water **the range is set by the depth, not by the sonar's power.** Absorption over 90 m at 500 kHz is
  only ~10 dB. The problem is that the beam's vertical spread reaches the bottom and the surface, and beyond that
  point their echoes bury the fish.

### Geometry (`tools/acoustics/array_budget.py`)

### Clear horizontal range (m) vs depth and vertical beam (head at mid-depth, level)

| depth m | 20° (LiveScope) | 10° | 5° | 3° | 2° |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1.0 | 3 | 6 | 11 | 19 | 29 |
| 1.5 | 4 | 9 | 17 | 29 | 43 |
| 2.0 | 6 | 11 | 23 | 38 | 57 |
| 3.0 | 9 | 17 | 34 | 57 | 86 |
| 4.0 | 11 | 23 | 46 | 76 | 115 |

### Element height for the vertical beam, and slab thickness it sees at 10 m

| vertical beam ° | height @500 kHz mm | height @800 kHz mm | height @1 MHz mm | slab @10 m cm |
| ---: | ---: | ---: | ---: | ---: |
| 20 | 8 | 5 | 4 | 353 |
| 10 | 15 | 9 | 8 | 175 |
| 5 | 30 | 19 | 15 | 87 |
| 3 | 50 | 31 | 25 | 52 |
| 2 | 75 | 47 | 38 | 35 |

### 135° fan (±67.5°): channels vs sharpness

| elements | f kHz | array length mm | θ-3dB ° | separation @10 m cm | separation @20 m cm |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | 500 | 25 | 6.1 | 107 | 213 |
| 16 | 800 | 15 | 6.1 | 107 | 213 |
| 32 | 500 | 49 | 3.1 | 53 | 107 |
| 32 | 800 | 31 | 3.1 | 53 | 107 |
| 64 | 500 | 98 | 1.5 | 27 | 53 |
| 64 | 800 | 62 | 1.5 | 27 | 53 |
| 128 | 500 | 197 | 0.8 | 13 | 27 |
| 128 | 800 | 123 | 0.8 | 13 | 27 |

Readings:

- The model reproduces the LiveScope anglers' rule (clear view ≈ 2.5–3 × depth with its 20° beam; reports of
  12–15 m in ~1.2 m of water). Our numbers therefore sit in the right place.
- **A thin vertical beam is the lever.** At 2–3° the clear range in 1.5 m of water grows from ~4 m (LiveScope) to
  ~30–40 m. In a 3–4 m pool it could approach the far bank (60–115 m upper bound). A pole/stake head can carry
  the 30–50 mm tall elements this needs; a castable puck cannot.
- **Price of a thin beam:** close in, it only sees a slab (52 cm thick at 10 m for 3°). Fish holding on the bottom
  (barbel) or at the surface (asp) can sit outside it nearby. You tilt the head to choose the layer: slightly down
  for barbel and salmon lies, level for asp. The head must be **levelled to about ±0.5°**: a stake/monopod in the
  river bed plus an IMU "spirit level" in the app, not a hand-held pole.
- **"Almost the other side" (90 m) in 1–2 m of water: no.** Expect roughly 15–40 m in 1.5–2 m of water with a
  2–3° beam, and more in deeper runs and pools. Stones, waves and slope will cut this. G1/G2 measure it.
- White water (rapids, riffles) is full of bubbles that block sound. Look from the calm water beside or below them.

### 135° and sharpness

Each element buys roughly one beam of picture, so **wide and sharp at the same time means many channels**:
16 → 6.1° (1.1 m at 10 m), 32 → 3.1°, 64 → 1.5° (27 cm at 10 m, 53 cm at 20 m), 128 → 0.8°. Salmon (60–100 cm),
asp (40–70 cm) and barbel (30–60 cm) show as separate, moving targets at 20 m from 64 channels. Recognising shapes
LiveScope-style at 20 m needs about 128.

### What changes compared with the castable

| | Castable Float | Wading / stake head |
| --- | --- | --- |
| View | down-looking strip under the puck | 135° plan view across and along the river, 10–40 m |
| Size/weight limit | ≤ 80 mm, ≤ 150 g | free: 100–200 mm array, ~0.5–1 kg head on a stake |
| Vertical beam | ~15° (small puck) | 2–3° (tall elements), the key to shallow-water range |
| Channels | 16–32 (64 max) | 64–128 realistic |
| Power | ≈ 1 W internal | 2–6 W from a bought 12.8 V LiFePO4 battery (ADR-0042), for hours |
| Link | Wi-Fi from the float (bottleneck) | short cable to a bank/belt unit; beamforming there; Wi-Fi to the tablet over 1–2 m |
| Where | anywhere you can cast | around where you stand, but you can fish while watching it |
| Risks | towing, Wi-Fi | levelling, wading safety in current (0.6–1.9 m/s), bubbles |

The same `dsp/`, app and 16-channel tile boards serve both. Only the array, the housing and the link differ.

### Cost reality

Superseded by the price research in `docs/modular-design.md` (90°, 32-ch modules, v2): 32 ch ≈ €1,005–1,615
incl. instruments, 64 ch ≈ €1,290–2,195, 128 ch ≈ €1,860–3,505 (est.).

### Legal note

The Lithuanian amateur-fishing rules list banned methods (electricity, explosives, firearms, diving gear, snagging
and others) and Neris salmon seasons/sections. No ban on echosounders was found in the summaries checked
(aad.lrv.lt, e-tar.lt). Confirm with the Aplinkos apsaugos departamentas before using it on salmon.

## 9. Decisions

- **Decided 2026-11-15:** the wading/stake head is the primary product and the boat uses the same head (ADR-0013).
  The castable Float is secondary.
- Open: channel target after the 32-ch MVP (Q-15), bank unit SBC vs direct tablet (Q-16), Float cast weight (Q-4).
