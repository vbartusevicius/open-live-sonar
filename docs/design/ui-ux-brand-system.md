# Open Live Sonar — NordicBlue UI/UX & Brand System (SSOT)

- **Selected Direction:** **Nordic Blue** (Nordic Bridge Dark + Helm Day Sunlight companion)
- **Locked Date:** 2026-12-08
- **Applies To:** `app/` (TypeScript + WebGL2 + 2D Canvas HUD + Capacitor Android & Desktop Replay)
- **Compliance & FTO Note:** Original open marine instrument styling; zero Garmin LiveScope, Lowrance ActiveTarget,
  or Humminbird MEGA Live layout marks or trademarks (`product/compliance/dossier-2026-12-03.md`).

---

## 1. Layout & Ergonomics Architecture

1. **Centered Radar First:** The 120° live sonar fan occupies the center viewport unobstructed. Settings and DSP
   parameters live inside a non-modal slide-over right **Drawer Menu** (`DSP` · `Display` · `Transmitter`), keeping
   the water column clear at all times.
2. **Always-Visible Tier-1 Quick Dock (`>= 44 px` wet-finger targets, `UI-3`):**
   - **Distance (`Dist` / `m` stepper)**
   - **Gain (`Gain` / `dB` stepper)**
   - **Target Boost (`Boost` toggle — boosts echo contrast + clutter cut)**
   - **Palette quick cycle**
   - **Record (`Rec`)**
   - **Day / Night Theme toggle** (switches Nordic Bridge Dark ↔ Helm Day Sunlight)
   - **Menu** (slide-over drawer) + **System & Safety** (gear)
3. **Always-Visible Corner HUD (Daily Fishing Focus):**
   - Top-left: Primary distance numeral, auto-detected orientation mode pill (`PERSPECTIVE` / `FORWARD` / `DOWN`,
     `IMG-9`), live status dot + water temperature, and active Gain (`dB`) / Boost status. Technical array/FPS
     diagnostics stay inside **System & Safety**.
   - Top-right: Heading compass + IMU level horizon bar (`UI-2`, `±0.5°`), tilt guidance (`Level +0.0°` /
     `Tilt Up` / `Tilt Down`), and the depth-colored **Scan Depth** vertical water-column card.

---

## 2. Sunlight Radar Contrast (`UI-3`)

Real river angling occurs in direct midday glare. Both WebGL2 (`app/src/ui/webgl_fan_renderer.ts`) and HUD
(`app/src/ui/hud_overlay.ts`) enforce high-contrast daylight legibility:

- **True Day White-Background Radar (`#ffffff`):** In **Helm Day** mode (`uLightMode = 1.0`), the 120° radar canvas
  switches to crisp pure white (`#ffffff`) on a matte `#e8edf3` surround with dark slate polar rings, deep
  high-contrast ink-on-white 5-band depth palettes (`DEPTH_BAND_PALETTES_DAY`), inverted dark-core echo intensity,
  and light-to-mid cool gray ink for small fish below the min-size slider.
- **Night Jet-Black Acoustic Pit (`#020406`):** In **Nordic Bridge Dark** mode (`uLightMode = 0.0`), echoes render
  luminously against pure black with quieter dark slate-gray for small fish below cutoff.
- **Shader Contrast Punch (`uContrastBoost`):** Gates low-level background haze (`smoothstep(0.035, 0.15, luma)`)
  to deep black while lifting target echo cores (`pow(rgb, 0.84) * uContrastBoost` + 1.18× chroma lift).
  - `Nordic Bridge Dark`: `1.24×` (+`0.22×` with Boost / Sun Punch)
  - `Helm Day Light`: `1.48×` (+`0.22×` with Boost / Sun Punch)
- **Haloed Polar Labels:** All azimuth (`-60°…+60°`) and distance ring labels (`5m…20m`) draw with a 3 px
  theme-matched stroke halo (`textHalo`) so numbers stay legible over echoes or bright daylight surrounds.

---

## 3. Bivariate `Depth × Size` Multiply Rendering (Single Centered Radar + 2-D Scale)

Implemented in `app/src/ui/webgl_fan_renderer.ts` + `app/src/ui/depth_slice_renderer.ts` — zero overlays, zero
circles, zero separate side boxes:

- **Photoshop-Multiply Bivariate Shader (`DepthHue(depth) × SizeIntensity(echo)`):**
  - **Brightness / Luminance (`Size`):** Echo strength directly controls pixel intensity (dim = small baitfish / soft
    scatter, blazing bright = large trophy fish / hard boulder).
  - **Honest 5×5 Discrete Depth × Size Quantization (per Radar Palette):**
    - Depth is quantized into `DEPTH_BANDS = 5` horizontal strata and echo size into `SIZE_BANDS = 5` discrete
      gradations (`15 · 30 · 45 · 60 · 80+ cm` est.) in both WebGL2 (`fan_shaders.ts`) and the 2-D legend matrix.
    - Every radar palette (`Amber`, `Emerald`, `Lava`, `Aqua`, `Mono`) drives its own calibrated 5-band depth
      palette for both Night and Day White-Background modes.
  - **9-Tap Local Peak Morphological Gate (`peakLuma`):** Min-size grayscale filtering tests the local `±2.6` texel
    peak rather than a single edge pixel, preventing gray perimeters around large fish.
- **Separated Filter & Pure Discrete `DEPTH × SIZE` Legend (`#sonar-legend`):**
  - The **Color fish size (`All | ≥30 | ≥45 | ≥60 | ≥75 cm`)** filter lives in **Menu → Display** (2-column compact
    layout on phone landscape).
  - The 2-D legend card displays **only the visible colored size columns** (`>= minSizeCm`) plus a separated neutral
    **Gray chip (`<30` / `<45`…)** on the left indicating how smaller fish appear. Toggled via the **`Scale`** pill
    in the slim bottom dock (collapsed by default on short landscape phones).

---

## 4. Semantic Color Tokens

Source of truth: `app/src/ui/theme.ts` & `app/src/ui/styles.css`.

| Role | Bridge Dark (`data-theme="dark"`) | Helm Day (`data-theme="light"`) |
| --- | --- | --- |
| `--bg-canvas` | `#0b0f14` | `#eef2f6` |
| `--surface-1` | `#121821` | `#ffffff` |
| `--surface-2` | `#18202c` | `#f4f7fa` |
| `--surface-3` | `#222d3d` | `#e2e8f0` |
| `--well` | `#090d12` | `#e6ecf2` |
| `--ink-primary` | `#f1f5f9` | `#0f172a` |
| `--ink-secondary` | `#94a3b8` | `#475569` |
| `--accent` (Brand / Data / Active) | `#38bdf8` (Nordic Sky) | `#0284c7` |
| `--action` (Rec / Hardware Index) | `#f97316` (Marine Orange) | `#ea580c` |
| `--ok` / `--warn` / `--danger` | `#22c55e` / `#f59e0b` / `#ef4444` | `#16a34a` / `#d97706` / `#dc2626` |

- `color-scheme: dark | light` and thin theme-matched scrollbars (`scrollbar-width: thin`) are enforced globally.
- Offline-only system sans + `ui-monospace` (`tabular-nums`) stacks; inline `1.75–2.2 px` SVG icons; zero external CDNs.

---

## 5. Physical Enclosure CMF Pairing

- **Stake Head (`shell-32ch` / `shell-128ch`):** Matte slate-graphite FDM ASA / ASA-CF (`#18202c`–`#222d3d`).
- **Acoustic Cartridge L-Bezel:** Raw brushed `SUS304` stainless steel.
- **Stake Tilt/Rotation Clamp Index:** Anodized/painted marine orange (`#f97316`) alignment knob & index tick.
- **Pocket Pod:** Matte slate ASA with marine-orange lanyard / PoE cable strain-relief collar.
