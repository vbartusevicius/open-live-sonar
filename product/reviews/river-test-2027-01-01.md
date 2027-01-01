# River test plan, 2027-01-01: check the river before paying for the big sonar

Status: **waiting for the owner.** Nothing was ordered and nothing was measured in water (ADR-0005). It replaces the
one-transmitter, 4-receiver test named in [the concept study](concept-study-2027-01-01.md).

## In short

**Nobody enters the river:** everything is done from the bank. Two steps, so that most of the money waits for the first answer. **Step A** logs water temperature for about EUR 105.
**Step B** listens to a dead fish with one bought side-scan transducer for about EUR 520. Both: about EUR 625.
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

If only the water within 6 m of the bank is uneven, the sonar stands more: 80 % found at 0.05 C there and 50 % at 0.10 C.

**Is 0.03 C realistic?** The owner doubts it (2027-01-01). My estimate, not a measurement: wind taking 300 to 600 W/m2 from the surface leaves
swirls that differ by 0.002 to 0.014 C, because the current mixes the depth quickly. Sun on a shallow edge can give 0.03 to 0.06 C near the
bank. Side streams and springs can exceed 0.05 C anywhere. So mid-river should pass and the bank may not.

The fast part of the temperature change was an assumption in the concept study (0.01 C rms). No Neris figure was found.
The sound takes the same detour out and back in warm water, while the push of the current nearly cancels.

## Results that decide

| Test | Build the 18-receiver head | Stop |
|---|---|---|
| A1. Temperature wobble mid-river, rms, slower changes than 30 s removed, worst log | 0.03 C or less | 0.05 C or more |
| A2. The same within 6 m of the bank | 0.05 C or less | 0.10 C or more |
| B1. Ping-pong ball at 25 m in the river | found at once | not found after a check of the wiring in a lake |
| B2. Loudness of a 25 cm dead fish, side-on, against the ball | not more than 3 dB quieter | 9 dB quieter or worse |
| B3. 20 blind tries at 25 m: 10 with fish, 10 with bare line | 15 or more right | 12 or fewer right |

**Build only if all five pass. Any one stop result ends the 50 m design.** Between the two columns: fix the stand or move
to a calmer spot, repeat once, and count a second in-between result as a stop.

- B3: the simulated rig, held steady from the bank, gets about 17 of 20 right. Guessing gets 15 or more in 2 % of tests.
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
- One day is one river state. Water near the bank may swirl more than mid-river; the simulation uses the same swirls everywhere.

## Parts, prices read on 2027-01-01

| Step | Part | Price with VAT, EUR | Source |
|---|---|---|---|
| A | Arduino Uno R3, genuine (used again in B) | 29.50 | [Anodas.lt, listed by kaina24](https://www.kaina24.lt/s/arduino-r3/) |
| A | Thermistor TE GA10K3MCD1, 0.2 s in liquid | 15 (GBP 13.03) | [DigiKey](https://www.digikey.co.uk/en/products/detail/te-connectivity-measurement-specialties/GA10K3MCD1/5277239) |
| A | 16-bit converter ADS1115, Adafruit 1085 | 16.49 | [DigiKey](https://www.digikey.at/product-detail/en/adafruit-industries-llc/1085/1528-1461-ND/5761229) |
| A | Telescopic handle, 4 to 5 m (or your landing net handle) | 20 (est.) | fishing shop |
| A | 220 kOhm resistor, 30 m thin cable, heat-shrink, small box | 24 (est.) | any electronics shop |
| | **Step A** | **about 105** | plus DigiKey shipping, not checked |
| B | Lowrance TripleShot transducer, 455 kHz side scan, 6 m cable | 208.89 | [Echolotzentrum](https://www.echolotzentrum.de/shop/lowrance-tripleshot-heckgeber/); 217.00 at [Technik für Angler](https://www.technik-fuer-angler.de/Lowrance-TripleShot-Transducer) |
| B | Open Echo TUSS4470 shield v3.2 | 89 (USD 78 + 21 % VAT) | [Elecrow](https://www.elecrow.com/open-echo-tuss4470-development-shield.html), **out of stock** |
| B | Aluminium ladder, 14 rungs, 3.78 m (or borrow one) | 99 | [Hervin, listed by kainos.lt](https://www.kainos.lt/paieska/aliuminio-kopecios-atremiamos-kaina); 4.85 m Krause 144.43 at [kaina24](https://www.kaina24.lt/s/kopecios-aliuminines/?page=4) |
| B | Ropes, pegs, sandbag, 150 g leads, rings, clips | 30 (est.) | hardware and fishing shops |
| B | Clamp, box, cable glands, solder, 30 m measuring line | 35 (est.) | hardware shop |
| B | Ping-pong balls, thin nylon line, 3 dead fish of 25 cm | 15 (est.) | |
| B | Shipping of three parcels | 40 (est.) | |
| | **Step B** | **about 520** | |
| | **Both** | **about 625** | laptop not counted; no battery needed, USB power is enough |

USD at 0.944 EUR (2026-12-30). The shield is the risky item. Its maker also sells directly from Germany, and the board
files are public, so a board maker can build it. Get the shield before buying the transducer. The
[project's list](https://github.com/Neumi/open_echo) names this transducer as tested, at more than 20 m in water.
The transducer's wires are not documented; find the 455 kHz side pair with the shield's resonance finder. Its beam is
55 degrees tall ([reseller](https://cirspb.ru/en/equipment-and-service/sensors-echo/tripleshot_skimmer_transducer/));
1 degree wide is an assumption. Cutting the plug ends the right to return it.

## Nobody enters the river

The first version of this plan put a stand in 2 m of water and a probe "upstream of your legs". **That was wrong and unsafe.**
Everything below is done from the bank. Two people, life jackets, no ropes tied to a person, no work on ice or on a steep, icy
or undercut bank. Nobody wades after a stuck ladder or line: cut it loose.

The sonar does not need 2 m of water under it. It needs to hang about 0.3 to 0.4 m below the surface with a bed that falls away in
front. Alaska's salmon counters stand 2 m from the shore in about 1 m of water
([ADF&G 2024 season](https://www.adfg.alaska.gov/FedAidPDFs/FDS25-25.pdf)); those look 15 to 20 m, not 50 m.

### Ways to hold the sonar

Forces and shake are my calculations for 0.6 and 1.0 m/s, with 15 % gusts in the current (assumed). The simulation tolerates less than
0.1 degrees of sideways shake at 48 m if the software does not know the angle.

| Way | Push of the current | Sideways shake | Verdict |
|---|---|---|---|
| **Ladder from the bank, foot on the bed, rope upstream** | 40 / 135 N at most | below 0.02 degrees if the foot does not slip | **Use this.** EUR 99 to 144, or borrow one |
| Single 50 mm pole, 5 m, foot on the bed | 16 / 45 N | 0.015 / 0.04 degrees, but it hums near 1 m/s | Second choice |
| Same pole as a free arm, no foot | 16 / 45 N | 0.15 / 0.42 degrees, and it swings | No |
| Weighted frame on ropes | 32 / 90 N | small once down | No: needs 20 to 40 kg, cannot be aimed from the bank |
| Jetty | small | depends on the jetty | Good if a fixed one exists; ask the owner. A floating one moves too much |
| Road bridge | long free rope or pole | whole degrees | Only for the temperature probe |
| Moored float | small | whole degrees | No |

**Permission.** In the strip beside the water the rules ban installing equipment and changing the ground, and cars must stay 25 m from the
shoreline outside roads and car parks
([Environmental Protection Agency](https://aaa.lrv.lt/lt/veiklos-sritys/vanduo/specialiosios-zemes-naudojimo-salygos/pavirsinio-vandens-telkinio-pakrantes-apsaugos-juostos-ir-zonos/)).
I found no rule on a ladder laid down for a day and taken away, so ask the agency in writing. Tie to a tree or a screw-in peg and dig nothing.

### Choosing the spot

- Firm, low bank. 1 m of water within 3 m of the edge, then a bed that keeps falling to 1.5 to 2 m.
- Near-bank current below 0.6 m/s: a stick takes more than 8 s to drift 5 m. No rapids, no weeds, no ice.
- Find the depth from the bank with a marked pole, and farther out with a cast float and sliding lead.
- Not every fishing spot has such a bank. Where the bed is shallow for 10 m, this sonar cannot be used from the bank.

## Step A, from the bank

1. Wire 5 V, 220 kOhm, thermistor, ground. Read across the thermistor 20 times a second at the 1.024 V range. The large resistor
   keeps the thermistor from heating itself. Seal all but the tip.
2. Log 10 minutes in a still bucket of river water. The wobble must be under 0.005 C, or the reading is noise.
3. Tape the probe to the end of a 4 to 5 m telescopic handle. Rest the handle on the bank with the tip at half depth, upstream of
   anything in the water. Log 10 minutes at each of 3 fishing spots.
4. Mid-river log, needed for A1: lower the probe on a cord with a 2 kg weight from a footbridge, on the upstream side and away from piers.
   Without a bridge, cast it 20 m out on a 150 g lead, with a foam bead that lifts it off the bed.
5. **Do not do it now.** A January reading says little about the season you fish. Wait for an ice-free, calm day, and repeat on a sunny
   afternoon when the water is above 10 C. That second log decides. Below the mouth of a side stream is the worst case.

## Step B, from the bank

1. Shield: close the 600 kHz filter bridges. Set 455 kHz, 50 waves, 13 us samples, 5,200 samples (50 m), about 14 pings a
   second. Note the drive voltage; if it sags below 30 V, ping slower.
2. Rehearse everything at a lake, from a fixed jetty: find the ping-pong ball at 10 m, then 25 m.
3. On dry ground, clamp the transducer to a ladder rung, long side level, one side fan looking straight out. Choose the rung that will be 0.4 m
   under water. Put a phone in a waterproof pouch beside it to log its gyro.
4. Tie a rope to the ladder's outer end and lead it to a peg 5 m upstream. Slide the ladder out along the bed, foot first. Pull the rope
   tight and tie the top to a tree or peg. Slide a 5 kg sandbag down the ladder on a cord.
5. The phone must show less than 0.05 degrees of wobble within any 4 seconds. If not, tighten or move to slower water.
6. **Target.** Tie a small ring to a 150 g gripping lead and thread a long loop of thin line through it. From 10 m upstream, cast the lead to about
   25 m in front of the sonar and keep both ends of the loop. Pulling the loop runs a clip out to the ring and back. A 15 cm leader and
   a bit of foam hold the target just above the bed, with its side to the sonar because the current turns it.
7. Run the ping-pong ball out. Move the top of the ladder 5 cm at a time (about 0.7 degrees) until the ball is loudest, then tie it. Record 1 minute.
   Re-cast five times.
8. Swap the ball for the fish and record the same way.
9. Blind tries: draw 10 fish and 10 bare clips from a hat. The helper runs each one out while the operator looks away. Record 15 s before
   and 15 s after. Write all answers down before comparing. Keep the raw files.

Use dead fish bought or legally caught, and take them out again. Check that running a dead fish on a line is not counted as fishing with bait
at that place and date.

## The final sonar on the same ladder

The head clamps to the ladder 0.3 m under the surface. It then needs a motor that turns it as well as tilts it, because nobody can reach it: about
EUR 60 to 100 more (est.), against the EUR 110 stand already counted. The motion sensor becomes essential.

Simulated, off a bank that falls from 1 m to 2 m depth over 15 m, resting 25 cm fish, 10 rivers per figure:

| Case | Found |
|---|---|
| 48 m, 0.03 degrees of shake | 70 % |
| 48 m, 0.08 degrees | 90 % |
| 48 m, 0.15 degrees | **20 %** |
| 48 m, 0.45 degrees | **0 %** (salmon 0 % too) |
| 48 m, 0.15 and 0.45 degrees, angle known exactly | 60 and 80 % |
| 48 m, head 0.5 m instead of 0.3 m under the surface | 60 % |
| 48 m, river 1.6 m deep | 80 % |
| 48 m, salmon, 0.15 degrees | 90 % |
| 25 m, 0.03 / 0.15 degrees | 100 / 40 % |

**The 50 m view holds from the bank only if sideways shake stays below about 0.1 degrees, or is measured that well.** The concept study's
60 % at 0.15 degrees assumed a perfectly known angle; it did not say so. Without that, it is 20 %.

## Simulated evidence for step B

Rig: `sim/concepts/rig.py`, 25 cm fish, 15 cm above a stony bed, 12 s before and 12 s after. One rule for all rivers, set to
call 1 bare line in 10 a fish. The transducer is 0.4 m under the surface, off a bank that falls from 1 m to 2 m depth over 15 m.

| Case | Fish found | Bare line called fish |
|---|---|---|
| 25 m, calm, 0.03 degrees of shake | 75 % | 8 % |
| 25 m, calm, 0.15 degrees | 58 % | 0 % |
| 25 m, calm, 0.45 degrees | 42 % | 8 % |
| 25 m, strong swirls and bubbles, 0.15 degrees | 58 % | 25 % |
| 15 m, calm, 0.15 degrees | 100 % | 8 % |

Each row is 12 rivers, so each figure is uncertain by 10 to 15 points. In the first version, in open water 1 m up, the same rig found
91 %. The sent power (2 W) and receiver noise are estimates.
