# Repurposed & Off-the-Shelf Piezo Hardware Reference (Photos & Sources)

Verified product and teardown photo links for building the **`4×64` Corner-Symmetric FDM-MIMO** acoustic front
(ADR-0039, `docs/mimo-virtual-array.md` §6.4) **without a custom piezo vendor RFQ**.

## 1. Repurposed Marine Side-Scan Transducer Bars (Day-1 Bench TX Projectors)

Factory marine `455/800 kHz` side-scan transducers already contain matched, waterproofed PZT-4 strips tuned right
inside our `400–795 kHz` FDM-MIMO band (`€30–€80` used/cable-cut on eBay):

| Source / Donor | What the Photos Show | How to Repurpose for `4×64` | Verified Link |
| --- | --- | --- | --- |
| **Garmin GCV 10 Clear-Cast SideVü/DownVü Teardown (Panbo)** | Transparent epoxy casting revealing the **3 long silvery PZT-4 piezo bar arrays** (`455/800 kHz`), shading pattern, and temp sensor | Shows exact internal geometry of commercial `455/800 kHz` PZT bars; use a cable-cut used Garmin `GT52HW-TM` (`425–485` & `790–850 kHz`) as a Day-1 bench TX bar | https://panbo.com/garmins-gcv-10-downvusidevu-a-serious-new-weapon-in-the-sonar-war/ |
| **Garmin `GT52HW-TM` (`455/800 kHz` CHIRP SideVü/DownVü)** | Product photo & 12-pin transducer housing containing two `455/800 kHz` SideVü bars + one DownVü bar (`350 W` each) | Wire directly to `MD1213 + TC6320` on the bench (verify resonant impedance on NanoVNA first; `~€30–€60` cable-cut eBay) | https://www.garmin.com/en-US/p/530291/ |
| **Lowrance `TripleShot` Skimmer (`455/800 kHz`)** | External housing & mounting geometry (`$177` new, `€35–€60` used) | Same `455/800 kHz` SideScan + DownScan bars for Day-1 tank TX tests | https://www.lowrance.com/products/transducers/tripleshot-skimmer-xdcr/ |
| **Humminbird `XM 9 20 MSI T` MEGA Dissection (SideImagingSoft)** | Dissected internal photos showing **two parallel side-scan PZT bars** (`455/800 kHz` + thin `1200 kHz`, `110 mm` long) and screw-mounted assembly | Confirms how commercial heads pair parallel multi-frequency PZT bars with acoustic isolation | http://forums.sideimagingsoft.com/index.php?topic=10052.0 |

## 2. Off-the-Shelf PZT-4 TX Strips (`4×` Narrowband `400–795 kHz`, Zero Custom RFQ)

Because each corner TX in `4×64` FDM-MIMO only needs one `95 kHz` sub-band (`447.5 / 547.5 / 647.5 / 747.5 kHz`),
stock solid **PZT-4 (Navy I)** plates wet-sliced to `1.5 × 20 mm` strips (`~€80–€120` total) work directly:

| Vendor & Part | What the Photos Show | Role in `4×64` FDM-MIMO | Verified Link |
| --- | --- | --- | --- |
| **Steminc Stock PZT-4 Ceramic Plates** (`SMPL45W45T5411` `440 kHz`, `SMPL45W45T35411` `590 kHz`, `SMPL20W15T3R111` `710 kHz`) | Product photos of silver-electroded stock thickness-mode PZT plates (`$26–$40`/pc, MOQ 1) | Wet-slice (`0.3 mm` diamond lapidary blade, water-cooled) into `4×` `1.5 × 20 mm` corner TX strips + optional 5th `y = 0` Vernier strip | https://steminc.com/PZT/en/piezo-plate |
| **Zibo Yuhai PZT-4 Sonar Strips (`PZT-41`)** | Product photos of machined PZT-4 hard-ceramic rectangular/trapezoidal hydrophone & side-scan strips (MOQ 1–10) | Order 4 strips pre-cut to thickness for `447.5 / 547.5 / 647.5 / 747.5 kHz` (`~3.1–4.8 mm` thick) | https://www.yhpiezo.com/aboutus/23612.html |

## 3. Off-the-Shelf `110 µm` Metallized PVDF Film (`64×1` RX-on-PCB, Zero Dicing)

| Vendor & Part | What the Photos & Drawings Show | Role in `4×64` FDM-MIMO | Verified Link |
| --- | --- | --- | --- |
| **TE Connectivity MEAS `110 µm` Piezo Film Sheets** (`11031469-00` `8×11"` / `11027196-00` `8×5.5"`) | Product sheet, 3D PDF & dimensions (`110 µm` PVDF, silver-ink or sputtered `Cu-Ni` metallization, `|g33| = 0.33 V·m/N`, `εr = 12`) | Bond one uncut `95.4 × 50 mm` piece directly onto the JLCPCB `64×1` copper pad array; outer electrode = continuous grounded water-face shield (`~€40` per head) | https://www.te.com/en/product-11031469-00.html |
| **TE Connectivity Piezo Film Catalog Page** | Full family comparison (`28 / 52 / 110 µm` Ag-ink & sputtered Ni-Cu sheets) | Use `110 µm` sputtered `Cu-Ni` or Ag-ink (`62.8 pF/pad`, flat `100 kHz–5 MHz` RX bandwidth) | https://www.te.com/en/product-CAT-PFS0003.html |

## 4. Salvaged Medical Ultrasound Front-End Boards (Reference Only — Not Needed for `ADS7046` Build)

Our clean-sheet `64× ADS7046 + 32× OPA2810` 4-layer JLCPCB stack (`~€340` new) avoids salvage risk completely, but if
salvaging HV pulsers (`MD1213`/`TC6320`/`HV7351`) or octal TQFP AFEs (`AD9273`), these teardown galleries show what
modern boards look like:

- **Mindray `DC-80` Front-End / TX / RX Board Teardown Photos (Medford):** https://medford.ru/articles/servis/kak-ustroen-uzi-apparat-mindray-dc-80/
- **Mindray `Resona i9` Exploded Front-End & PHV Pulser Board Photos:** https://mindray.online/baza-znaniy/mindray-resona-i9-kak-ustroen-uzi-apparat/
- **Analog Devices `EVAL-AD9273` (`100-TQFP` zero-BGA octal ultrasound AFE) Eval Board & Gerbers:** https://www.analog.com/en/resources/evaluation-hardware-and-software/evaluation-boards-kits/eval-ad9273.html

## 5. Repurposing Traps to Avoid

- **Used `2–5 MHz` medical ultrasound probes:** `> 2.5 dB/m` absorption in `4 °C` water (blind past `5 m`) and `12°`
  vertical beam (useless in `1.5 m` shallow river).
- **Potted broken Garmin `LVS32`/`LVS34` heads:** Un-potting rigid epoxy fractures the thin diced ceramic.
- **Used `40 kHz` ultrasonic cleaner discs:** `λ = 35.5 mm` — `15×` too coarse for imaging.
- **Pulling used BGAs from pre-2010 GE/Philips ultrasound boards:** Undocumented ASICs + moisture popcorning.
