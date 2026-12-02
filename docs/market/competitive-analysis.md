# Live sonar market: competitive analysis

Researched 2026-11-15; market prices & 2026 models updated 2026-12-02 (LT/EU retail checks incl. VAT). Specs are
taken from manufacturer pages, manuals and dealer spec sheets (sources at the end). Anything marked **(est.)** is our
inference from published numbers via `tools/acoustics/array_budget.py`, not a teardown. Re-check before relying on it.
For shallow-river wading readiness and architecture redesign trade-offs, see `docs/redesign-trade-study.md`.

## 1. What "live sonar" actually is

Live (forward-facing, "FFS") sonar is a **1-D phased array** that produces, from every ping, a 2-D fan image
(~135° along the array × ~20° across it) at 10–30 frames/s. One ping illuminates the whole fan, and the receive side
forms all beams digitally at the same time, so the image is live rather than painted over time. You steer the fan by
rotating the transducer (trolling-motor shaft or a dedicated pole) and change its orientation mechanically:

| Mode | Fan plane | Shows |
| --- | --- | --- |
| Forward | vertical, pointing ahead | range × depth "video" in front of the boat; the core feature |
| Down | vertical, pointing down | range × depth under the boat (looks like 2-D down imaging, but live) |
| Perspective / Scout / Landscape | horizontal, looking out | top-down plan view: bait balls, schools, structure ahead |

A Deeper CHIRP+2 is a **single-element echosounder**: one beam (7°/20°/47° cone) and no angular resolution inside
it, producing a 1-D time history that is shown as a scrolling A-scope/waterfall. However good its CHIRP, it cannot
tell you *where* in the cone a fish is, how it moves, or how it reacts to the lure. That is why it feels "barely
useful", and it is the gap this project closes.

## 2. Spec comparison

| | Garmin LiveScope 2 (LVS44, no box) | Garmin LiveScope Plus (LVS34 + GLS 10) | Garmin LiveScope XR (LVS62 + GLS 10) | Lowrance ActiveTarget 2 / 2 XL | Humminbird MEGA Live 2 | Accuphy PingLive *(Mini)* | Lowrance Eagle Eye 9 Live | Deeper CHIRP+ 4 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Type | live phased array | live phased array | live phased array | live phased array (3-array) | live phased array | live phased array (Wi-Fi) | single-array live + CHIRP/DS | single-element echosounder |
| Frequency | 600–1,050 kHz *(LVS42HD: 850–1,600)* | 530–1,100 kHz | 265–550 kHz | 650–1,300 kHz *(XL)* | 1.05 MHz CHIRP | 450–1,100 kHz | AT2 tech + 200/455/800 | 100 / 240 / 675 kHz CHIRP |
| Fan (along × across) | 165° (Fwd) / 180° (Down/Persp) × 20° | 135° × 20° | 135° × 20° | 135° *(XL: 180°)* × 20° | 120° × 20° | 135° × 20° *(Mini: 39° / 78°)* | Focused Fwd/Down (~18° wide) | cones 47° / 20° / 7° |
| Max range | 76 m (250 ft) fresh | 61 m (200 ft) | 152 m fresh / 106 m salt | 61 m (200 ft) | 45 m (150 ft) | 70–91 m *(Mini: 70 m)* | 61 m (200 ft) | 100 m depth *(120 m Wi-Fi)* |
| Target separation | 14.5 cm @ 9.1 m / 32 cm @ 30.5 m | 36 cm (14″) @ 30.5 m | 56 cm (22″) @ 30.5 m | not published | not published | not published | AT2-class inside narrow beam | 1–2.4 cm in *range* only |
| Transmit power | 392 W | 500 W | 500 W | — | — | 500 W | — | — |
| Power | 10–35 V, 32 W max | 10–32 V, 21 W typ / 58 W max | same | 10.8–31.2 V, 1.5 A max @ 13.8 V | 10–20 V, 0.93 A nom / 2.5 A inrush | 11–18 V, 22–40 W *(Mini: 12–25 W)* + router 2.5–5 W | 12 V, **7.8–10 W incl. 9″ screen** | 1300 mAh Li-ion (9–15 h) |
| Electronics | processor in transducer (no box) | separate GLS 10 box (2.0 kg) | same box | separate AT2 box (1.86 kg, IP67) | processor in transducer | processor in head + 120 g 5 GHz Wi-Fi router | direct to 9″ IPS (no box) | integrated, castable ball |
| Transducer | 160 × 142 × 48 mm, 1.79 kg, 5.5 m cable | 162 × 78 × 48 mm, 1.02 kg, 6 m | 208 × 101 × 70 mm, 1.21 kg, 6 m | XL: 180 × 114 × 68 mm, ~1.2 kg, 7.6 m | ~1.1 kg | 160 × 105 × 48 mm, 1.08 kg *(Mini: 125×100×23, 0.6 kg)* | compact single-array | Ø 65 mm, 94 g |
| Operating temp (wet) | 0…40 °C | −10…40 °C (manual) / 0…40 °C (web) | 0…40 °C | water 0…35 °C | 0…70 °C | 0…40 °C *(router −20…40 °C)* | −15…55 °C (display) | −20…40 °C |
| Water shutoff / AHRS | auto water shutoff + AHRS | built-in AHRS | built-in | "image stabilisation" | "TargetBoost" | built-in | autotune, **no Perspective/Scout** | none |
| Display & lock-in | Garmin MFD only (total) | Garmin MFD only (total) | Garmin MFD only (total) | HDS Pro/Live/Carbon, Elite FS (total) | APEX / SOLIX G3 / XPLORE only (total) | **Any iOS/Android** (free app, Wi-Fi) | Built-in 9″ 1000-nit IPS (non-touch, closed) | phone app (Wi-Fi) |

### 2.0 Lithuanian & EU marketplace prices (checked 2026-12-02, incl. VAT)

Boat live transducers require a proprietary MFD, 12 V battery, and pole/mount to operate. "Ready-to-Fish Total" adds
the cheapest compatible LT/EU MFD + basic battery/pole. Open Live Sonar figures are hardware BOM estimates (**est.**,
excluding DIY labor; bench tools add ~€390–€520 once, `docs/modular-design.md`).

| Product | Sensor / Kit (LT) | Sensor / Kit (EU) | Required Extras to Fish | Ready-to-Fish Total (EUR) | Checked LT / EU Retailers |
| --- | --- | --- | --- | ---: | --- |
| **Garmin LiveScope 2 (LVS44)** | **€1,850–€1,930** | €1,969–€2,200 | ECHOMAP UHD2 92sv (€990–€1,150; combo €2,779) + battery + pole | **€3,000–€3,500** | laivynas.lt, zvejokpigiau.lt, kainos.lt, wtackle.eu |
| **Garmin LiveScope Plus (LVS34 + GLS 10)** | **€1,390–€1,799** | €1,450–€1,800 | UHD2 72sv/92sv (€895–€999; EU combo €2,450–€2,999) + bat + pole | **€2,500–€3,200** | laivynas.lt, lizard.lt, jurai.lt, decathlon.lt, boat-service.ee |
| **Garmin LiveScope XR (LVS62 + GLS 10)** | **€2,139–€2,999** | €2,599–€3,199 | Garmin MFD (€990+) + battery + pole | **€3,300–€4,400** | laivynas.lt, lizard.lt, marinekauppa.com, underwaterstore.eu |
| **Lowrance ActiveTarget 2** | **€1,548–€1,899** | €1,550–€2,074 | Elite FS 9 (€1,120–€1,196) + battery + pole | **€2,900–€3,500** | zukles-ekspertai.lt, boatshop.lt, kaina24.lt, svb24.lt |
| **Lowrance ActiveTarget 2 XL** | **€1,899** | €1,884–€2,402 | Elite FS 9 (€1,120–€1,196) + battery + pole | **€3,250–€3,800** | zukles-ekspertai.lt, marine.ee, marinea.fi |
| **Humminbird MEGA Live 2** | **€1,795–€1,995** | €1,730–€1,995 | XPLORE 9 (€1,779–€1,995 LT / €1,609 EE) + battery + pole | **€3,800–€4,250** | fishon.lt, spiningavimas.lt, auviras.lt, marinespot.eu, nauticgear.nl |
| **Accuphy PingLive** *(Wi-Fi)* | EU ship to LT | **€1,499–€1,549** *(kit €1,739)* | Own phone/tablet + ≥ 6 A 12 V battery + pole | **€1,740–€1,900** | echolotzentrum.de, pecheur.com, pechextreme.com |
| **Accuphy PingLive Mini** *(Wi-Fi)* | EU/Baltics ship | **€699–€750** | Own phone/tablet + 12 V battery + pole | **€850–€1,000** | shop.accuphy.com, echolotzentrum.de, dulkan.ee |
| **Lowrance Eagle Eye 9 Live** | **€1,155–€1,449** *(winter kit €1,469)* | €1,287–€1,300 | 9″ display included; needs 12 V battery + pole | **€1,300–€1,550** | gpro.lt, boatshop.lt, kaina24.lt, lizard.lt, fishdeal.ie |
| **Deeper CHIRP+ 4** *(+3 / +2)* | **€462** *(€358 / €290)* | €430 *(€300 / €240)* | Own phone + rod (single-beam, not live) | **€430–€462** | vakasport.lt, priesendvario.lt, comptoirnautique.com |
| **Garmin STRIKER Cast GPS** | **€188–€209** *(no-GPS €139–€159)* | €185–€205 | Own phone + rod (single-beam, not live) | **€188–€209** | kaina24.lt, garminshop.lt, marsietis.lt |
| **Open Live Sonar 32-ch Stake (P0)** | ~€655–€935 *(ex-VAT est.)* | ~€800–€1,150 *(w/ VAT est.)* | Own Android phone/tablet + pole *(+€390–€520 tools)* | **~€850–€1,200** *(est.)* | `docs/modular-design.md` |
| **Open Live Sonar 4×32 MIMO (Study)** | ~€780–€1,100 *(TDM)* / ~€1,100–€1,600 *(FDM est.)* | ~€950–€1,950 *(w/ VAT est.)* | Own Android phone/tablet + pole / 12 V LiFePO4 | **~€1,000–€2,000** *(est.)* | `docs/mimo-virtual-array.md` |
| **Open Live Sonar Med-ASIC 64-ch (Study)** | ~€1,525–€2,100 *(BGA)* / ~€1,785–€2,735 *(Zero-BGA est.)* | ~€1,850–€3,300 *(w/ VAT est.)* | Own Android phone/tablet + pole + 12 V LiFePO4 | **~€1,900–€3,350** *(est.)* | `docs/medical-asic-64ch.md` |
| **Open Live Sonar 128-ch Stake (P1/P2)** | ~€1,650–€2,300 *(ex-VAT est.)* | ~€2,000–€2,800 *(w/ VAT est.)* | Own Android phone/tablet + pole *(+€390–€520 tools)* | **~€2,050–€2,850** *(est.)* | `docs/modular-design.md`, `docs/feasibility.md` |

Takeaways (numbers from `tools/acoustics/array_budget.py`):

- **Frequency is a range/resolution trade, nothing more.** Fresh-water absorption at 1 MHz is ~0.26 dB/m (15 °C)
  and ~0.40 dB/m at 4 °C, so 60 m costs ~102 dB two-way. At 550 kHz the same range costs ~81 dB. Garmin answered
  with a second product (XR) at half the frequency, a bigger aperture and *worse* separation. Cold water (ice
  fishing, Baltic spring) makes absorption **worse**, not better.
- **Garmin's 14″ @ 100 ft is only reachable at the top of its band** (implied aperture 102 mm at 1.1 MHz, 212 mm
  at 530 kHz, which would not fit the 162 mm housing). A real design must be specified per frequency.
- **~90–145 receive channels (est.)** is the class you are competing with. 64 channels at λ/2 gives ~1.5° (80 cm at 30 m),
  which is still a huge improvement over any echosounder but visibly softer than LiveScope Plus.
- **20–60 W from the boat battery** and a **1–2 kg** head: nobody makes a light, battery-portable live sonar. That
  is a real gap for kayaks, small boats, shore and ice.

### 2.1 Castable sonars (the Float's real competitors)

| | Deeper CHIRP+ 4 | Deeper CHIRP+ 2 | Garmin STRIKER Cast GPS | Lowrance FishHunter 3D | ReelSonar iBobber |
| --- | --- | --- | --- | --- | --- |
| Beams | 3 single beams: 100 kHz 47°, 240 kHz 20°, 675 kHz 7° | same | 260 / 455 kHz | 381 / 475 / 675 kHz | 119 kHz |
| Depth | 0.15–100 m | 0.15–100 m | — | — | — |
| Rate | 15 scans/s | 15 scans/s | — | — | — |
| Extras | "AI" fish detection, maps 2D/3D | maps, GPS from phone | built-in GPS, Quickdraw maps, 10 h+ battery, 60 m Wi-Fi | built-in GPS | — |
| **Angular resolution inside the beam** | **none** | **none** | **none** | **none** | **none** |

All castables are single-beam echosounders: they show *that* something is in the cone, never *where* across it.
**No castable live/array sonar exists (checked 2026-11-15)**, which is gap G-10 and the Float's reason to exist.

## 3. Feature inventory (what a "professional" live sonar must match)

Feature IDs here are referenced from `docs/requirements.md`.

### 3.1 Imaging

| ID | Feature | Market reference |
| --- | --- | --- |
| M-IMG-1 | Forward / Down / Perspective (top-down) modes from one transducer | all three |
| M-IMG-2 | 120–135° × ~20° fan, 10–30 fps | all three |
| M-IMG-3 | Range 45–150 m; auto and manual range; depth-limited range | XR (152 m), Plus (61 m), MEGA/AT2 (~45 m) |
| M-IMG-4 | Range offset / compress range (spend pixels on the far field) | LiveScope XR "Reverse Range Offset", "Compress Range" |
| M-IMG-5 | Gain, TVG/TGC, noise rejection, "surface clutter" filter, bottom-interference suppression | all ("TargetBoost") |
| M-IMG-6 | Colour palettes (7–15), contrast/brightness, trails/persistence | all |
| M-IMG-7 | Motion stabilisation from an IMU/AHRS in the head | LiveScope Plus, AT2 |
| M-IMG-8 | Grid / range rings, depth scale, boat & transducer icon, heading | all |
| M-IMG-9 | Split views, two transducers simultaneously, ping synchronisation | AT2 (HDS Pro), LiveScope |
| M-IMG-10 | Ultra-wide combined view (180° "Scout Wide", "Forward + Back") using two heads | AT2 |
| M-IMG-11 | Pause, rewind, scrollback of the live feed | MFD features |

### 3.2 Navigation and integration

| ID | Feature | Market reference |
| --- | --- | --- |
| M-NAV-1 | Heading / transducer direction overlay on the chart (where is the fan pointing?) | all (needs heading sensor) |
| M-NAV-2 | Waypoint on a sonar target ("drop a pin on that fish") | MFDs |
| M-NAV-3 | Trolling-motor integration: auto-steer to keep a target in the fan | Humminbird MEGA Live TargetLock (Minn Kota Ultrex/Fortrex), Garmin Force |
| M-NAV-4 | NMEA 2000 / proprietary Ethernet networking to the plotter | all (proprietary) |
| M-NAV-5 | GPS speed, depth from another transducer, water temperature on screen | all |

### 3.3 Operations

| ID | Feature | Market reference |
| --- | --- | --- |
| M-OPS-1 | Recording and playback of the live feed | partial (screen recording on MFD) |
| M-OPS-2 | Ice-fishing kit (pole mount, battery, rotator) | MEGA Live 2 ICE, LiveScope ice bundles |
| M-OPS-3 | Tool-less mode change, orientation marks | LVS mounts, AT2 mounts |
| M-OPS-4 | Firmware updates via MFD / SD card | all |
| M-OPS-5 | "Do not ping out of water" (users are warned; protection is opaque) | manuals |

### 3.4 Gaps nobody fills (our differentiators)

| ID | Gap |
| --- | --- |
| G-1 | **Display freedom:** any phone, tablet, laptop or MFD over Wi-Fi/Ethernet; no proprietary plotter at $1,500+ |
| G-2 | **Raw-data access and open formats:** record element-level or beamformed data for replay, re-processing, sharing, ML |
| G-3 | **Target tracking analytics:** fish tracks, speed, heading, size estimate (from TS + geometry), lure track and "fish reacted to lure" events |
| G-4 | **Portable power class:** < 15 W typical from a 12 V LiFePO4 pack for kayak, shore pole, ice |
| G-5 | **Cold operation** below 0 °C for ice fishing: wet ends are rated 0 °C and up today |
| G-6 | **Automatic mode detection** from the head IMU (forward/down/perspective) instead of a menu setting |
| G-7 | **Self-test and health:** element impedance check, out-of-water detection, per-channel health, logged |
| G-8 | **Open integration:** Signal K / NMEA 2000 / MQTT telemetry, documented API |
| G-9 | **Repairability:** replaceable cable, separable head electronics, documented |
| G-10 | **Castable imaging:** a live array fan in a castable, battery puck. No product exists (§2.1) |

## 4. Component inventory of a live sonar system

What every product above contains, whether you can see it or not. This is the bill of systems for our design;
`docs/architecture.md` maps each line to a concrete choice.

| # | Subsystem | Function | In market products |
| --- | --- | --- | --- |
| C1 | Transducer array | 1-D array of piezo (likely 1-3 piezocomposite) elements; matching layer(s); backing; acoustic window | ~90–140 elements (est.); in the head |
| C2 | Transmit | HV pulsers or linear amplifiers, T/R switching, CHIRP/coded waveform generation | 500 W claimed; probably in the head or box |
| C3 | Receive AFE | per-channel LNA, TGC/VGA, anti-alias filter | per element |
| C4 | Digitiser | multichannel ADC, sample clock | per element |
| C5 | Beamformer | digital delay-and-sum or FFT beamforming, dynamic focus, apodisation | FPGA/ASIC/DSP |
| C6 | Image processing | matched filter, envelope, log compression, TVG, clutter/bottom suppression, persistence, stabilisation | box / head |
| C7 | Motion sensors | IMU/AHRS (+ magnetometer) in the head | LiveScope Plus explicitly |
| C8 | Power | 10–32 V input, reverse-polarity, transients, HV rail generation for TX | box |
| C9 | Link head↔box | 21-pin cable (Garmin), proprietary | proprietary |
| C10 | Link box↔display | Garmin Marine Network / Navico Ethernet / Humminbird Ethernet | proprietary |
| C11 | Display & UI | MFD rendering, palettes, controls | MFD |
| C12 | Mounting | trolling-motor shaft clamp, perspective bracket, pole/ice mounts | accessory |
| C13 | Firmware & update | versioned, signed updates | MFD-driven |

## 5. Known pain points (from manuals, product positioning and the competitive response)

- **Cost and lock-in.** A head and box cost USD 1.5–3 k, plus a compatible MFD. You cannot mix brands.
- **Weight and installation.** 2 kg black box + 1–1.2 kg head + thick cable; trolling-motor-centric.
- **Power.** 21 W typical / 58 W peak (Garmin) rules out small portable batteries.
- **Range vs detail.** Two Garmin products exist for one physics constraint (Plus vs XR).
- **Interference.** Several live sonars on one lake interfere; vendors only solve it between their own two units
  (ping sync).
- **Temperature.** Wet ends are rated 0 °C and up (MEGA Live: 0–70 °C), which is awkward for ice fishing.
- **Out-of-water pinging** is warned against in every manual, so the transducer can be damaged by misuse.
- **Interpretation.** Shallow-water and surface clutter, bottom bleed and "ghost" side lobes need operator skill.

## 6. Patent and legal landscape

Sonar imaging is litigated aggressively (Navico vs Garmin over DownScan, ITC 2014–2017, a USD 38 M jury verdict in
2017, partly reversed on appeal). Live-sonar implementations are covered by patents from all three vendors. A
personal, non-commercial build is a different risk from selling units. **Before any sale: commission a
freedom-to-operate search** (see `docs/risks.md` R-LEGAL-1). Phased-array imaging itself is decades-old public
knowledge (medical ultrasound, multibeam echosounders), but specific UI/mount/stabilisation claims may not be.

## 7. Adjacent reference products (open, not fishing-branded)

| Product | Why it matters |
| --- | --- |
| Cerulean Omniscan 450 FS (USD 2,490) | single-beam 450 kHz, 0.8° × 50°, 20 Hz, **10–30 V, 10 W, 100BASE-T Ethernet**: proof that a small, open, Ethernet sonar head is a viable product class; "paints" images by motion, not live |
| Blue Robotics Ping360 / Ping2 | open protocol (`ping-protocol`), documented, community software; mechanical scanning, slow |
| tornyol/LeSonar2 (AGPL) | 380-mic airborne 40 kHz phased array on an Artix-7 A100T with FT601 USB3 at 200 MB/s: a reference for the FPGA + bulk-transfer architecture (in air, not water) |
| HMC-ACE/muddUltrasound (MIT) | low-cost underwater phased-array research platform (KiCad channel boards + SAM4S + Python imaging): a reference for channel-board partitioning |
| TI AFE5832LP + TX7332 | 32-ch receive AFE (LNA + TGC + ADC, LVDS) and 32-ch ±100 V pulser with on-chip beamformer, aimed at portable ultrasound. Building blocks used in "smart probe" designs (TI SBOA361). **Verify the low-frequency corner of the LNA/HPF for 0.3–1.1 MHz use** (the LPF is 10–25 MHz; these parts are optimised for medical 2–15 MHz) |

## Sources

- Garmin LVS34 specs: https://www8.garmin.com/manuals/webhelp/GUID-B524FC8E-CB9A-4156-B565-59B23B4E0E6F/EN-US/GUID-A5E281B5-D074-4792-915A-8D7C768BF110.html
- Garmin LiveScope Plus press release (2022-02-22): https://www.garmin.com/en-US/newsroom/press-release/marine/garmin-unveils-livescope-plus-with-enhanced-resolution-clearer-images-and-even-better-target-separation/
- Garmin LVS62 (XR): https://www.garmin.com.my/products/onthewater/livescope-xr-lvs62/ and https://wintronelectronics.com/Garmin-Panoptix-LiveScope-XR
- Lowrance ActiveTarget 2: https://www.lowrance.com/products/transducers/activetarget-2/specs/
- Humminbird MEGA Live 2: https://johnsonoutdoors.widen.net/content/rh41o954ub/pdf/532996_EN-MEGA-Live-2-Installation-Guide.pdf and https://www.tacklewarehouse.com/Humminbird_Mega_Live_2_Imaging/descpage-HBMTT.html
- Deeper CHIRP+ 2: https://deepersonar.com/en-us/pages/deeper-chirp-2-tech-specs
- Deeper CHIRP+ 4: https://www.chronocarpe.com/en/deeper-smart-sonar-chirp-4-p213099
- Castable overview (STRIKER Cast, FishHunter 3D, iBobber): https://fishfindertech.com/best-castable-fish-finders/ and https://www.tackledirect.com/garmin-010-02246-02-striker-cast-sonar-device.html
- Cerulean Omniscan: https://docs.ceruleansonar.com/c/omniscan-450/specifications
- LeSonar2: https://github.com/tornyol/lesonar2 · muddUltrasound: https://github.com/HMC-ACE/muddUltrasound
- TI AFE5832LP: https://www.ti.com/product/AFE5832LP · TX7332: https://www.ti.com/product/TX7332 · TI SBOA361: https://www.ti.com/lit/an/sboa361/sboa361.pdf
- Garmin LiveScope 2 (LVS44 / LVS42HD): https://www.garmin.com.sg/products/onthewater/livescope-2/ and https://www8.garmin.com/manuals/webhelp/GUID-9C83E43A-D15D-4D48-9AF6-AF0CBFA49D98/EN-US/GUID-1BE78674-AC8C-4306-9602-29041A1F82C4.html
- Lowrance ActiveTarget 2 XL: https://www.lowrance.com/products/transducers/activetarget-2-xl/specs/
- Lowrance Eagle Eye 9 Live: https://www.lowrance.com/products/fish-finders/eagle/eagle-eye-9-live-amer-97845b5f/
- Accuphy PingLive & PingLive Mini: https://shop.accuphy.com/en-de/products/pinglive-sonar and https://shop.accuphy.com/en-de/products/pinglive-mini
- Deeper CHIRP+ 4 specs: https://deepersonar.com/en-us/pages/deeper-chirp-4-tech-specs
- LT/EU pricing checks (2026-12-02): laivynas.lt, lizard.lt, jurai.lt, zvejokpigiau.lt, zukles-ekspertai.lt, boatshop.lt, gpro.lt, fishon.lt, auviras.lt, marinespot.eu, spiningavimas.lt, vakasport.lt, kaina24.lt, kainos.lt, echolotzentrum.de, marine.ee, marinea.fi, wtackle.eu
- Navico v. Garmin: https://www.cafc.uscourts.gov/opinions-orders/16-1572.opinion.6-8-2017.1.pdf and https://www.prnewswire.com/news-releases/unanimous-jury-verdict-rules-in-favor-of-navico-awards-38-million-in-damages-300517105.html
