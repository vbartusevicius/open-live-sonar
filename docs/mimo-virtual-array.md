# MIMO Virtual Array Architecture (`4×64` Corner-Symmetric & `6×32` 3-D Wideband FDM-MIMO)

Researched 2026-12-02 (extracted from `docs/redesign-trade-study.md`). Detailed engineering analysis of using a
**Multiple-Input Multiple-Output (MIMO) virtual array** to reach `128`-channel angular sharpness (`0.74°`),
**true 3-D coordinates in both Perspective AND Forward modes**, **`0.75 cm` wideband range detail**, **unwrapped
true fish velocity**, and **multi-frequency acoustic-color target classification**—with **100 % open-source tools,
zero NDA, zero BGAs, zero LVDS, and zero custom piezo RFQ** for prototyping.

> **Active Prototype Direction to Try Now (Owner Decision, 2026-12-02):** **`4×64` Corner-Symmetric Wideband
> Simultaneous FDM-MIMO** (§4.1, §6.4–§6.5): **`64× TI ADS7046IRUGR`** (`12-bit 3.0 MSPS` single-ended SPI SAR,
> `$3.93` LCSC `C543003`, zero BGA, zero LVDS, plain 4-layer PCB) — *or `ADS7057` 14-bit `2.5 MSPS`* — + **`32×`
> FET/CMOS dual op-amps (`OPA2810` / `OPA2356`)** behind an off-the-shelf **`110 µm` PVDF-on-PCB `64×1` RX array**
> (`95.4 × 50 mm`, `~€40`) + **`4×` corner-symmetric off-the-shelf narrowband PZT-4 TX strips** (`400–800 kHz`,
> `4 × 95 kHz` $\rightarrow$ **`0.75 cm` range**, `4× MD1213 + TC6320`, `~€12` total) + **Lattice `ECP5`** (`Yosys +
> nextpnr-ecp5`, `66` plain CMOS pins) + **`1000BASE-T` UDP** to an open C++20/Vulkan/WebGPU host inside a compact
> **`~125 × 135 mm` Hybrid ASA + flat CNC Al cooling lid** shell. *(Add a 5th `y = 0` Vernier TX strip $\rightarrow$
> `5×64` if needed beyond in-band CHIRP phase unwrapping.)* Power draw is unconstrained; no legacy reuse required.

Numbers derived from `tools/acoustics/array_budget.py` / `docs/acoustics.md` and verified datasheets (§9); unmeasured
projections are marked **(est.)**.

---

## 1. Core Geometry: How 32 Physical RX Channels Become 64 or 128

For a target at azimuth $\theta$, the two-way path delay from transmit strip $x_{\text{tx}}[m]$ to receive element
$x_{\text{rx}}[k]$ depends on the **sum of their coordinates** (spatial convolution of TX and RX apertures):
$$x_{\text{virt}}[m, k] = x_{\text{tx}}[m] + x_{\text{rx}}[k]$$

Reusing the **exact existing `32×1` RX plate** (`51.68 × 57.20 mm`, pitch $d = 1.49\text{ mm}$, active width
$32 d = 47.68\text{ mm}$, `1× rx-front-32` + `1× rx-adc-32`), placing **$M = 4$ PZT-4 TX strips** at pitch
$D_{\text{tx}} = 32 d = 47.68\text{ mm}$ (or **$30 d = 44.70\text{ mm}$** for a 2-element motion-sensing overlap, §3.2)
synthesizes a contiguous **`128`-element (`122` overlapped) virtual aperture** (`0.74°–0.78°` broadside):

```text
  FRONT FACE VIEW — 4 x 32 Horizontal MIMO (128 virtual ch, ~175 x 115 x 49 mm shell)

  ┌─────────┐        ┌─────────┐        ┌─────────┐        ┌─────────┐
  │  TX 0   │        │  TX 1   │        │  TX 2   │        │  TX 3   │  <- 4x PZT-4 strips (~20 mm tall)
  │ -71.5mm │        │ -23.8mm │        │ +23.8mm │        │ +71.5mm │     wide-tolerance pads, 1 SUS304 bar
  └─────────┘        └─────────┘        └─────────┘        └─────────┘
                         ┌───────────────────────┐
                         │   EXISTING 32x1 RX    │  <- ONLY precision pogo plate (51.7 x 57.2 mm)
                         │   50 mm tall (~2.8°)  │     1x rx-front-32 + 1x rx-adc-32 (unchanged!)
                         └───────────────────────┘

  Virtual aperture x_tx[m] + x_rx[k]:
  |====== TX0+RX ======|====== TX1+RX ======|====== TX2+RX ======|====== TX3+RX ======|
  -94.6 mm                                0 mm                                 +94.6 mm
                   128 contiguous virtual elements @ 1.49 mm -> 0.74° broadside!
```

### Why Mounting the TX Bar *Above* the 50 mm RX Plate Is Geometrically Mandatory

1. **Zero gap / zero grating lobes:** Inline left/right flanking of the RX bezel forces a `~64.6 mm` (`43.4 d`) TX
   separation across the RX borders (`2.0 mm`) and bezel walls (`2.7 mm`), leaving an 11-element hole in the middle of
   the virtual array (`−6` to `−8 dB` grating lobes). Placing the TX bar directly above the RX bezel achieves exact
   `47.68 mm` (`32 d`) or `44.70 mm` (`30 d`) spacing with zero mechanical collision.
2. **Even thinner two-way vertical slab:** A `20 mm` tall TX strip (`~7.0°` vertical) paired with the `50 mm` RX
   plate (`~2.8°` vertical) yields a combined two-way elevation beamwidth:
   $$\theta_{\text{el, 2-way}} \approx \frac{1}{\sqrt{1/2.8^2 + 1/7.0^2}} \approx \mathbf{2.6^\circ}$$
   preserving full `15–38 m` shallow-river reach while adding only `~25 mm` to shell height (`~115 mm`) and cutting
   shell width from **`240 mm`** (physical 128-ch) down to **`~175 mm`** (`4×32`) or **`~105 mm`** (`2×32`).
   Vertical bistatic parallax (`~36 mm` center-to-center Y offset) is `1.0°` at `2 m` and `< 0.2°` at `10 m`.
3. **Drastically relaxed mechanical tolerances:** Only the short `51.7 mm` RX plate uses `1.49 mm` pitch pogo pins
   (`36` pins vs `144` pins across `195 mm`, plain FDM `ASA` instead of `ASA-CF`). Each TX strip has a single wide
   `~2–3 mm` pad where `±0.15 mm` placement error (`0.05 λ`) calibrates out in one tank pass.

### Compact Variant: `2 × 32` MIMO (`62–64` Virtual Channels)

- Uses only `TX1` (`−22.35` or `−23.84 mm`) and `TX2` (`+22.35` or `+23.84 mm`) directly above the `51.7 mm` RX plate.
- Outer shell stays **`~105 × 115 × 49 mm`** (nearly identical to the 32-ch prototype!), yet delivers **`1.48°–1.53°`
  angular sharpness** (`~52 cm @ 20 m`, `2×` sharper than 32-ch) at **`12–18 fps`** even in plain TDM mode.

---

## 2. Underwater TX Multiplexing Physics (Why Sonar ≠ 77 GHz Radar)

In automotive radar ($c = 3\times 10^8\text{ m/s}$), a 4-TX sweep finishes in microseconds. **Underwater at `512 kHz`
in `4 °C` fresh water** ($c = 1,425\text{ m/s}$, $\lambda = 2.78\text{ mm}$), sound is `200,000×` slower:

- For `30 m` max range, one ping takes $T_{\text{PRI}} = \frac{2R}{c} = \mathbf{42\text{ ms}}$ (`28 ms` at `20 m`).
- Between consecutive pings, radial target velocity $v_r$ shifts echo phase by
  $\Delta\phi = \frac{4\pi v_r T_{\text{PRI}}}{\lambda}$.
- A **`180°` ($\pi$ rad) phase flip** (splitting the mainlobe into angle-shifted ghosts!) occurs at just:
  $$v_\pi = \frac{\lambda}{4\,T_{\text{PRI}}} = \frac{2.78\text{ mm}}{4 \times 0.042\text{ s}} = \mathbf{1.65\text{ cm/s}}$$

| Multiplexing Method | How TX0..TX3 Separate | Frame Rate (`20–30 m`) | Motion Smear | Range Detail ($\Delta r$) | Hardware Required | Verdict |
| --- | --- | :---: | :---: | :---: | --- | --- |
| **A. TDM-MIMO** *(sequential)* | Ping TX0 $\rightarrow$ TX1 $\rightarrow$ TX2 $\rightarrow$ TX3 | **6–9 fps** (`4×32`) / **12–18 fps** (`2×32`) | **Yes** above `~1 cm/s` *unless compensated* (§3) | `4.4 cm` (existing `ADS131M08`) | Existing `32-ch` RX + `4× MD1213` (or HV mux) | **Lowest-risk immediate path** on existing 4-layer boards |
| **B. CDM-MIMO** *(simultaneous codes)* | Up/down CHIRPs or Gold codes at once | **20–25 fps** | **Zero** | `4.4 cm`; TX isolation $= 10\log_{10}(\text{TBP}) \approx \mathbf{14\text{ dB}}$ | 4 independent TX drivers | **Rejected for stony rivers:** loud boulders (`+30 dB`) leak at `−14 dB` and bury salmon |
| **C. Wideband FDM-MIMO** *(power-unconstrained)* | **4 simultaneous non-overlapping `50–95 kHz` sub-bands** | **20–25 fps** | **Zero** (single-ping snapshot!) | **`~1.4 cm`** (`50 kHz`/TX) or **`~0.75 cm`** (`95 kHz`/TX) | `32-ch` fast RX (`2.5–5 MSPS`) + 1–3 composite TX/RX | **Best overall MIMO** now that power draw is unconstrained (§4) |

---

## 3. Path A: Making TDM-MIMO Work on Existing `ADS131M08` Hardware

If building MIMO directly on the already-routed `rx-front-32` + `rx-adc-32` (`32 kSPS`, `16.8 kHz` BW) boards, four
signal-processing measures control the `1.65 cm/s` velocity limit:

1. **Modulo-$2\pi$ phase alignment (no velocity unwrapping needed):**
   - Even when a `0.5 m/s` fish aliases `30×` in slow-time Doppler, multiplying TX $m$'s complex baseband by
     $e^{-j m (\Delta\phi \bmod 2\pi)}$ restores **100 % coherent phase alignment** across all 4 TX snapshots.
2. **Overlapped virtual elements (`30 d = 44.70 mm` TX spacing):**
   - Spacing TX strips by `30 d` instead of `32 d` gives **`122` virtual elements** (`0.78°`, nearly identical to
     `0.74°`) while placing **2 pairs of redundant virtual elements** at the exact same physical coordinate
     (`TX0 + RX30/31` coincides with `TX1 + RX0/1`, etc.).
   - Their conjugate product $z_{\text{TX1,RX0}} \cdot z^*_{\text{TX0,RX30}}$ directly measures $\Delta\phi \bmod 2\pi$
     per range bin with **zero dependence on target angle**.
3. **2-D `[TX × RX]` Doppler-autofocus bank (handles boulder + fish at the same range):**
   - When a static boulder ($\Delta\phi = 0$) and a cruising salmon ($\Delta\phi \ne 0$) occupy the exact same range
     bin, evaluate `8–16` trial phase slopes $\Delta\phi_p \in [-\pi, \pi)$ across the 4 TX blocks (cheap in FPGA or
     phone WASM):
     - $\Delta\phi = 0$ focuses **static boulders and holding Neris salmon** (which hold nearly stationary relative to
       the riverbed behind rocks!) at full `0.78°` sharpness.
     - Non-zero $\Delta\phi_p$ focuses moving fish; coherence-weighted combining suppresses cross-velocity ghosts.
4. **Dual-layer display overlay:**
   - Render **`4×32` TDM-MIMO (`6–9 fps`, `0.78°`)** as the sharp structure + holding-fish base layer.
   - Simultaneously run `SlowTimeDopplerEngine` (`fpga/fls_fpga/dsp/doppler_engine.py`) on **`1×32` single-TX**
     (`20 fps`, zero TDM smear) to paint sprinting fish and cast lures brightly on top.

*Remaining physical limit of TDM:* A fish sprinting radially at `1.5 m/s` moves `~17 cm` (`~3.8` range bins) across a
4-ping `112 ms` burst (at `20 m` range) and bends its body (5 Hz tail-beat decorrelation). `2×32` TDM (`56 ms` @ 20 m,
`1.48°`) cuts this in half; **Path B (FDM-MIMO)** eliminates it completely.

---

## 4. Path B (**FAVOURITE**): 100 % Open-Source, Zero-NDA `5×32` Wideband Simultaneous FDM-MIMO

Because Stake-head power draw (`12–16 W` from a 12 V LiFePO4 pack) is unconstrained and **no reuse of legacy boards
is required**, a clean-sheet **100 % open-source, zero-NDA, zero-Vivado** stack delivers **`128` virtual channels
(`0.74°`)**, **`~0.75–1.8 cm` range detail**, **`20–25 fps` with zero motion smear**, AND **true 3-D fish depth**
(§5.1) using **only `32` RX channels**:

### 4.1 Verified Zero-NDA, 100 % Open-Source Clean-Sheet Silicon Stack (Low-Cost `ADS7046/7057` vs `AFE5809`)

Because our `400–800 kHz` FDM-MIMO only requires **`2.0–3.0 MSPS`** direct sampling (not `65 MSPS` medical probes!),
tiny `1.5 × 1.5 mm` SPI SAR ADCs cut RX silicon cost by **50–65 %** while eliminating **all BGAs, all LVDS, and
8-layer POFV boards**:

| Subsystem | **Primary Budget Stack (`4×64` Try-Now, ZERO BGA / ZERO LVDS)** | **High-Integration Alternative (`AFE5809` BGA)** |
| --- | --- | --- |
| **RX ADCs (`64 ch` or `32 ch`)** | **`64× TI ADS7046IRUGR`** (`12-bit 3.0 MSPS` SE, `71.7 dB` SINAD @ 1 MHz, `$3.93` LCSC `C543003`, 726 stock $\rightarrow$ **`$251` for `64 ch`**; or `ADS7047` diff `$3.69` Mouser) — *or **`ADS7057IRUGR`** `14-bit 2.5 MSPS` (`77 dB` SINAD, `$7.22` LCSC `C2669902`)* | **`4× TI AFE5809ZCF`** (`32 ch`, `1.0 mm` BGA, `~$440`) or **`8×`** (`64 ch`, `~$880`): `0.75 nV/√Hz`, `14-bit 65 MSPS`, `40 dB` analog TGC + on-chip DDC |
| **RX Buffers / LNAs** | **`32× TI OPA2810IDR`** (`5 fA/√Hz` FET-input, `$4.48` Mouser) or **`32× OPA2356`** (`3 pA` CMOS, `200 MHz`, `~$1.50–$2.50`) + `$0.15` 1-bit `+20/+40 dB` stepped TGC switch — **directly drives €40 PVDF-on-PCB!** | Integrated inside `AFE5809` (still needs FET buffer if using PVDF) |
| **Digital Interface & PCB** | **Plain 4-layer JLCPCB PCB:** 1 shared `CS_N` + 1 shared `48–60 MHz` `SCLK` + **`64` plain CMOS `SDO` wires** (`66` pins total — **ZERO LVDS, ZERO BGA!**) | 8-layer JLCPCB Free-POFV, `16–32` LVDS pairs |
| **TX Drivers (`4–6 ch`)** | **`4–6× Microchip MD1213` (QFN-12) + `TC6320` (8-SOIC, `$2.87` DigiKey)** — `±100 V ±2 A`, ~$12–$18 total, **zero HV T/R switches!** | Same |
| **In-Head FPGA (100 % OSS)** | **Lattice `ECP5` (`LFE5U-45F` / `LFE5U-85F`)** — `Colorlight i9` (`~110` free CMOS I/Os!) or bare `caBGA381` / `ButterStick` — **100 % `Yosys + nextpnr-ecp5`** (zero Vivado!) | Same (`LFE5U-85F` for 32 LVDS pairs) |
| **Heavy DSP & UI (100 % OSS)** | **`1000BASE-T` UDP** (or USB 3.0) $\rightarrow$ **open-source C++20 / Rust / Vulkan / WebGPU** (`Pi 5` / `RK3588` / Android tablet) | Same |
| **Transducer & Cooling** | **Off-the-shelf `110 µm` PVDF-on-PCB (`64×1`, `~€40`)** + **`4×` narrowband PZT-4 strips (`~€80–€100`)** + flat CNC `6061-T6` Al rear lid (`~€25`) | Custom 1–3 composite flex cartridge (upgrade path if PVDF SNR is tight) |

*Total `64-ch` RX silicon cost (`64× ADS7046` + `32×` dual op-amps):* **`~€310–€370`** (cheaper than **`32-ch` `AFE5809`**!), or **`~€155–€185`** for `32-ch`.

### 4.2 Frequency Plan & Bandwidth

Using **PVDF-on-PCB RX** (`100 kHz–5 MHz` flat) or **1–3 piezocomposite** + `4–6` narrowband off-the-shelf PZT-4 TX strips:

| Option | Sub-Bands (Simultaneous LFM CHIRPs) | BW / TX | Range Detail ($\Delta r$) | 2-way `30 m` 4 °C Loss |
| --- | --- | ---: | ---: | ---: |
| **`4×64` Corner-Sym (*Active Try-Now*)** | `400–495`, `500–595`, `600–695`, `700–795 kHz` | **`95 kHz`** | **`0.75 cm`** + **3-D depth** + **4-freq color** | `61–69 dB` |
| **`5×64` Corner + Vernier TX** | `400–475`, `480–555`, `560–635`, `640–715`, `720–795 kHz` | `75 kHz` | **`0.95 cm`** + **wrap-free Vernier 3-D** | `61–69 dB` |
| **`6×32` Symmetric Hexagon** | `400–460`, `465–525`, `530–590`, `595–655`, `660–720`, `725–785 kHz` | `60 kHz` | **`1.19 cm`** + **Vernier 3-D + 2-target depth** | `61–69 dB` |

### 4.3 Signal Processing & Phase Stitching

1. **All `4–5` TX strips fire simultaneously** (`5×` independent NCO LFM CHIRPs in ECP5, 1 ping = full `128` virtual
   channels + `TX5` depth $\rightarrow$ **`20–25 fps`**, **zero motion smear** even on a `5 m/s` sprinting fish or
   vibrating pole!).
2. Each `AFE5809ZCF` digitizes 8 RX channels at `14-bit 20–40 MSPS`, optionally runs its **on-chip digital I/Q
   demodulator + FIR decimator** centered on the `~560 kHz` band (`~250–400 kHz` complex passband), and streams over
   `16` relaxed LVDS pairs into the `ECP5` FPGA.
3. The `ECP5` (or the open-source host over `1000BASE-T` UDP) separates the `4–5` sub-bands via sharp digital bandpass
   + matched CHIRP filters (`> 50 dB` inter-band isolation).
4. **Deterministic range-phase alignment:** Because TX $m$ sits at center frequency $f_m = f_0 + \Delta f_m$, target
   range $R$ introduces a known phase shift $\phi_{\text{fdm}}(m, R) = \frac{4\pi \Delta f_m R}{c}$. Multiplying
   sub-band $m$ by $e^{-j\phi_{\text{fdm}}(m, R)}$ per range bin coherently stitches all `128` virtual channels before
   beamforming (accounting for exact $\lambda_m$ scaling across sub-bands, which also suppresses narrowband speckle).
5. **Power & runtime (est.):** `4× AFE5809` (`~5 W`) + `5×` TX (`~2–3 W`) + `ECP5` (`~1.5–2 W`) + `Wi-Fi 6` AP
   (`~4 W`) = **`~12–16 W` total** $\rightarrow$ **`12–16 h`** on a 12 V 15 Ah (`192 Wh`, ~1.5 kg) LiFePO4 pack.

---

## 5. Adding the Depth Dimension (True 3-D): 5th-TX Interferometry & Elevation MIMO

### 5.1 5th-TX Interferometric Depth Estimation (`3-D` MTI-Interferometry)

Adding a **5th TX strip (`TX5`)** vertically offset from the horizontal TX bar by baseline $B_y$ turns the 2-D
horizontal Perspective fan into a **true 3-D `(range, azimuth, depth)` fish tracker** using interferometric elevation
estimation (the same principle used in interferometric multibeam bathymetries and radar elevation monopulse).

Because the `32×1` RX array is shared, only the **one-way TX path** differs between a top TX and `TX5`:
$$\Delta\phi_y = \frac{2\pi}{\lambda}\,B_y \sin\psi \quad \Longrightarrow \quad z_{\text{fish}} = R \sin(\psi + \psi_{\text{IMU}})$$
where $\psi$ is the target elevation angle relative to the head and $\psi_{\text{IMU}}$ is live pitch from
`ICM-42688-P` (`±0.1°`). Phase wraps ($\pm 180^\circ$) beyond $\psi_{\max} = \pm\arcsin(\lambda / (2 B_y))$, which
determines the optimal placement of `TX5` against the `50 mm` RX slab (`±1.4°`, `2.8°` total; $\lambda = 2.78\text{ mm}$
at `512 kHz`, `4 °C`):

| 5th TX Placement | Vertical Baseline $B_y$ | Unambiguous Window ($\psi_{\max}$) | Depth Precision @ `20 m` (`SNR 10–20 dB`) | Wrap Risk Inside `2.8°` Slab | Shell Height |
| --- | :---: | :---: | :---: | --- | :---: |
| **Option A: `TX5` directly *below* RX** *(symmetric straddle: `y = +40` & `y = −40 mm`)* | **`80 mm`** | **`±1.00°`** (`±35 cm @ 20 m`) | **`±0.8–2.5 cm`** *(Cramér-Rao, est.)* | Wraps in outer `1.0°..1.4°` wings (requires multi-freq or surface/bed unwrapping) | `~140 mm` (+25 mm) |
| **Option B: `TX5` *beside* RX at `y = 0`** *(current baseline TX slot, paired w/ `TX2` at `y = +40 mm`)* | **`40 mm`** | **`±1.99°`** (`±70 cm @ 20 m`) | **`±1.6–5.0 cm`** *(Cramér-Rao, est.)* | **Zero wrapping** across the entire `2.8°` beam + `−6 dB` shoulders | **`~115 mm`** (zero height added) |

```text
  OPTION B (Zero-wrap B_y = 40 mm, same 115 mm height)     OPTION A (Symmetric B_y = 80 mm, 2x sharper, wraps > ±1°)

  [TX0]     [TX1]     [TX2]     [TX3]   (y = +40 mm)       [TX0]     [TX1]     [TX2]     [TX3]   (y = +40 mm)
            ┌──────────────┐ [TX5]      (y = 0 mm)                   ┌──────────────┐            (y = 0 mm)
            │   32x1 RX    │  ^-- B_y = 40 mm                        │   32x1 RX    │
            └──────────────┘      (±2.0° wrap-free!)                 └──────────────┘
                                                                          [TX5]                  (y = -40 mm)
```

*Note on Option B:* `TX5`'s known horizontal offset $\Delta x$ from `TX2` contributes a deterministic azimuth phase
$\frac{2\pi}{\lambda}\Delta x\sin\theta$ that cancels identically at every formed beam angle $\theta$.

#### Three Mandatory Rules for Reliable River Depth Measurement

1. **Fire `TX5` simultaneously via 5-band FDM-MIMO (not slow TDM):** In sequential TDM (`42 ms` between pings), even
   a `1.65 cm/s` radial fish drift adds `180°` of Doppler phase and corrupts depth (a 3-ping `TX_top → TX5 → TX_top`
   sandwich only partially cancels constant velocity). In **Wideband FDM-MIMO** (`5 × 40 kHz` across `450–670 kHz`,
   still `~1.8 cm` range detail, or `5 × 75 kHz` across `400–800 kHz`), `TX5` fires in the **exact same ping** $\rightarrow$
   **zero velocity corruption on depth**.
2. **Compute interferometric phase *after* MTI clutter cancellation:** Raw interferometry measures the power-weighted
   centroid depth inside a `(range, azimuth)` cell, so a boulder directly beneath a salmon biases raw phase. Computing
   $$\Delta\phi_{y,\text{fish}} = \arg\!\left(z_{\text{MTI,top}} \cdot z^*_{\text{MTI,5}}\right)$$
   subtracts out stationary boulders first, yielding an **unbiased `±2–5 cm` depth reading for moving fish directly
   over stones**—enabling depth color-coding (bottom barbel/salmon vs mid-water salmon vs surface asp) on the live fan.
3. **Depth FOV stays inside the illuminated slab:** At `10 / 20 / 30 m`, the `2.8°` slab spans `~0.5 / 1.0 / 1.5 m`
   vertically—covering nearly the entire Neris water column beyond `15 m` while rejecting surface/bottom multipath.

### 5.2 Symmetric `6-TX` Hexagon Architecture (*Recommended Symmetric 3-D Geometry*)

Instead of an asymmetric 5th TX (or coupled 4-TX stagger), placing **6 TX strips in exact 4-way X & Y mirror
symmetry** around the centered `32×1` RX plate unlocks five simultaneous acoustic superpowers:

```text
  SYMMETRIC 6-TX HEXAGON (Exact X & Y Mirror Symmetry around (0, 0); ~175 x 135 x 48 mm)

                  [TX_TL]           [TX_TR]           y = +40.0 mm  (x = -23.84, +23.84 mm)
     [TX_L]     ┌───────────────────────────┐  [TX_R] y =   0.0 mm  (x = -71.52, +71.52 mm)
                │        32 x 1 RX          │
                │    50 mm tall (~2.8°)     │
                └───────────────────────────┘
                  [TX_BL]           [TX_BR]           y = -40.0 mm  (x = -23.84, +23.84 mm)
```

1. **Zero azimuth–elevation coupling (exact `y = 0` virtual line):** Because `TX_TL` & `TX_BL` share `x = −23.84 mm`
   and `TX_TR` & `TX_BR` share `x = +23.84 mm`, their pairwise sums `(TX_TL + TX_BL)` and `(TX_TR + TX_BR)` sit dead
   on `y = 0` alongside `TX_L` and `TX_R` $\rightarrow$ **128 contiguous virtual elements on one straight line** with
   zero elevation-induced azimuth ghosts!
2. **Wrap-free Vernier 3-D depth (`±0.55 cm @ 20 m`, est.):**
   - Coarse baseline $B_{y,1} = 40\text{ mm}$ (`(TX_TL, TX_TR)` vs `(TX_L, TX_R)`) gives a **100 % wrap-free `±2.0°`
     estimate** locking the integer wrap cycle.
   - Two independent fine baselines $B_{y,2} = 80\text{ mm}$ (`TX_TL ↔ TX_BL` and `TX_TR ↔ TX_BR`, both $\Delta x = 0$)
     average to cut noise by $\sqrt{2}$ $\rightarrow$ **`±0.55–1.8 cm` depth precision at `20 m`** (`SNR 10–20 dB`).
3. **2-Target vertical separation (stationary salmon *directly above* a boulder!):** With **3 vertical phase centers**
   (`y = +40, 0, −40 mm` = 2 elevation degrees of freedom), a 3-element vertical MUSIC/ESPRIT/2-source fit resolves
   **two distinct depths in the same `(range, azimuth)` pixel**—separating even a **motionless holding salmon**
   hovering `25 cm` above a stony bottom without relying on MTI!
4. **3-D "Sniper Crosshair" in Forward mode (`90°` flip):** When rotated `90°` into Vertical Forward mode, the
   `128`-ch aperture images **range × depth** (`0.74°`), while the `80 mm` symmetric baseline becomes **horizontal**—
   giving every fish an **exact LEFT/RIGHT offset (`±1 cm @ 20 m`)**! Commercial Forward live sonars (`20°` = `7 m`
   wide at `20 m`) have zero left/right position inside the beam.
5. **Electronic `±1.4°` vertical fine-trim & `−26 dB` vertical sidelobes:** Phasing `(TX_TL, TX_TR)` against
   `(TX_BL, TX_BR)` slightly steers illumination toward surface (asp) or bottom (barbel/salmon) without touching the
   pole and cuts vertical surface/bottom sidelobes in half.

### 5.3 Three Next-Level Acoustic Breakthroughs Unlocked for Free by `6`-Band FDM-MIMO

Because the `6`-band FDM-MIMO head already transmits across nearly a **2:1 frequency octave (`400–785 kHz`)** in
every single ping, three major capabilities fall out in **pure software** with zero extra hardware:

1. **Dual-Subband Vernier Unwrapped True Velocity (Breaks the `1.65 cm/s` Underwater Doppler Wall!):**
   - Single-frequency `512 kHz` sonar wraps slow-time Doppler at `±1.65 cm/s` (`40 ms` PRI).
   - Comparing ping-to-ping phase shift between two frequency slices separated by $\Delta f = 10\text{ kHz}$ (even two
     halves of ONE `60 kHz` CHIRP!) yields a synthetic beat wavelength $\lambda_{\text{beat}} = c/\Delta f =
     \mathbf{142.5\text{ mm}}$ $\rightarrow$ **completely unwrapped radial velocity up to `±0.90 m/s`** (`±2.0 m/s` at
     `20 ms` PRI!), then fine-locked by the `512 kHz` carrier phase to **`±0.1 mm/s` precision!**
   - Displays **true fish swimming speed & direction** (upstream run vs downstream drift) plus **live river current**.
2. **Multi-Frequency "Acoustic Color" Fish-Species & Size Spectrometer (Simrad EK80 Method):**
   - Standard single-frequency live sonars are monochrome. Here, every pixel is simultaneously illuminated at **6
     distinct acoustic frequencies (`400 → 785 kHz`)**, exposing its wideband frequency response $S_v(f)$:
     - **Silt / micro-bubbles / plankton (`ka ≪ 1`, Rayleigh):** Echo rises steeply with frequency ($\propto f^4$,
       **`+11 dB`** brighter at `755 kHz` than `430 kHz`).
     - **Boulders / gravel bed (`ka ≫ 1`, geometric):** Nearly flat slope (`~0 dB`).
     - **Large salmon swim bladder:** Distinct Mie/interference spectral notches whose spacing $\Delta f \approx
       c / (2 d_{\text{bladder}})$ scales with **fish girth/size** and contrasts sharply against baitfish clouds.
   - Enables **"RGB Acoustic Color" rendering:** visually separates **bubbles/silt vs boulders vs baitfish vs trophy
     salmon** mathematically, not by guesswork!
3. **In-River Self-Calibration & Boulder Autofocus (Eliminates Calibration Tank!):**
   - **Direct water-face boot cal:** Firing `TX_TL..TX_R` at low `5 Vpp` drive lets the direct `~40 mm` (`~28 µs`)
     water-face arrival hit all `32` RX elements—automatically measuring **per-channel piezo/AFE phase & gain** AND
     **direct acoustic speed of sound $c(T)$** (`±0.1 m/s`, beating any NTC thermistor!) on every power-up.
   - **Riverbed Boulder PGA (Phase Gradient Autofocus):** Stationary bright Neris stones act as natural point beacons;
     a lightweight SAR autofocus pass on 3–5 rocks locks all 6 TX relative phases and the `B_y = 80 mm` horizontal
     zero-plane right in the river.

### 5.4 Full Elevation MIMO Option (`3 × 1` Vertical TX for Electronic 3-D Tilt)

Whereas §5.1–§5.2 measure depth *inside* a fixed `2.8°` slab, wider electronic vertical steering (eliminating `±0.5°`
manual pole-levelling) uses a shorter **`16.7 mm` tall `32×1` RX plate** (`8.4°` vertical FOV) + **3 stacked
`16.7 mm` TX strips** (`50 mm` total height $\rightarrow$ `2.8°` vertical resolution) to form **3 simultaneous
`2.8°` depth slabs** (`Bottom / Mid / Surface`) from a rough `±3°`-levelled pole (`7–8 fps` full 3-D when combined
with horizontal FDM).

---

## 6. Clean-Sheet Mechanical Upgrades for Symmetric `6×32` FDM-MIMO

Designing clean-sheet for `1.5–1.9 m/s` stony Neris current removes the hardest mechanical failure modes of the
legacy baseline (`docs/mechanical-fixing.md`):

### 6.1 Eliminate Pogo Pins & `0.05 mm` Shims → Plug-In Flex-Tailed Acoustic Cartridge
- Have the piezo vendor bond a **36-pin polyimide flex tail** (`60–80 °C` low-temp ACF/conductive-epoxy cure, far
  below PZT depolarization) to the `52 mm` 1–3 composite RX plate + simple 2-pin flex leads to the `6` TX strips,
  plugging into **ZIF/FFC or `Samtec` connectors** on the `AFE5809` PCB.
- Pot all `6` TX strips + `1` RX plate onto one **laser-cut `3 mm` datum carrier plate (`±0.03 mm` symmetry)** as a
  single **field-swappable front acoustic cartridge** (6 bolts + 2 flex plugs; swap a rock-damaged cartridge or change
  frequency band in 2 minutes).
- **Acoustic decoupling & backing (mandatory for simultaneous FDM):** Surround every TX strip and the RX plate with a
  **`1.5–2.0 mm` soft Shore-A 30–50 PU decoupling moat** (`> 50 dB` structural isolation) and back them with **`4–5 mm`
  syntactic hollow-glass-microsphere PU foam** (`Z ≈ 0.6 MRayl`, pushes `> 85 %` of TX energy forward while supporting
  30 m hydrostatic pressure across 100 % of the ceramic with zero bending stress).

### 6.2 Enclosure Trade-Off: Hybrid Own-3D-Printed ASA + CNC Al Cooling Lid vs Full CNC Al Unibody

| Option | Construction & Est. Cost | Cooling (`12–16 W`) | TX→RX Acoustic Damping | Seal & Iteration Speed |
| --- | --- | --- | --- | --- |
| **Hybrid *(Recommended DIY Sweet Spot)*** | **Own-printed streamlined ASA / ASA-CF front hydrofoil shell** (€5 filament) + **flat `4 mm` CNC `6061-T6` anodized Al rear cooling lid** (~€25 JLCCNC) + **`3 mm` laser-cut datum plate** (~€15) = **~€45 total** | **Excellent:** `4× AFE5809`, `6×` TX & `ECP5` pad-coupled (`3–5 W/m·K`) straight to rear water-cooled Al plate (`< 35 °C`) | **Superior!** Printed ASA (`Z ≈ 2.4 MRayl`, high loss) naturally damps structural TX→RX ringing **`~20 dB` better** than high-$Q$ aluminum! | Fast free overnight hydrofoil iteration; axial face O-ring against flat Al lid (easier than deep wet-sanded bores); `5–10 m` rated |
| **Full CNC `6061-T6` Al Unibody** | 2-piece CNC anodized `6061-T6` clamshell + lid (`175×135×48 mm`) = **~€130–€220** (JLCCNC) | **Excellent** (entire shell is heatsink + built-in EMI Faraday cage) | **Requires thick soft-PU moats** (Al rings at `6,300 m/s` if TX touches metal!) | Effortless `Ra 1.6 µm` O-ring grooves right off mill (`30–50 m` seal, zero sanding/epoxy); slower/pricier to revise shape |

### 6.3 Neris Current Hydrodynamics & Field Ergonomics
1. **Streamline the `±X` ends (NOT just front-to-back!):** In Perspective mode pointing *across* the Neris, the
   `1.5–1.9 m/s` current strikes the **`±X` side (`48 × 135 mm`) broadside** and flows along the `175 mm` face.
   Adding tapered **`±X` torpedo/wing nosecones** (printed directly into the ASA shell!) cuts cross-river drag by
   **`~60–70 %`** and eliminates `~3 Hz` Kármán vortex pole strumming.
2. **Self-locking worm-gear / fine-leadscrew tilt (`0.1°` steps) + `0°/90°` quick-flip detent + passive trim fin:**
   - Captive `M6×0.75` leadscrew or compact stainless worm gear never slips in fast current; spring-loaded `0°/90°`
     pin flips Perspective $\leftrightarrow$ Forward in 2 seconds with cold/wet hands.
   - A small **passive horizontal tail fin** behind the pole clamp uses river current to automatically damp pole
     vibration and pull the head level, while a hardened stainless stake spike bites into Neris gravel without twist.
3. **Detachable IP68 Gigabit bulkhead** (`Amphenol LTW X-Lok` / `Weipu`, or `30 cm` ruggedized PUR whip + above-water
   IP68 coupler) so a rock-damaged Cat6 cable swaps in 10 seconds and the head packs cleanly into a small case.

### 6.4 Off-the-Shelf Piezo & Donor Salvage Strategy (Zero Custom Piezo RFQ for Prototyping!)

Because each TX strip in **6-band FDM-MIMO** transmits only ONE narrow **`40–60 kHz` sub-band (`~10 %` fractional BW,
$Q \le 10$)**, you do **not** need expensive custom wideband 1–3 piezocomposite for prototyping:

1. **TX (`6×` narrowband off-the-shelf solid PZT-4 strips, `~€100–€150` total):**
   - Pick `6` off-the-shelf solid PZT-4 strips tuned across `440–740 kHz` (one per FDM channel):
     - **Zibo Yuhai (Alibaba):** off-the-shelf *"PZT-4 Strip with Low Dielectric Loss for Side Scan Sonar"* (`$10–$25`
       each, MOQ 1).
     - **Steminc (`steminc.com`):** stock thickness-mode plates wet-sliced with a `0.3 mm` diamond lapidary blade
       (kept wet/cool to prevent depolarization): `SMPL45W45T5411` (`440 kHz`, `$26`), `SMPL45W45T35411` (`590 kHz`,
       `$40`), `SMPL20W15T3R111` (`710 kHz`, `$26` / 2 pcs).
     - **Day-1 bench TX projector:** a generic `455/800 kHz` marine side-scan transducer (`~$82` Alibaba) or cable-cut
       used Garmin GT52 / Lowrance TripleShot (`€30–€60` eBay) provides a factory-matched `455 kHz` PZT-4 bar on Day 1.
2. **RX (`32×1` or `64×1` off-the-shelf `110 µm` PVDF-on-PCB, `~€40–€60`, `docs/decisions/0019-pcb-defined-arrays.md`):**
   - Glue ONE uncut sheet of off-the-shelf **`110 µm` metallized PVDF film** (`TE Connectivity` `11031469-00` /
     `11027196-00` or PolyK/PiezoTech cut sheet) directly onto a €5 JLCPCB board whose front copper traces *are* the
     `32` (or `64`) array elements.
   - **Zero custom vendor, zero dicing, zero matching layer, zero pogo pins, zero flex tails!** PVDF ($Z \approx
     3.9\text{ MRayl}$) naturally matches water ($1.48\text{ MRayl}$) with **flat wideband response across
     `100 kHz–5 MHz`**—tailor-made for simultaneous `400–785 kHz` FDM receive (and PVDF never transmits here).
   - **Mandatory buffer:** Because a `110 µm` PVDF element is `~74 pF` (`4.3 kΩ @ 500 kHz`) and `~10–20 dB` quieter
     than resonant PZT (`docs/acoustics.md` §13), place low-current-noise CMOS/JFET unity-gain buffers (`< 10 fA/√Hz`,
     e.g., `OPA2355`/`OPA2810`/`ADA4817`) right behind each pad before `AFE5809`. Upgrade *only* the plug-in RX
     cartridge to custom 1–3 composite later if Gate G1 river SNR needs extra margin past `25–35 m`.
3. **Donor electronics salvage (what works vs traps to avoid):**
   - **Worth salvaging:** `2012+` Mindray/Chison/Contec ultrasound frontend boards on eBay (`€90–€250`) *only* for
     easy-to-pull **QFN/TQFP** parts (`AD9273` TQFP, `AD8334`/`STHV800`/`HV7351` QFN, `MD1213`/`TC6320`, HV
     transformers, micro-coax harnesses), plus mass-produced consumer boards (`Cudy TR3000`, `Colorlight i9`).
   - **Avoid (traps):** pulling used BGAs (reballing + moisture popcorning + undocumented custom ASICs on pre-2010
     GE/Philips boards), used `2–5 MHz` medical probes (`> 2.5 dB/m` absorption = blind past `5 m` in Neris + `12°`
     wide vertical beam), `$1,900–$4,500` NDT probes (steel-matched), potted broken LiveScope `LVS32`/`LVS34` heads
     (un-potting destroys ceramic), and `40 kHz` cleaner piezos ($\lambda = 37\text{ mm}$).

### 6.5 Selected Configuration: `4×64` Corner-Symmetric (*Active Try-Now*) vs `6×32` vs `6×64`

```text
  4 x 64 CORNER-SYMMETRIC (ACTIVE TRY-NOW: 128 virtual ch, ONLY ~125 x 135 mm shell!)

              [TX_TL]                   [TX_TR]      y = +40.0 mm (x = -47.68, +47.68 mm)
             ┌─────────────────────────────────┐
             │    64 x 1 RX (95.4 x 50 mm)     │     y =   0.0 mm (PVDF-on-PCB or 1-3 comp.)
             │    64x ADS7046 (0 BGA, 0 LVDS)  │     +3 dB RX SNR, 4-layer JLCPCB!
             └─────────────────────────────────┘
              [TX_BL]                   [TX_BR]      y = -40.0 mm (x = -47.68, +47.68 mm)
```

| Config | Virtual Ch (`θ−3dB`) | Head Width | FDM Bands & Range ($\Delta r$) | RX Electronics & FPGA | Verdict for Neris Wading |
| --- | :---: | :---: | :---: | --- | --- |
| **`4×64` Corner-Sym (*Active Try-Now*)** | **`128`** (`0.74°`) | **`~125 mm`** *(50 mm narrower!)* | **`4 × 95 kHz` (`0.75 cm`!)**; `80 mm` sym. 3-D depth (in-band Vernier unwrap, or optional 5th `y=0` TX) | **`64× ADS7046` + `32×` op-amps (`~€340`, 0 BGA, 0 LVDS, 4L)** + `ECP5` (`66` CMOS pins) | **TRY NOW:** smallest drag, sharpest `0.75 cm` range, `+3 dB` PVDF SNR, cheapest 4-layer zero-BGA build! |
| **`6×32` Hexagon** *(Alt)* | `128` (`0.74°`) | `~175 mm` | `6 × 60 kHz` (`1.19 cm`) + 3-level Vernier & 2-target depth | `32× ADS7046/7057` (`~€170–€270`) or `4× AFE5809` (`~€440`) | Fallback if `32` RX channels preferred over `64` |
| **`6×64` Hexagon** | `256` (`0.37°`) | `~310 mm` *(giant paddle)* | `6 × 60 kHz` (`1.19 cm`) | `64× ADS7046` or `8× AFE5809` | **Skip for wading:** excessive `1.9 m/s` drag & `52 m` extreme near-field sensitivity |

*Modular PCB strategy:* Build **one `32-ch` (`32× ADS7046` + `16× OPA2810/2356`, 4-layer) RX module** and place
**two side-by-side** behind the `95.4 × 50 mm` PVDF-on-PCB (or 1–3 composite) face for **`4×64`**—giving a low-cost
32-ch bench bring-up path on card #1 before populating card #2!

---

## 7. Concrete Comparison: Baseline vs **`4×64` Active Try-Now (`ADS7046`)** vs `6×32` (`AFE5809`)

| Subsystem | Physical 128-ch Baseline | **`4×64` Corner-Sym FDM (*ACTIVE TRY-NOW*)** | `6×32` Hexagon FDM (`AFE5809` Alt) |
| --- | --- | --- | --- |
| **Angular sharpness (`−3 dB`)** | `0.74°` (`26 cm @ 20 m`) | **`0.74°`** (`26 cm @ 20 m`, exact `y = 0` virtual line!) | `0.74°` (`26 cm @ 20 m`) |
| **Range detail ($\Delta r$)** | `4.4 cm` | **`0.75 cm`** (`4 × 95 kHz` across `400–795 kHz`!) | `1.19 cm` (`6 × 60 kHz`) |
| **3-D Position (`Persp` & `Fwd`)** | 2-D only | **True 3-D!** `B_y = 80 mm` (`±0.55–1.8 cm @ 20 m`, in-band Vernier unwrap or opt. `TX5` at `y = 0`) + **Forward L/R crosshair** | Same + 3-level 2-target vertical separation |
| **Velocity & Acoustic Color** | Wrapped MTI (`1.65 cm/s`) | **Unwrapped `±0.9–2.0 m/s` true velocity** + **4-band Acoustic Color** (silt vs rock vs bait vs salmon) | Same (6-band Acoustic Color) |
| **RX Silicon & Interconnect** | 4× discrete pairs + `195 mm` (`144` pogos) | **`64× TI ADS7046` + `32× OPA2810/2356`** (`~€340`, **0 BGA, 0 LVDS, 4L PCB**) + **`110 µm` PVDF-on-PCB (`~€40`, 0 pogos!)** | `4× TI AFE5809ZCF` (`~€440`, `1.0 mm` BGA, `16` LVDS, 8L POFV) + flex cartridge |
| **TX Silicon & Strips** | 1× PZT-4 strip + 1× `MD1213` | **`4×` off-the-shelf PZT-4 strips (`~€80–€100`)** + **`4× MD1213 + TC6320`** (`±100 V`, ~$12, zero T/R switches!) | `6×` PZT-4 strips + `6× MD1213 + TC6320` (~$18) |
| **FPGA & Host (100 % OSS)** | `Colorlight i9` (`ECP5`, OSS) | **Lattice `ECP5` (`LFE5U-45F/85F`, `66` CMOS pins, 100 % `Yosys/nextpnr`)** $\rightarrow$ `1000BASE-T` UDP to open C++20/Vulkan host | Same (`16` LVDS pins) |
| **Outer shell & Cooling** | `240 × 88 × 49 mm` (`ASA-CF`) | **`~125 × 135 × 48 mm` Hybrid:** Own-printed `±X`-faired ASA + `€25` flat CNC Al rear lid | `~175 × 135 × 48 mm` Hybrid ASA + Al lid |
| **Est. Head + Pod BOM (ex-VAT)** | ~€1,650–€2,300 | **~€750–€1,100** *(est., PVDF + off-the-shelf PZT-4 + `ADS7046`!)* | ~€1,250–€1,700 *(est.)* |
| **Total System Power (est.)** | ~6–7.5 W | **~8–12 W** (`16–24 h` on 192 Wh LiFePO4!) | ~12–17 W (`11–16 h`) |

---

## 8. Phase-0 Simulation & Verification Plan (Zero Hardware Spend)

Validate the active **`4×64` Corner-Symmetric Wideband FDM-MIMO (`ADS7046` + PVDF-on-PCB)** architecture first:
1. Extend `BistaticFresnelFftBeamformer` (`dsp/src/fresnel_beamformer.cpp`) with exact bistatic TX+RX coordinates
   $(x_{\text{tx}}[m], y_{\text{tx}}[m], x_{\text{rx}}[k])$ and `4 × 95 kHz` FDM sub-band phase stitching
   ($e^{-j\frac{4\pi\Delta f_m R}{c}}$).
2. Simulate a `75 cm` Neris salmon behind/above static boulders at `15–25 m` across `0.0`, `0.4`, and `1.5 m/s`
   (with `5 Hz` tail-beat) plus suspended silt/bubble clouds, including realistic **`110 µm` PVDF-on-PCB + `OPA2810` +
   `12-bit ADS7046` (vs `14-bit ADS7057`)** noise floor & quantization.
3. Verify **`4×64` Corner-Symmetric `B_y = 80 mm` 3-D depth** (testing in-band CHIRP phase-slope unwrapping across
   `95 kHz` vs adding a 5th `y = 0` Vernier TX strip) AND **`90°` Forward-mode left/right crosshair**.
4. Verify **dual-subband unwrapped velocity (`±0.9–2.0 m/s`)**, **4-band $S_v(f)$ acoustic-color separation**, and
   **direct-path + boulder PGA self-calibration** under `±0.2 mm` synthetic assembly errors.

---

## 9. Verified Zero-NDA Component & Toolchain Sources

- TI `ADS7046IRUGR` (`12-bit 3.0 MSPS` SE, LCSC `C543003`), `ADS7047IRUGR` (diff, Mouser), `ADS7057IRUGR` (`14-bit 2.5 MSPS`, LCSC `C2669902`):
  https://www.lcsc.com/product-detail/C543003.html and https://www.lcsc.com/product-detail/C2669902.html
- TI `OPA2810` (`5 fA/√Hz` FET-input dual op-amp) & `OPA2356` (`200 MHz` CMOS dual op-amp):
  https://www.ti.com/product/OPA2810 and https://www.ti.com/product/OPA2356
- TI `AFE5809ZCF` full public datasheet (`SLOS738E`, complete SPI register map & on-chip digital I/Q demodulator):
  https://www.ti.com/lit/ds/symlink/afe5809.pdf · LCSC `C1554463`
- ADI `AD9273` (`100-TQFP` zero-BGA octal ultrasound AFE, full public datasheet): https://www.analog.com/en/products/ad9273.html
- Microchip `MD1213` + `TC6320` (`±100 V ±2 A` pulser, full public app note `AN-H53`): https://ww1.microchip.com/downloads/en/Appnotes/AN-H53.pdf
- Lattice `ECP5` datasheet (`LVDS` RX & DSPs) & open-source `ButterStick` (CERN OHL v1.2):
  https://www.latticesemi.com/en/Products/FPGAandCPLD/ECP5 and https://github.com/butterstick-fpga/butterstick-hardware
- JLCPCB Free Via-in-Pad POFV (6–20 layers): https://jlcpcb.com/news/free-via-in-pad-6-20-layer-pcbs-pofv
- Off-the-shelf PZT & PVDF sources: Steminc (`SMPL45W45T5411`, `SMPL45W45T35411`, `SMPL20W15T3R111`, https://www.steminc.com/PZT/en/piezo-plate), TE Connectivity `110 µm` PVDF sheets (`11031469-00`, https://www.te.com/en/product-CAT-PFS0003.html), and Zibo Yuhai PZT-4 side-scan strips (Alibaba)
