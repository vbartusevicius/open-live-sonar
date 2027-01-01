# River test plan, 2027-01-01: check the river before paying for the big sonar

Status: **waiting for the owner.** Nothing was ordered and nothing was measured in water (ADR-0005). It replaces the
one-transmitter, 4-receiver test named in [the concept study](concept-study-2027-01-01.md).

## In short

Two steps, so that most of the money waits for the first answer. **Step A** logs water temperature for about EUR 75.
**Step B** listens to a dead fish with one bought side-scan transducer for about EUR 445. Both: about EUR 520.
The big sonar is the 18-receiver head of the concept study, EUR 1,100 to 1,700 (est.).

## Why temperature comes first

Simulated, 18-receiver head, resting fish at 48 m, 10 rivers per figure:

| Water | 25 cm fish found |
|---|---|
| Calm: swirls 0.10 m/s, wobble 0.01 C | 70 % |
| Strong swirls only: 0.25 m/s, 0.01 C | 80 % |
| In between: 0.17 m/s, 0.03 C | 60 % |
| Temperature only: 0.10 m/s, **0.05 C** | **10 %** |
| Strong swirls and 0.05 C | 30 % |

So water speed hardly matters and a 0.05 C wobble ruins it. At 0.05 C it still found 50 % of resting salmon at 48 m and
60 % of 25 cm fish at 25 m.

The fast part of the temperature change was an assumption in the concept study (0.01 C rms). No Neris figure was found.
The sound takes the same detour out and back in warm water, while the push of the current nearly cancels.

## Results that decide

| Test | Build the 18-receiver head | Stop |
|---|---|---|
| A. Temperature wobble, rms, slower changes than 30 s removed, worst of all logs | 0.03 C or less | 0.05 C or more |
| B1. Ping-pong ball at 25 m in the river | found at once | not found after a check of the wiring in a lake |
| B2. Loudness of a 25 cm dead fish, side-on, against the ball | not more than 3 dB quieter | 9 dB quieter or worse |
| B3. 20 blind tries at 25 m: 10 with fish, 10 with bare line | 15 or more right | 12 or fewer right |

**Build only if all four pass. Any one stop result ends the 50 m design.** Between the two columns: fix the stand or move
to a calmer spot, repeat once, and count a second in-between result as a stop.

- B3: the simulated rig gets about 18 of 20 right in water without many bubbles, 14 with them. Guessing gets 15 or more in 2 % of tests.
- B2: the left column is 6 dB worse than simulated, which the big sonar stood in simulation (70 % with a bed 6 dB louder). The
  right column is my judgement.
- The ball should echo at -40 dB (a fully reflecting 40 mm sphere, theory), the fish at about -37 dB on average (Lilja 2000, side-on).
- A stop in A leaves the ready-made sonar for about 10 m, which swirls hardly trouble in simulation.

## What the test cannot show

- It does not prove the 18-receiver electronics, its software, or a live fish at 48 m. At 48 m this rig is half blind.
- Stone flicker measured with this rig does not separate calm from swirling water (36 to 37 % in both), because the
  surface and noise add flicker of their own. That is why temperature is measured directly.
- A second transducer, turned on its side for a flat beam, was simulated. It did not find clearly more fish, so its
  EUR 209 is left out.
- One day is one river state. Repeat step A on a sunny afternoon, when temperature differences should be largest.

## Parts, prices read on 2027-01-01

| Step | Part | Price with VAT, EUR | Source |
|---|---|---|---|
| A | Arduino Uno R3, genuine (used again in B) | 29.50 | [Anodas.lt, listed by kaina24](https://www.kaina24.lt/s/arduino-r3/) |
| A | Thermistor TE GA10K3MCD1, 0.2 s in liquid | 15 (GBP 13.03) | [DigiKey](https://www.digikey.co.uk/en/products/detail/te-connectivity-measurement-specialties/GA10K3MCD1/5277239) |
| A | 16-bit converter ADS1115, Adafruit 1085 | 16.49 | [DigiKey](https://www.digikey.at/product-detail/en/adafruit-industries-llc/1085/1528-1461-ND/5761229) |
| A | 220 kOhm resistor, 5 m thin cable, heat-shrink, small box | 14 (est.) | any electronics shop |
| | **Step A** | **about 75** | plus DigiKey shipping, not checked |
| B | Lowrance TripleShot transducer, 455 kHz side scan, 6 m cable | 208.89 | [Echolotzentrum](https://www.echolotzentrum.de/shop/lowrance-tripleshot-heckgeber/); 217.00 at [Technik für Angler](https://www.technik-fuer-angler.de/Lowrance-TripleShot-Transducer) |
| B | Open Echo TUSS4470 shield v3.2 | 89 (USD 78 + 21 % VAT) | [Elecrow](https://www.elecrow.com/open-echo-tuss4470-development-shield.html), **out of stock** |
| B | Stand, Stageworx LST-310 Pro, 1.5 to 3.15 m | 55 | [Thomann](https://www.thomann.de/be/stairville_lst_310_pro_lighting_stand_b.htm) |
| B | Clamp, box, cable glands, solder, 20 m measuring line, weights | 35 (est.) | hardware shop |
| B | Ping-pong balls, thin nylon line, 3 dead fish of 25 cm | 15 (est.) | |
| B | Shipping of three parcels | 40 (est.) | |
| | **Step B** | **about 445** | |
| | **Both** | **about 520** | laptop not counted; no battery needed, USB power is enough |

USD at 0.944 EUR (2026-12-30). The shield is the risky item. Its maker also sells directly from Germany, and the board
files are public, so a board maker can build it. Get the shield before buying the transducer. The
[project's list](https://github.com/Neumi/open_echo) names this transducer as tested, at more than 20 m in water.
The transducer's wires are not documented; find the 455 kHz side pair with the shield's resonance finder. Its beam is
55 degrees tall ([reseller](https://cirspb.ru/en/equipment-and-service/sensors-echo/tripleshot_skimmer_transducer/));
1 degree wide is an assumption. Cutting the plug ends the right to return it.

## Step A, two outings

1. Wire 5 V, 220 kOhm, thermistor, ground. Read across the thermistor 20 times a second at the 1.024 V range. The large resistor
   keeps the thermistor from heating itself. Seal all but the tip.
2. Log 10 minutes in a still bucket of river water. The wobble must be under 0.005 C, or the reading is noise.
3. In the river, hold the tip at half depth, upstream of your legs and the pole. Log 10 minutes at each of 3 fishing spots.
4. Repeat on a sunny afternoon and below the mouth of a side stream.

## Step B, one day, two people

1. Shield: close the 600 kHz filter bridges. Set 455 kHz, 50 waves, 13 us samples, 5,200 samples (50 m), about 14 pings a
   second. Note the drive voltage; if it sags below 30 V, ping slower.
2. Lake or quiet bay first: find the ping-pong ball at 10 m, then 25 m.
3. River: an even bed 1.5 to 2 m deep, no white water. Weigh the stand down with stones. Put the transducer at half
   depth, long side level, one side fan looking across the river. It must not sway.
4. Hang the ball 15 cm above the bed at 25 m, upstream of a weight. Record 1 minute. Move it 1 m, five times.
5. Swap the ball for the fish, side-on to the sonar. Record the same way.
6. Blind tries: draw the order of 10 fish and 10 bare lines from a hat. The helper sets each one while the operator looks
   away. Record 15 s before and 15 s after. The operator, or the scoring program, says fish or no fish.
7. Write all answers down before comparing. Keep the raw files in the project.

Use dead fish bought or legally caught, and take them out again.

## Simulated evidence

Rig: `sim/concepts/rig.py`, 25 cm fish, 15 cm above a stony bed, 12 s before and 12 s after. One rule for all rivers, set to
call 1 bare line in 10 a fish.

| Case | Fish found | Bare line called fish |
|---|---|---|
| 25 m, calm | 91 % | 0 % |
| 25 m, strong swirls and 0.05 C | 90 % | 0 % |
| 25 m, the same with bubbles | 90 % | 50 % |
| 25 m, calm, 8 dB less signal | 91 % | 9 % |
| 25 m, calm, bed 6 dB louder | 70 % | 0 % |
| 10 m, calm | 91 % | 0 % |
| 48 m, calm | 60 % | 10 % |
| 25 m, calm, two crossed transducers | 91 % | 9 % |

Each row is about 10 rivers, so each figure is uncertain by 10 to 15 points. The rig's sent power (2 W) and receiver noise are
estimates; the fourth row shows 8 dB less signal.
