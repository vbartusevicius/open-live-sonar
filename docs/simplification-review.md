# Simplification review: manufacturing and cost pains, with researched fixes

Written 2026-11-15 after the owner asked for proactive "find it yourself" solutions. Every row names the pain, the
fix, and the evidence. Prices were checked online on 2026-11-15; savings are estimates. Decision: ADR-0024.

## 1. Summary

| # | Pain | Fix | Effect (est.) |
| --- | --- | --- | --- |
| 1 | Custom diced PZT plate: vendor MOQs, unknown price | buy **catalogue PZT plates** and send them to a **dicing job shop that also backfills sonar arrays** (Loadpoint UK; xtalab FR) | no MOQ; pitch accuracy ±20 µm; a filled 2-2 plate from standard parts |
| 2 | Housing, seals and cable entry are custom CNC with sealing risk | **Blue Robotics watertight enclosure** (radial double O-ring flange caps, machinable blank caps) + **WetLink penetrators** for ≤ 64 ch | proven 100+ m seal off the shelf; penetrator $13–17 instead of a potted cable |
| 3 | Clamp with ±0.5° levelling is a precision mechanism to design | a **photography 3-way geared head** (0.1° micro-adjust, bubble levels, Arca plate) on the stake | bought, not designed: $160–190 (K&F GD-3W PRO, Benro GD3WH ≈ $175) |
| 4 | OPA2836 is ≈ 40 % of the electronics cost (2 per channel) | **one LNA stage + passive C0G band-pass** (the ADC PGA adds gain after the mixer) | −16 OPA2836 per module: ≈ −€55; module ≈ €220 first / €165 extra |
| 5 | Channel gain/phase calibration needs a tank after every change and drifts with temperature | **built-in calibration injection**: the FPGA sends a coherent tone through a 1 pF C0G into every LNA input (the phased-array-radar technique) | electronics calibrated automatically at every boot and on temperature change; the tank is needed once per array, for the elements only |
| 6 | Writing an FFT beamformer in HDL from scratch | **ZipCPU `dblclockfft`**: an open-source generator of pipelined Verilog FFT cores, used with the open ECP5 flow (Yosys + nextpnr + Trellis) | gateware effort drops to the Fresnel weights, corner-turn and framing |
| 7 | Transmit transformer: off-the-shelf ultrasonic transformers (TDK B78302, EP6) are specified ≤ 300 kHz | at 512 kHz use **option B (boost + 3-level pulser IC)** as the default; transformer only as a custom part | no custom magnetics in the MVP |
| 8 | Reference transducer for tank tests (hydrophones are expensive) | a **used 0.5–1 MHz immersion transducer** (Olympus/Panametrics V301-class, ≈ $225–270 on eBay) as reference projector/receiver | relative calibration and source-level checks without a calibrated hydrophone |
| 9 | Used NDT phased-array probes as a shortcut array? | checked: used probes are mostly 2–10 MHz, £400 (damaged) to £2,750, rarely ≤ 1 MHz | **not worth it**: wrong frequency, expensive |

## 2. Details and evidence

### 2.1 Array plate from a dicing job shop (pain 1)

- **Loadpoint (UK)** runs a dicing service "for research, small batches and testing". It dices "PZT arrays –
  sonar, ultrasound", cuts 0.010–55 mm deep, holds ±20 µm, and offers **"resin potting / backfilling for sonar
  arrays"** (loadpoint.co.uk; Polish distributor PROKON lists the same service).
- **xtalab (FR)** dices piezoelectric ceramics and composites up to 5 mm thick, with 40–400 µm cut lines, in about 4
  days after feasibility.
- Flow: buy standard 4.3 mm PZT-4/5A plates (Steminc, CeramTec, CTS: catalogue or MOQ-free sizes) → send them with
  our cut drawing (32 columns × 3 rows, 0.23 mm kerf, full depth on a carrier film) → the shop dices and backfills
  with soft epoxy → we receive a filled 2-2 plate. The electrode split is created by the cuts themselves (the
  continuous back electrode is cut into 96 pads; the front electrode is left intact by stopping ≈ 50 µm short, or
  restored with a sputtered/silver-painted common layer).
- This keeps TJ Piezo/Sparkler as the alternative quote, and keeps ADR-0018/0022/0023 unchanged.

### 2.2 Off-the-shelf housing and penetrators (pain 2)

- Blue Robotics tubes (aluminium 6061-T6, anodised) $25–525; end caps and flange caps $16–110. Flange caps have
  **dual radial O-rings**, and blank aluminium caps "can be machined with custom hole patterns". Aluminium is rated
  for long immersion; acrylic only for < 2 weeks.
- WetLink penetrators: compression glands for 3.7–9.8 mm cables, $13–17.
- Fit: the 32-ch acoustic frame (≈ 65 × 70 mm) fits a **4″** blank cap (ID ≈ 101.6 mm) with a machined window.
  64 ch (111 mm array) needs the **6″** series. 128 ch (222 mm) does not fit any round cap, so the custom long
  housing stays for 128 ch only.
- The frame still bonds the stack with the elastic bead (ADR-0022). Only the housing, its O-rings and the cable
  entry become bought parts.

### 2.3 Geared photo head as the levelling clamp (pain 3)

K&F GD-3W PRO: 3-axis micrometric knobs with 0.1° micro-adjustment, four bubble levels, angle scales, 6 kg, $160
(K&F, 2026-11-15). The Benro GD3WH is ≈ $175 street. A stainless or aluminium rod adapter (stake → 3/8″ thread) and
an Arca plate on the head housing complete it. The IMU level readout in the app (UI-2) closes the loop.

### 2.4 Single-stage LNA (pain 4)

The chain per channel was LNA (OPA2836 A) → active band-pass (OPA2836 B) → Tayloe → ADC. The ADS131M08 has a
**PGA up to ×128** at its input, so post-mixer gain is free. The front end needs:

- **LNA:** one OPA2836 section (4.6 nV/√Hz), gain ≈ 20–30 dB.
- **Band-pass:** passive, 2nd-order LC or RC-CR in C0G/NP0 parts (selects 512 kHz, rejects the 3rd/5th
  harmonic responses of the Tayloe switching mixer).
- **Gain after mixing:** ADS131M08 PGA (×8–×32), set per channel by the FPGA as part of the TVG.

Checked alternative: the 3PEAK TPH2502 (120 MHz GBW, 6.5 nV/√Hz, CMOS input, good for PVDF) draws 6.5 mA per
amplifier, about 6× the OPA2836. That is ≈ 2.7 W at 128 ch, so it suits PVDF only if power allows (PVDF needs CMOS
input).

### 2.5 Built-in calibration injection (pain 5)

Phased-array radars calibrate every receive channel by injecting a common reference tone through couplers and
measuring each channel's gain and phase against it. Our version:

- a **CAL line** on each module, driven by the ECP5 from the same 8.192 MHz clock (512 kHz tone, programmable
  amplitude), with a **1 pF C0G** into every LNA input (≈ −40 dB coupling, est.);
- a calibration run at boot, on temperature change (IMU/board sensor) and on demand: TX off, CAL on, the FPGA
  records 96 complex responses and stores gain/phase corrections;
- the **tank calibration** then only measures the acoustic element differences once per array and stores them
  in the head EEPROM.

Cost ≈ €1 per module. It removes R-PHASE-1's biggest unknown (electronic drift over temperature).

### 2.6 FFT core (pain 6)

ZipCPU `dblclockfft` (C++ generator of pipelined Verilog FFT cores, configurable size, bit widths, forward/inverse).
The open ECP5 flow supports block RAM, PLLs and DSP blocks via manual `MULT18X18D` instantiation (Trellis README);
multiplier inference is limited, so the generator's multiplier wrapper is mapped to `MULT18X18D`.

### 2.7 Transmit driver (pain 7)

TDK's SMD ultrasonic transformers (B78302 E5 series, 1:1:10.8–15.3, 2–4 mH) are specified 50–300 kHz. Nothing
off the shelf targets 512 kHz piezo drive, so **option B** of ADR-0021 (boost to 50–100 V + MD1213/TC6320-class
pulser) becomes the default. A custom-wound transformer stays an optimisation.

### 2.8 Reference transducer (pain 8)

Used Olympus/Panametrics immersion transducers at 0.5–1 MHz sell for ≈ $225–270 (V301 0.5/1.0 MHz listing). As
a stable reference projector they let the tank measure every element relative to one known source, and check TX
source level relative to it.

## 3. Updated cost picture (32-ch stake head, est.)

| Change | Effect |
| --- | --- |
| Single-stage LNA | −€55 per module |
| Calibration injection | +€1 per module |
| Blue Robotics 4″ housing + WetLink instead of custom CNC + potted cable (≤ 64 ch) | ≈ cost-neutral (€100–180), much lower sealing risk |
| Geared photo head instead of a designed clamp | +€0–60 vs a printed clamp, no design or tolerance risk |
| Dicing job shop instead of vendor MOQ | removes the MOQ-of-10 cash risk (quote needed) |
| Used reference transducer | +€230, optional (replaces a hydrophone) |

## 4. Sources (accessed 2026-11-15)

- Loadpoint dicing services: https://www.loadpoint.co.uk/dicing/dicing-solutions-dicing-services · https://prokon-elektronika.pl/en/dicing-services/
- xtalab dicing: https://www.xtalab.fr/en/wafer-dicing
- Blue Robotics enclosures and penetrators: https://bluerobotics.com/store/watertight-enclosures/wte-vp/ · https://bluerobotics.com/store/watertight-enclosures/locking-series/wte-end-cap-vp/ · https://bluerobotics.com/store/watertight-enclosures/locking-series/wte-locking-tube-r1-vp/ · https://bluerobotics.com/product-category/cables-connectors/penetrators/
- Geared heads: https://www.kfconcept.com/3-way-geared-tripod-head · https://www.digitalcameraworld.com/cameras/tripods/benro-gd3wh-geared-head-review
- 3PEAK TPH2502: https://www.lcsc.com/product-detail/C118223.html · https://www.3peak.com/high-speed-op-amps/tph2502
- Phased-array calibration injection: https://patents.google.com/patent/US20110122016A1/en · https://www.ecp.ep.liu.se/index.php/ft/article/download/1199/1241/1696
- FFT core and ECP5 flow: https://github.com/ZipCPU/dblclockfft · https://github.com/YosysHQ/prjtrellis/
- TDK ultrasonic transformers: https://product.tdk.com/en/products/transformer/transformer/ultrasonic/index.html · https://media.digikey.com/pdf/Data%20Sheets/TDK%20PDFs/B78302AyyyA003.pdf
- Used probes/transducers (eBay listings): https://www.ebay.com/b/panametrics/bn_7024800042 · https://www.ebay.com/itm/335577570785 · https://www.ebay.co.uk/itm/205357374269
