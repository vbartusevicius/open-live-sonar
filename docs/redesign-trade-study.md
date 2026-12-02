# Architecture Redesign Trade Study

Researched 2026-12-02. Captures how commercial live sonars achieve their angular and range resolution, evaluates
wading-pole readiness for shallow stony rivers (~1 m Neris shore looking toward mid-river), ranks five
out-of-the-box redesign concepts by mechanical/PCBA/acoustic difficulty, and records rejected paths (**Acoustic Lens**
and **Riverbed Hydro-Wing Lander**).

Dedicated deep-dive documents for the two active redesign candidates:
- **MIMO Virtual Array (`4×32` / `2×32`, TDM & Power-Unconstrained FDM):** `docs/mimo-virtual-array.md`
- **Medical Ultrasound ASIC 64-ch & BGA Simplification Guide:** `docs/medical-asic-64ch.md`

Numbers derived from physics relations (`tools/acoustics/array_budget.py` / `docs/acoustics.md`) or vendor specs
(`docs/market/competitive-analysis.md`); unmeasured projections are marked **(est.)**.

---

## 1. How Commercial Live Sonars Reach Their Resolution

Commercial boat live sonars (Garmin LiveScope Plus/2, Lowrance ActiveTarget 2/XL, Humminbird MEGA Live 2, Accuphy
PingLive) look sharper than a naive single flat 1-D array because they combine six hardware and signal-processing
mechanisms:

1. **Three tilted physical sub-arrays stitched in software (angular uniformity):**
   - A single flat 1-D array steered across `135°–180°` suffers $\cos(\theta)$ aperture foreshortening (`2×` wider
     beam at $\pm 60^\circ$, `3.9×` at $\pm 75^\circ$) and forces tight pitch $d \le 0.52\lambda$.
   - Garmin (LVS32/34/44) and Lowrance (ActiveTarget 2 / XL) mount **three tilted phased sub-arrays** inside one
     transducer housing (each steering only $\pm 22^\circ\text{–}30^\circ$) and stitch the sectors in software.
   - Narrower per-array steering eliminates edge foreshortening and relaxes grating-lobe-free pitch from `0.52λ` to
     `0.67λ` (`~28 %` sharper beam for the same channel count).
   - Pushing carrier frequency to **1.0–1.6 MHz** (`LVS44` 600–1,050 kHz, `LVS42HD` 850–1,600 kHz, `AT2 XL`
     650–1,300 kHz) fits a `~70–100 λ` aperture (`0.6°–0.7°`) inside a compact `100–160 mm` housing, at the cost of
     much higher cold-water absorption (`docs/acoustics.md` §5, §14).
2. **1–3 piezocomposite arrays + wideband direct sampling (range-axis detail):**
   - Range resolution depends solely on signal bandwidth $B$: $\Delta r = c / (2B)$.
   - Commercial heads use **1–3 piezocomposite** (micro-diced PZT pillars in polymer, $Z \approx 10\text{–}15\text{ MRayl}$,
     loaded $Q \approx 1.5\text{–}2.5$, `50–80 %` fractional bandwidth) paired with **5–10+ MSPS direct-sampling**
     medical-ultrasound-class AFEs and **100–300+ kHz wideband CHIRP/pulses** $\rightarrow$ **$\Delta r \approx
     0.25\text{–}0.75\text{ cm}$** (sub-centimeter range detail).
   - By contrast, the current Open Live Sonar `v2-1row-120deg` baseline uses a narrowband Tayloe I/Q mixer +
     `32 kSPS` `ADS131M08` ADCs ($B \approx 16.8\text{ kHz}$) chosen originally for `~6 mW/ch` castable battery life,
     capping range resolution at **$\Delta r \approx 4.4\text{ cm}$**.
3. **Two-way beamforming (phased TX + phased RX):**
   - Multi-channel HV TX pulsers fire steered/focused TX sub-beams or plane-wave compounded pings per frame.
   - Multiplying TX and RX beam patterns **doubles sidelobe suppression in dB** (`−25 dB` $\rightarrow$ `−50 dB`,
     suppressing ghost arcs around rocks) and narrows the mainlobe by `~29 %` ($\approx 1/\sqrt{2}$).
   - Current Open Live Sonar fires a single unfocused floodlight TX strip (RX-only beamforming).
4. **Dynamic receive focusing, analog swept TGC, and adaptive/coherence post-processing:**
   - Analog VGAs sweep 40–50 dB of gain during each ping so close boulders do not clip while weak far lures stay
     above ADC noise. Coherence-factor / adaptive filters suppress multipath and sidelobe ghosts.

### Key Image-Quality Metrics: Commercial Flagships vs Current Baseline

| Metric | Commercial Flagships (LVS44 / AT2 XL / MEGA Live 2) | Open Live Sonar Baseline (`128-ch`, `v2-1row-120deg`) | Operational Impact in the Neris |
| --- | --- | --- | --- |
| **Range resolution ($\Delta r$)** | **~0.3–1.0 cm** (100–300 kHz wideband) | **~4.4 cm** (16.8 kHz Tayloe/`ADS131M08`) | Separating a small lure or bottom-hugging salmon from a boulder 3 cm behind it |
| **Two-way sidelobe floor** | **−40 to −55 dB** (TX+RX + compounding) | **−20 to −31 dB** (RX-only + CF) | Bright Neris boulders throw sidelobe arcs that hide adjacent fish if floor is high |
| **Edge-of-fan angular width** | **Uniform** across `135°–180°` (3 tilted arrays) | **`2×` wider** at $\pm 60^\circ$ (`0.74°` $\rightarrow$ `1.48°`) | Fish entering upstream/downstream edges appear twice as wide |
| **Vertical slab (shallow reach)** | **`20°`** (hits surface/bed at **~2.8 m** in 1 m depth) | **`~2.8°`** (clear to **~20–38 m** in 1–2 m depth, est.) | **Primary advantage of Open Live Sonar** for shallow horizontal Perspective |
| **Moving vs static separation** | Persistence trails / basic clutter filters | **Slow-Time MTI / Tail-Beat Doppler** (`HyperRAM`) | **Secondary advantage** — cancels static stony bed, highlights swimming salmon |

---

## 2. Shallow-River Wading-Pole Readiness (~1 m Shore $\rightarrow$ Mid-River)

From a `1.0 m` deep wading position (head at mid-depth `0.5 m` below surface, `0.5 m` above stones), two distinct
operating modes apply:

- **Horizontal Perspective (hands-free wide river watch while casting):** Clear geometric distance before the
  vertical `-3 dB` beam edge strikes both water surface and riverbed is $R_{\text{clear}} = 0.5 / \tan(\theta_{\text{el}}/2)$.
  - `20°` commercial vertical beam: hits surface/bed at **`~2.8 m`** (clutter-mixed moving fish sometimes visible
    to `10–15 m` over calm flat lake bottoms, severely degraded over stony Neris beds and surface ripples).
  - `~2.8°` Open Live Sonar vertical beam: clear to **`~20 m`** in uniform `1.0 m` water and **`~29–38 m`** as the
    riverbed deepens toward `1.5–2.0 m` (est.), requiring `±0.5°` levelling (IMU spirit level + fine-tilt clamp).
- **Vertical Forward mode (manual pole-sweeping like a flashlight):** Commercial units place their sharp `~0.7°`
  phased-array axis vertically (`~24 cm` vertical bin at `20 m` $\rightarrow$ `~4` bins in 1 m depth), enabling
  **15–35 m** detection of cruising/suspended salmon while sweeping the pole. However, their `20°` horizontal width
  spans **`7 m` at `20 m`**, merging boulders across a 7 m strip into the same range/depth bin. White-water
  bubbles block **all** acoustic sonars (`512 kHz–1.6 MHz`).

### Wading-Pole Readiness Summary (Dec 2026 LT/EU Market)

| Product | Ready Today | Wading Ergonomics (Pole + Waders) | Horizontal Perspective @ 1 m | Forward Pole-Sweep (60–100 cm Salmon) | LT/EU Ready-to-Fish Total | Wading Score |
| --- | :---: | --- | --- | --- | ---: | :---: |
| **Accuphy PingLive** *(Wi-Fi)* | Yes (EU) | Good: 1.08 kg head, no box, 120 g router + 12V battery $\rightarrow$ phone | Weak (`~3–5 m` clear, `20°` vert) | Good (`15–30 m`, `135°` vert) | €1,740–€1,900 | **7.0/10** |
| **Garmin LiveScope 2 (LVS44)** | Yes (LT) | Fair–Hard: 1.79 kg heavy head, no box, needs 9" MFD + battery (~6–7 kg) | Weak–Fair (`~3–5 m` clear, `180°×20°`) | Best commercial (`20–40 m`, `32 cm @ 30 m`) | €3,000–€3,500 | **6.5/10** |
| **Accuphy PingLive Mini** | Yes (EU) | Very Good: 0.60 kg thin head + 120 g router + small battery $\rightarrow$ phone | Very narrow (`39°` live / `78°` combo) | Fair (`10–25 m`, narrow window) | €850–€1,000 | **6.0/10** |
| **Garmin LiveScope Plus (LVS34)** | Yes (LT) | Poor: 1.02 kg head + 2.0 kg GLS 10 box + 9" MFD + battery (~8–10 kg) | Weak (`~3–5 m` clear, `135°×20°`) | Very Good (`15–35 m`) | €2,500–€3,200 | **5.5/10** |
| **Lowrance ActiveTarget 2 / XL** | Yes (LT) | Poor: 1.2 kg head + 1.86 kg box + Elite FS 9 + battery (~8–10 kg) | Weak (`~3–5 m` clear, `135°/180°×20°`) | Very Good (`15–35 m`, `180°` XL) | €2,900–€3,800 | **5.5/10** |
| **Lowrance Eagle Eye 9 Live** | Yes (LT) | Good–Fair: light head, 8–10 W total, 9" non-touch screen + small 7 Ah bat | **None (0/10)** — no Perspective mode | Fair (`10–25 m`, single narrow array) | €1,300–€1,550 | **5.5/10** |
| **Humminbird MEGA Live 2** | Yes (LT) | Fair–Poor: ~1.1 kg head, no box, bulky XPLORE 9 + battery | Weak (`~3–5 m` clear, 1.05 MHz loss) | Good (`15–30 m`) | €3,800–€4,250 | **5.0/10** |
| **Deeper CHIRP+ 4 / STRIKER Cast** | Yes (LT) | Castable floating ball only (cannot aim horizontally) | Impossible (0/10) | Impossible (1-D cone only) | €188–€462 | **1.0/10** |
| **Open Live Sonar 32-ch (P0)** | No (Phase 0) | Purpose-built: ~0.5 kg on stake + pocket pod (Wi-Fi 6) + Android phone | Strong on paper (`15–25 m`, `2.96°` blobs, est.) | Good (`20–35 m`, `2.8°` thin horiz slice) | ~€850–€1,200 (est.) | **8.5 design / 0 today** |
| **Open Live Sonar 128-ch (P1/P2)** | No (Phase 0) | Purpose-built: ~1.0 kg (`240 mm` wide drag) + pocket pod + Android phone | Best physics (`15–38 m`, `0.74°` shapes, est.) | Excellent (`20–40 m+`, `0.74°×2.8°`) | ~€2,050–€2,850 (est.) | **9.5 design / 0 today** |

---

## 3. Out-of-the-Box Redesign Concepts & Engineering Difficulty Ranking

### Owner Constraints Update (2026-12-02)

1. **Power draw is NOT a binding constraint** for the Stake head (relaxing `PWR-4` `≤ 2–3 W` opens `10–25 W` head
   architectures powered by a 12 V LiFePO4 backpack/belt battery; a 12 V 15 Ah / 192 Wh pack weighs ~1.5 kg and runs
   a 15 W system for `12+ h`). This directly unlocks wideband direct-sampling ADCs and simultaneous **FDM-MIMO**.
2. **Not proceeding with:** Redesign 3 (**Acoustic Lens**) and Redesign 5 (**Riverbed Hydro-Wing Lander**). Both are
   documented below for future reference and architectural rationale.
3. **Active prototype direction to try now:**
   - **TRY NOW (`docs/mimo-virtual-array.md`):** **`4×64` Corner-Symmetric 3-D Wideband Simultaneous FDM-MIMO**
     (100 % open-source, zero-NDA, zero-BGA, zero-LVDS: `64× TI ADS7046` `3 MSPS` SPI SAR + `32× OPA2810/2356` +
     off-the-shelf `110 µm` PVDF-on-PCB `64×1` RX + `4×` off-the-shelf narrowband PZT-4 TX strips w/ `MD1213/TC6320`
     + Lattice `ECP5` + `1000BASE-T` open host; compact `~125 × 135 mm` ASA + flat CNC Al cooling lid; `~€750–€1,100`
     est.). Also documents `6×32` Hexagon and `AFE5809` alternatives.
   - Redesign 1 (**Medical Ultrasound ASIC 64-ch, BGA Simplification & Open-Source/Zero-NDA Stack**) $\rightarrow$
     `docs/medical-asic-64ch.md`
   - Plus retaining software/mechanical insights from Redesign 4 (3-Step Panning + Adaptive DMAS/MVDR).

### Engineering / PCBA / Enclosure Tolerance Difficulty ("SpaceX" Ranking: Hardest $\rightarrow$ Most Forgiving)

| Rank | Architecture | Overall Difficulty | Enclosure & Mechanical Tolerances | PCBA & Electrical Complexity | Physics & Bring-Up | Status | Core Bottleneck |
| :---: | --- | :---: | :---: | :---: | :---: | --- | --- |
| **1** | **Redesign 3: Acoustic Lens "Salmon Camera"** *(ARIS/DIDSON)* | **9.5/10** | **10/10** — Sub-0.1 mm lens profile, degassed oil/RTV cavity, bellows | **2/10** — Simple multiplexed envelope/ADC readout | **10/10** — Water temp (4→20 °C) shifts $c$ ~4% and defocuses lens | **Not pursued** | Custom underwater compound acoustic lens optics & molding R&D |
| **2** | **Redesign 1: Medical Ultrasound ASIC (`AFE5832LP` + `TX7332`, 64-ch)** | **8.5/10** *(raw)* · **6.5/10** *(mitigated)* | **6.5/10** — Compact ~115 mm head; Al cooling lid + vendor flex tail (no pogos!) | **6.5/10** *(w/ Free-POFV + SOM)* or **5.5/10** *(Zero-BGA TQFP/QFN)* | **7.5/10** — Relaxed `240–480 Mbps` LVDS @ 10–20 MSPS, 2-way cal | **Deep dive (`docs/medical-asic-64ch.md`)** | Mixed-signal BGA/LVDS bring-up & 1–3 composite flex RFQ |
| **3** | **Current Baseline: 128-ch Stake Head** *(4-slot 512 kHz)* | **7.5/10** | **8.5/10** — `±0.23 mm` reg. on **144 pogos across `195 mm`** ceramic in FDM `ASA-CF`, `0.05 mm` shims, Hard-PU pour | **5.5/10** — 4L JLCPCB, no custom BGAs (`i9` SOM), *0/0 DRC*, but ~4,300 parts / 9 PCBs | **6.5/10** — 128-ch tank cal, solid-PZT crosstalk, 240 mm current drag | **Baseline (P1/P2)** | `195 mm` pogo-pin thermal/mechanical tolerance stack in 3D-printed shell |
| **4** | **Redesign 4: Mag-Coupled 3-Step Panning 32-ch + DMAS/MVDR** | **6.5/10** | **7.5/10** — Short `52 mm` plate, but underwater rotating mag-drive / silt-proof bearings / dome | **4.5/10** — 1× 32-ch RX module + small BLDC/stepper driver + Hall sensor | **6.5/10** — Software DMAS/MVDR (`1.5–2.5×` sharpening on sparse targets) | **Future option** | Silent, silt-proof, leak-proof underwater rotating mechanism in current |
| **5** | **Redesign 2: MIMO Virtual Array (`4 TX × 32 RX`)** | **5.5/10** *(TDM)* · **6.5/10** *(FDM)* | **5.5/10** — **Only ONE `52 mm` RX plate** to register; 4 wide-tolerance TX strips (~1 mm pad tol) | **5.0/10** *(TDM on existing 4L)* · **6.5/10** *(wideband FDM fast ADCs)* | **7.0/10** *(TDM motion comp)* · **5.5/10** *(FDM simultaneous)* | **Deep dive (`docs/mimo-virtual-array.md`)** | TDM: underwater velocity phase smear; FDM: fast ADC + 1–3 composite TX |
| **6** | **Current Baseline: 32-ch Stake Head** *(1-slot 512 kHz)* | **5.0/10** | **5.5/10** — Same pogo/bezel/Hard-PU process over forgiving `52 mm` span | **4.5/10** — 4L JLCPCB, QFN/VSSOP, already `0/0` DRC clean | **4.5/10** — 32 ch, single TX, simulated end-to-end | **Baseline (P0)** | Clean Hard-PU potting & 5 m waterproofing (coarse `2.96°` azimuth) |
| **7** | **Redesign 5: Riverbed Hydro-Wing Lander** *(packaging swap)* | **3.0/10** *(modifier)* | **3.0/10** — Lowers tolerance stress (heavy flat skid sits rock-solid on bed; no pole wobble/strumming) | **1.0/10** — Ruggedized Cat6 tether (+ optional pan/tilt) | **2.0/10** — Snag-resistance on Neris boulders during retrieval | **Not pursued** | Retrieval snagging between riverbed boulders |

### Summaries of All Redesign Paths

- **Redesign 1 (Medical Ultrasound ASIC 64-ch) — *Full Analysis in `docs/medical-asic-64ch.md`*:**
  - Two-way TX+RX wideband HD (`~0.35–0.50 cm` range, `−40 to −55 dB` sidelobes, `~115 mm` compact head) using
    either `2× AFE5832LP` + `2× TX7332` (`0.8 mm` BGAs simplified via JLCPCB Free-POFV 8L, castellated `Zynq-7020`
    SOM, relaxed `240–480 Mbps` LVDS, and vendor flex tail) or a **100 % Zero-BGA** stack (`8× AD9273` TQFP +
    `8× STHV800`/`HV7351` QFN). Also documents the hybrid **`1× AFE5832LP` + `4× TX` FDM-MIMO** shortcut.
- **Redesign 2 (MIMO Virtual Array `4×32` / `2×32`) — *Full Analysis in `docs/mimo-virtual-array.md`*:**
  - Keeps **only ONE `52 mm` 32-ch RX plate** and mounts `4` wide-tolerance TX strips above it (`~2.6°` two-way
    vertical slab) to synthesize `122–128` virtual channels (`0.74°–0.78°`). Covers **Path A** (Overlapped TDM-MIMO
    on existing `ADS131M08` boards with modulo-$2\pi$ Doppler compensation + dual-layer MTI) and **Path B**
    (Power-Unconstrained Simultaneous Wideband FDM-MIMO: `20–25 fps`, zero motion smear, `~0.75–1.43 cm` range).
- **Redesign 3 (Acoustic Lens — *Not Pursued*):**
  - Passive silicone/TPX/Fluorinert acoustic lens (Sound Metrics ARIS/DIDSON class) performs beamforming optically at
    zero compute/power for `0.3°–0.5°` silhouettes, **but** requires precision lens casting, oil-filled bellows, and
    active thermal focus compensation for `4–20 °C` water, with a narrow `30°–45°` FOV. Dropped due to extreme
    optical/mechanical R&D risk.
- **Redesign 4 (Mag-Coupled 3-Step Panning 32-ch + Adaptive DMAS/MVDR — *Future Option*):**
  - Rotating one compact `52 mm` 32-ch facet across `−40°, 0°, +40°` eliminates $\cos(\theta)$ edge blur at `6–8 fps`
    full sweep (or `25 fps` locked onto a target). Pure-software **Filtered Delay-Multiply-and-Sum (F-DMAS)** or
    **Minimum Variance (Capon/MVDR)** beamforming in `dsp/` WASM can also be applied *directly to the existing fixed
    or MIMO array* to sharpen sparse fish targets `1.5–2×` and crush boulder sidelobes with zero hardware change.
- **Redesign 5 (Riverbed Hydro-Wing Lander — *Not Pursued*):**
  - Replacing a hand-held wading pole with a weighted streamlined riverbed skid eliminates `1.5 m/s` current
    strumming, wading noise spooking salmon, and `±0.5°` manual levelling drift. Dropped per owner preference
    (sticking with pole/stake deployment), though the stealth and hydrodynamic-stability lessons still inform pole
    clamp rigidity (`MEC-2/3`).
