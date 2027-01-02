# Wiring the ceramics and keeping water out, 2027-01-02

Status: **calculated, simulated and drawn. Nothing was soldered, printed or put in water** (ADR-0005). Asked by the owner: how are the ceramics connected to the boards, and what keeps the head tight?
Drawing: [`mechanical/fixed_head/joints.html`](../../mechanical/fixed_head/joints.html). It replaces the case details of [the crosstalk review](crosstalk-and-case-2027-01-02.md).

## Faults found in this morning's case, now corrected

- Nothing stood behind the epoxy fronts: only the silicone ring held them against the river. Now a ledge in the case carries them.
- The groove was too small for a 3 mm seal. Now there is a flat gasket and no groove.
- A printed lid does not fit a 256 mm printer and bends. Now it is a 4 mm aluminium sheet.
- Strips 23 mm tall do not come twice out of a 45 mm plate. They are now 22 mm; the loss is about 0.2 dB (calculated, simulations not repeated).

## Wiring

Each ceramic has silver on both large faces. The front silver is ground, the back silver is the signal.

1. Saw every plate into two bars of 45 x 22 mm, and cut a piece of eight receivers (30.4 mm) from each bar. Eight bars give the eight receiver pieces; their ends give the eight sender strips.
2. Solder a strip of thin copper foil along the top 1.5 mm of the front silver. Let it stick out at the top. Keep solder flatter than 0.2 mm.
3. Glue the piece, front down, onto the epoxy front.
4. Saw the gaps and the middle cuts from behind. **Stop 0.1 to 0.3 mm before the front silver.** The silver and foil then stay whole and ground all strips at once.
5. Lay one thin wire (0.2 mm) across the two halves of each receiver, near the lower end, and solder both.
6. Solder the eight wires into J1 of the receiver board, signal holes, and two wires from the foil into J1's ground holes. One piece belongs to one board, so grounds of different boards do not meet at the ceramics.
7. Check every receiver with a capacitance meter: two halves together, no short.

The sender has the same build: its eight strips stand on a curved front, foil to one wire of tx1 J3, all backs to the other. It carries 72 V, so cover its solder joints with epoxy.

**Soldering:** solder with 2 % silver, at most 2 seconds per joint, clean the silver with an eraser first ([APC](https://www.americanpiezo.com/blog/how-to-solder-to-piezo-components/): tip at 325 C for Sn62Pb36Ag2, 230 C for bismuth solder).
Long heat dissolves the silver and weakens the ceramic. Never put ceramics on the heating table: it heats them for minutes.

**How deep to saw** (simulated, 386 to 434 kHz, `sim/head/build_study.py web`):

| Ceramic left at the front | Leak into the next receiver | Loss at 18 degrees |
|---|---|---|
| none | -20 to -27 dB | 1 to 3 dB |
| 0.3 mm | -18 to -22 dB | 0 to 2 dB |
| 0.6 mm | -16 to -24 dB | up to 5 dB |
| 1 mm | -9 to -29 dB | up to 12 dB |

If the saw goes through, that is harmless for the sound. Join the cut foil again with a wire along its top edge.

## Water

| Place | Barrier |
|---|---|
| Fronts | 1.45 mm epoxy plates, 3 mm larger than the window on every side, on a 1 mm silicone bed on a ledge. The river presses them on. |
| Lid | 4 mm aluminium on a 3 mm soft silicone gasket, 6 mm wide. 2.4 mm stops under 18 screws prevent over-tightening. The screws are outside the gasket. |
| Cables | two glands for round cables. Water can also creep inside a cut cable, so seal the wire ends inside the head with resin. |
| Case | at least four outlines, then two thin coats of epoxy inside. Plain filament prints leak between layers ([Formlabs](https://formlabs.com/white-papers/3d-printing-watertight-enclosures-and-pressure-testing-results/)); epoxy inside held best in [a test at 1 bar](https://hackaday.com/2026/05/30/testing-various-ways-to-waterproof-fdm-printed-parts/). |
| Gasket face | coat with epoxy, then sand flat on a glass plate |
| Leftover damp | a bag of drying beads and a paper strip that changes colour |

Calculated at 1 m and 3 m of water (`mechanical/fixed_head/pressure.py`):

| Part | 1 m | 3 m |
|---|---|---|
| Force on the receiver front | 58 N | 173 N |
| Stress in the epoxy lip, about 30 MPa allowed | 0.8 MPa | 2.5 MPa |
| Lid bends | at most 0.1 mm | at most 0.2 mm |
| Floor bends | 0.3 to 1.2 mm | 0.9 to 3.5 mm |

So the head suits the planned 1 m. **Do not go below 2 m with this case.** Cooling from 25 to 5 degrees sucks the lid on with 7 kPa; that helps the gasket.

Sender sound into the receivers through the new ledge: -44 dB at worst in the band, 3 dB more than with the ring. Fine.

## Leak test, in this order

1. **Empty case with lid, fronts and glands, no electronics.** Connect a hand vacuum pump to the test port. Pull 20 kPa below outside air, the same as 2 m of water.
   Wait 15 minutes. It may lose 1 kPa. (Blue Robotics allow [0.5 inHg, 1.7 kPa, in 10 to 15 minutes](https://bluerobotics.com/?p=112629) at a stronger vacuum.)
2. If it loses more, pump in 5 kPa instead and brush on soapy water. Bubbles show the place. Do not use more: pressure from inside pushes the fronts off.
3. Hold the empty case under water for 24 hours, weighed down, with dry kitchen paper inside.
4. Fit the electronics, repeat step 1, and close the port with its screw and washer.
5. Repeat step 1 before each trip: it takes 15 minutes.

## Open points

- Nobody has sawn these strips yet. The first plate should practise the foil, the saw depth and the wires, and give the frequency.
- The case stands on its back, turned diagonally, in a 256 mm printer with 3 mm to spare (calculated). On a smaller printer it needs two halves.
- All four plates are now needed, because each gives two pieces. A fifth plate as a spare costs about EUR 25 (est.).
- Silicone that smells of vinegar attacks copper. Use a neutral one.
- Lid, gasket, hand pump and epoxy cost about EUR 50 together (est.), of which about EUR 25 was not in the plan.
