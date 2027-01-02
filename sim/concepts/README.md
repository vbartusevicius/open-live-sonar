# Concept study: which sonar finds a resting salmon in a stony river

Monte Carlo comparison of bought and custom sonars in random rivers. **Nothing here is measured in water** (ADR-0005).
Results and decision: `product/reviews/concept-study-2027-01-01.md`.

```bash
pip install numpy scipy                 # g++ is also needed
cd sim/concepts
python3 check_physics.py                # 11 checks against textbook values, about 20 s
python3 run_study.py mini               # parts: boats, mini, ministress, control, livescope, custom, customlive, tall, stress,
                                        # water, waterrival, far, farnear, farmove, faruneven,
                                        # cut, final, minimal, scatterfar, gauge, mount, mount2, watch,
                                        # fixed*, compact*, power, readypole, readyfloat, scatterpole,
                                        # scrap, scrapfixed
python3 report.py                       # detection tables; an interrupted part resumes where it stopped
python3 literature.py /tmp/papers.json  # paper records from OpenAlex
```

| File | Content |
| --- | --- |
| `engine.cpp`, `engine.py` | point-scatterer echoes, aperture patterns, delay-and-sum pictures, line of sight, sound shadows |
| `scene.py` | random river bed (stones, boulders, dunes) and a fish with published echo strength |
| `designs.py` | the sonars; values marked `est.` are assumptions |
| `water.py` | swirls that shift travel times, drifting particles and bubbles that echo |
| `far.py` | fish at 5 to 50 m, with a score for fish that swim past |
| `pole.py` | bend, twist and humming of a 2 cm pole laid down the bank |
| `cheap_rx.py` | one receiver made of a switch and an audio converter, against a perfect one |
| `rig.py` | the small river test: one bought transducer, fish against bare line |
| `trial.py` | one river, one fish, pictures with and without the fish, and the detection scores |
| `run_study.py`, `report.py` | the study and its tables |

## How a salmon counts as found

Every picture is made twice, with and without the fish, over the same bed. The pictures without fish set the threshold:
one false mark per 50 m2 of river bed. The salmon is found if its own place scores above that threshold. Two scores matter:

- **motion** (pole): change between four pictures against its surroundings. The fish sways 2 cm and beats its tail 6 cm;
  the phase step between pictures equals 0.5 s at 0.6 tail beats per second, the rate measured for salmon.
- **gap** (looking down): an echo with quiet water between it and the bed.

The pole head shakes by 0.15 degrees, the surface reflects 35 % of the sound pressure with random phase.

- **flicker** (`far.py`): change divided by the flicker expected of a still stone of that brightness.
- **track** (`far.py`): each picture minus the still part, summed along every straight swim path.

## The sound's path

1. The sonar sends a short pulse with the beam pattern of its own aperture.
2. The pulse spreads, is absorbed, and crosses swirls. Swirls are random fields with the -5/3 turbulence spectrum, an
   integral scale of 0.75 depths, and they drift with the current between pictures. Temperature differences (0.01 C rms,
   assumed) shift the travel time both ways; the flow part (0.10 m/s rms) nearly cancels on the way back.
3. Stones, fish and drifting particles echo. Stones and the fish cast shadows. One bounce off the surface is added on
   either leg with a random phase.
4. Each receiver gets its own arrival time, phase and noise. The picture is formed without knowing about the swirls.

The runs before `water` and `far` have no swirls and no particles in the pole pictures.
Water types (`run_study.py`, `WATER`): calm -60 dB per m3, silty -50, bubbly -40, weir -30; swirls 0.25 m/s and 0.05 C.
Particle echo strength and temperature differences are assumptions, not Neris data. Bubble absorption is left out.
`far` simulates only a patch around the fish, assumes 2 m depth all the way, and adds 18 dB for a long coded pulse.

## Known limits

`far.py` runs from before the bank study assume the picture software knows the shaken angle exactly (`known=True`).
With `known=2` it measures the turn from the bed's echoes, as `fixed*`, `compact*` and `ready*` do. `known=0` leaves the shake in.

Weeds, white water, bait fish, electrical noise, head strumming and the vendor's own picture processing are not modelled.
Fish that flee from a boat are not modelled either, so the boat figures are upper limits. The scattered-pad layouts come
from a short optimisation and could be better. The detection scores are simple; a trained detector may do better for all.
