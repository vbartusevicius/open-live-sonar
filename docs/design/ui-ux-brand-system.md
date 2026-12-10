# Open Live Sonar — Alpine Tactical UI/UX & Brand System (SSOT)

- **Selected Direction:** **Alpine Tactical** (Night Dark warm charcoal + Helm Day warm alabaster White-Background Radar)
- **Locked Date:** 2026-12-10
- **Applies To:** `app/` (TypeScript + WebGL2 + 2D Canvas HUD + Capacitor Android & Desktop Replay)
- **Compliance & FTO Note:** Original open marine instrument styling; zero Garmin LiveScope, Lowrance ActiveTarget,
  or Humminbird MEGA Live layout marks or trademarks (`product/compliance/dossier-2026-12-03.md`).

---

## 1. Layout & Ergonomics Architecture

1. **Centered 120° Radar First + Two-Thumb Split Dock (`UI-3`):**
   - Bottom controls split cleanly into **Left Thumb (`Dist ±` + `Scale` swatch/cutoff pill)** and **Right Thumb
     (`Gain ±` + `Pause` + `Rec` + `Tune`)**, keeping the center directly beneath the transducer apex unobstructed.
2. **2-in-1 Vertical-Depth × Horizontal-Size Interactive Scale (`#sonar-legend`):**
   - **Y-axis (top → bottom):** Depth (`0m` surface → `waterDepthM` riverbed), labeled `DEPTH (m)` above its axis.
   - **X-axis (left → right):** Fish size tiers (`All · 30 · 45 · 60 · 80+ cm`), labeled `SIZE (cm)` below its axis.
   - Acts as both legend and live fish-size filter: tap any column/label or drag the vertical **`↔`** cutoff bar
     horizontally across the 2D matrix; smaller columns left of the cutoff render in muted gray (`<30 gray`).
3. **Strict Live-Radar vs. Full-Screen Settings Split:**
   - **Tier 2 — D2 Compact Tabbed Live Tuning Drawer (`Sonar Image` · `Display`):** Stays compact along the right edge
     so >65% of the live sonar fan remains visible while tuning (`Water Clarity Preset: Clear / River / Murky`,
     `Riverbed Clutter Cut`, `Echo Brightness`, `Background Cut`, `Depth Balance (TVG)`, `Noise Rejection`,
     `Swim Trails`, `Moving Fish (MTI)`, **`View Mode Override: Auto / Persp / Fwd / Down`**, `Radar Palette`,
     `Pole Aim Target`, `2D Depth Coloring`, `Polar Range Grid`, `Sunlight Contrast Punch`).
   - Drawer footer pairs a single inline-SVG **Sun/Moon (`Day` / `Night`)** switcher on the left with
     **`Setup & System →`** on the right.
   - **Tier 3 — Full-Screen Setup & System Console:** Holds non-live configuration (`Safety & Link`, `Head & Mount`,
     `Transmitter / FPGA`, `Recordings`, `Firmware OTA`) with a `← Back to Live Sonar` header button.
4. **Enriched Low-Clutter Corner HUD:**
   - **Top-left:** Hero range (`20 m`) + orientation mode pill (`PERSPECTIVE` / `FORWARD` / `DOWN`, plus `· MAN` when
     manually overridden), `4.0°C · Depth 1.7 m`, `Scan 0.3–1.1 m` (switches to amber `Hits bottom @ X m` when tilted
     steeply in Perspective mode), and `REC mm:ss` timer while recording.
   - **Top-right:** Mini aim-wedge compass + `52° NE` + `Level +0.1°` / `Tilt Up/Down` guidance (`UI-2`) + quiet
     `128ch · 60 fps` & 3-bar signal health indicator.
   - **Hardware Safety Faults:** Plain-English clickable pill (`#fault-banner`) centered at top that opens
     `Setup & System → Safety & Link`.

---

## 2. Sunlight Radar Contrast & Harmonized Palette (`UI-3`)

- **Matched Canvas & Menu Shades:** Outer radar canvas (`#0d0e11` Night / `#ecebe6` Day) matches menu/dock surfaces
  (`#131519`–`#191c21` Night / `#f5f4f0`–`#ebeae4` Day) in the same warm-neutral charcoal/alabaster family.
- **Harmonized Radar Perimeter:** Warm titanium-amber outer arc (`#c98828` Night / `#9a5418` Day) replaces blue rims so
  the acoustic fan and tactical controls read as one instrument.
- **Border-First Active Controls:** Active pills, tabs, segmented picks, switches, and size cutoffs use a subtle amber
  wash (`rgba(229,154,36,0.14)` Night / `rgba(184,83,9,0.11)` Day) + crisp `1px` amber border + amber ink—never loud
  solid-yellow blocks.
- **True Day White-Background Radar (`#ffffff`):** Pure white paper-sonar canvas with deep ink-on-white 5-band depth
  palettes (`DEPTH_BAND_PALETTES_DAY`) and `9-tap` local-peak morphological grayscale gating (`fan_shaders.ts`).

---

## 3. Semantic Color Tokens

Source of truth: `app/src/ui/theme.ts` & `app/src/ui/styles.css`.

| Role | Night Dark (`data-theme="dark"`) | Helm Day (`data-theme="light"`) |
| --- | --- | --- |
| `--bg-canvas` (radar surround) | `#0d0e11` | `#ecebe6` |
| Fan acoustic pit (`fanBg`) | `#060709` | `#ffffff` |
| `--surface-1` / `--surface-2` / `--surface-3` | `#131519` / `#191c21` / `#22262d` | `#f5f4f0` / `#ebeae4` / `#dfddd5` |
| `--well` | `#0a0b0d` | `#e3e1d9` |
| `--ink-primary` / `--ink-secondary` | `#f3f2ef` / `#a19f99` | `#1c1917` / `#57534e` |
| `--accent` / `--accent-bright` (Border-First) | `#e59a24` / `#f5b342` | `#b85309` / `#9a4106` |
| Radar perimeter (`borderCol`) | `#c98828` | `#9a5418` |
| `--ok` / `--warn` / `--danger` | `#34d399` / `#f59e0b` / `#e14d58` | `#047857` / `#b45309` / `#be123c` |

- `color-scheme: dark | light`, thin theme-matched scrollbars, offline-only system sans + `tabular-nums` monospace, and
  inline `1.75–2.2 px` SVG icons (zero external CDNs).

---

## 4. Physical Enclosure CMF Pairing

- **Stake Head (`shell-32ch` / `shell-128ch`):** Matte warm charcoal FDM ASA / ASA-CF (`#131519`–`#22262d`).
- **Acoustic Cartridge L-Bezel:** Raw brushed `SUS304` stainless steel.
- **Stake Tilt/Rotation Clamp Index:** Anodized amber-gold (`#e59a24`) alignment knob & index tick.
- **Pocket Pod:** Matte charcoal ASA with amber strain-relief collar and stainless M12 power switch.
