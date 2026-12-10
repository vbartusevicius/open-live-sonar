export type UiThemeMode = 'dark' | 'light';

export interface RgbNorm {
  readonly r: number;
  readonly g: number;
  readonly b: number;
}

export interface NordicThemeTokens {
  readonly mode: UiThemeMode;
  readonly themeColorMeta: string;
  readonly outerBg: RgbNorm;
  readonly fanBg: RgbNorm;
  readonly gridCol: RgbNorm;
  readonly borderCol: RgbNorm;
  readonly gridStrength: number;
  readonly contrastBoost: number;
  readonly grayFloor: number;
  readonly grayGain: number;
  readonly inkPrimary: string;
  readonly inkSecondary: string;
  readonly inkMuted: string;
  readonly textHalo: string;
  readonly cardBg: string;
  readonly cardBorder: string;
  readonly wellBg: string;
  readonly accent: string;
  readonly accentSoft: string;
  readonly ok: string;
  readonly warn: string;
  readonly fault: string;
  readonly depthSurface: string;
  readonly depthMid: string;
  readonly depthBottom: string;
}

export const NORDIC_THEMES: Record<UiThemeMode, NordicThemeTokens> = {
  dark: {
    mode: 'dark',
    themeColorMeta: '#0d0e11',
    outerBg: { r: 0.051, g: 0.055, b: 0.067 }, // #0d0e11 Alpine Tactical warm charcoal
    fanBg: { r: 0.024, g: 0.027, b: 0.035 },   // #060709 deep acoustic pit
    gridCol: { r: 0.71, g: 0.68, b: 0.64 },    // warm titanium polar rings
    borderCol: { r: 0.788, g: 0.533, b: 0.157 }, // #c98828 warm titanium-amber perimeter rim
    gridStrength: 0.28,
    contrastBoost: 1.24,
    grayFloor: 0.06,
    grayGain: 0.36,
    inkPrimary: '#f3f2ef',
    inkSecondary: '#a19f99',
    inkMuted: '#72706b',
    textHalo: 'rgba(13, 14, 17, 0.90)',
    cardBg: 'rgba(19, 21, 25, 0.94)',
    cardBorder: 'rgba(255, 255, 255, 0.19)',
    wellBg: 'rgba(10, 11, 13, 0.94)',
    accent: '#e59a24',
    accentSoft: 'rgba(229, 154, 36, 0.16)',
    ok: '#34d399',
    warn: '#f59e0b',
    fault: '#e14d58',
    // 2-Hue Scientific Diverging Depth Ramp (Crameri vik-inspired, CVD-safe, zero rainbow)
    depthSurface: '#28d0ff',
    depthMid: '#dceaf4',
    depthBottom: '#ff9824',
  },
  light: {
    mode: 'light',
    themeColorMeta: '#ecebe6',
    outerBg: { r: 0.925, g: 0.922, b: 0.902 }, // #ecebe6 warm matte alabaster daylight surround
    fanBg: { r: 1.000, g: 1.000, b: 1.000 },   // #ffffff crisp white paper-sonar daylight canvas (UI-3)
    gridCol: { r: 0.11, g: 0.10, b: 0.09 },    // crisp warm charcoal polar rings on white
    borderCol: { r: 0.604, g: 0.329, b: 0.094 }, // #9a5418 warm burnt-ochre rim
    gridStrength: 0.22,
    contrastBoost: 1.38,
    grayFloor: 0.84,
    grayGain: -0.44,
    inkPrimary: '#1c1917',
    inkSecondary: '#57534e',
    inkMuted: '#78716c',
    textHalo: 'rgba(236, 235, 230, 0.94)',
    cardBg: 'rgba(245, 244, 240, 0.95)',
    cardBorder: 'rgba(28, 25, 23, 0.22)',
    wellBg: 'rgba(227, 225, 217, 0.92)',
    accent: '#b85309',
    accentSoft: 'rgba(184, 83, 9, 0.12)',
    ok: '#047857',
    warn: '#b45309',
    fault: '#be123c',
    depthSurface: '#0277bd',
    depthMid: '#334155',
    depthBottom: '#b45309',
  },
};

function parseHex(hex: string): [number, number, number] {
  const n = Number.parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function mixHex(hexA: string, hexB: string, t: number): string {
  const c = Math.max(0, Math.min(1, t));
  const [r1, g1, b1] = parseHex(hexA);
  const [r2, g2, b2] = parseHex(hexB);
  const r = Math.round(r1 + (r2 - r1) * c);
  const g = Math.round(g1 + (g2 - g1) * c);
  const b = Math.round(b1 + (b2 - b1) * c);
  return `rgb(${r}, ${g}, ${b})`;
}

// Depth-mapped color interpolation: surface cyan -> mid-water emerald -> riverbed amber.
export function depthToColor(depthM: number, waterDepthM: number, mode: UiThemeMode): string {
  const tokens = NORDIC_THEMES[mode];
  const frac = Math.max(0, Math.min(1, depthM / Math.max(0.25, waterDepthM)));
  if (frac <= 0.5) {
    return mixHex(tokens.depthSurface, tokens.depthMid, frac * 2);
  }
  return mixHex(tokens.depthMid, tokens.depthBottom, (frac - 0.5) * 2);
}

export function depthZoneLabel(centerDepthM: number, waterDepthM: number): 'Surface' | 'Mid' | 'Bottom' {
  const frac = centerDepthM / Math.max(0.25, waterDepthM);
  if (frac < 0.32) return 'Surface';
  if (frac > 0.68) return 'Bottom';
  return 'Mid';
}

export const DEPTH_BANDS = 5;
export const SIZE_BANDS = 5;
export const SIZE_TIERS_CM = [15, 30, 45, 60, 80] as const;

export type RgbByte = readonly [number, number, number];

// Five honest discrete depth bands per radar palette (saturated blue/orange high-contrast steps).
export const DEPTH_BAND_PALETTES: readonly (readonly RgbByte[])[] = [
  // 0: AmberGold (Electric Cyan-Blue -> Crisp Azure -> Silver Pearl -> Rich Gold -> Vivid Deep Orange)
  [[0, 195, 255], [46, 148, 255], [216, 232, 244], [255, 174, 18], [255, 102, 0]],
  // 1: BlackEmerald (Electric Cyan -> Bright Teal -> Vivid Emerald -> Sharp Lime-Gold -> Rich Amber)
  [[0, 204, 255], [20, 230, 192], [18, 224, 102], [188, 224, 34], [255, 134, 14]],
  // 2: Lava (Electric Blue -> Vivid Violet -> Hot Rose -> Bright Coral -> Blazing Red)
  [[32, 178, 255], [148, 132, 255], [244, 108, 192], [255, 92, 58], [255, 36, 36]],
  // 3: Aqua (Crisp Ice -> Electric Cyan -> Vivid Sky -> Royal Cobalt -> Electric Indigo)
  [[224, 248, 255], [0, 218, 255], [24, 148, 255], [76, 98, 255], [164, 68, 255]],
  // 4: HighContrastMono (Pure White -> Electric Cyan -> Crisp Silver -> Bright Gold -> Pure Orange)
  [[255, 255, 255], [24, 208, 255], [188, 204, 220], [255, 196, 36], [255, 108, 0]],
];

// Deep, sun-legible ink-on-white 5-band depth palettes for Day mode (high contrast against #ffffff).
export const DEPTH_BAND_PALETTES_DAY: readonly (readonly RgbByte[])[] = [
  // 0: AmberGold Day (Cerulean -> Teal -> Slate -> Ochre -> Burnt Rust)
  [[2, 119, 189], [0, 131, 143], [51, 65, 85], [180, 83, 9], [154, 52, 18]],
  // 1: BlackEmerald Day (Cerulean -> Deep Teal -> Forest -> Olive -> Umber)
  [[2, 119, 189], [13, 148, 136], [21, 128, 61], [132, 108, 16], [146, 64, 14]],
  // 2: Lava Day (Cobalt -> Indigo -> Berry -> Terracotta -> Crimson)
  [[29, 78, 216], [109, 40, 217], [162, 28, 110], [194, 65, 12], [185, 28, 28]],
  // 3: Aqua Day (Cyan Ink -> Ocean -> Royal Blue -> Deep Indigo -> Midnight Violet)
  [[8, 145, 178], [2, 108, 178], [29, 78, 216], [67, 56, 202], [107, 33, 168]],
  // 4: HighContrastMono Day (Deep Navy -> Steel Blue -> Charcoal -> Bronze -> Espresso)
  [[15, 23, 42], [3, 105, 161], [71, 85, 105], [161, 98, 7], [124, 45, 18]],
];

export function quantizeDepthBandIndex(frac: number): number {
  const f = Math.max(0, Math.min(0.9999, frac));
  return Math.floor(f * DEPTH_BANDS);
}

export function quantizeSizeBandIndex(sizeVal: number): number {
  const f = Math.max(0, Math.min(0.9999, sizeVal));
  return Math.floor(f * SIZE_BANDS);
}

// Mirrors WebGL2 discrete 5-band depthBandColor(frac, paletteId, lightMode).
export function sampleDepthRgb(
  frac: number,
  paletteId = 0,
  mode: UiThemeMode = 'dark',
): [number, number, number] {
  const bank = mode === 'light' ? DEPTH_BAND_PALETTES_DAY : DEPTH_BAND_PALETTES;
  const pal = bank[paletteId % bank.length] ?? bank[0];
  const rgb = pal[quantizeDepthBandIndex(frac)];
  return [rgb[0], rgb[1], rgb[2]];
}

// Maps quantized fish size filter (15=All, 30, 45, 60, 80 cm) to normalized shader intensity cutoff.
export function sizeCmToCutoffNorm(minSizeCm: number): number {
  if (minSizeCm <= 15) return 0;
  if (minSizeCm <= 30) return 0.22;
  if (minSizeCm <= 45) return 0.42;
  if (minSizeCm <= 60) return 0.62;
  return 0.80;
}

const THEME_STORAGE_KEY = 'fls_nordic_theme';

export function getInitialUiTheme(queryTheme?: string | null): UiThemeMode {
  if (queryTheme === 'light' || queryTheme === 'day' || queryTheme === 'sun') return 'light';
  if (queryTheme === 'dark' || queryTheme === 'night') return 'dark';
  try {
    const saved = window.localStorage.getItem(THEME_STORAGE_KEY);
    if (saved === 'light' || saved === 'dark') return saved;
  } catch {
    // Ignore storage restriction in private/embedded views
  }
  return 'dark';
}

export function applyUiTheme(mode: UiThemeMode): void {
  const tokens = NORDIC_THEMES[mode];
  if (typeof document !== 'undefined') {
    document.documentElement.dataset.theme = mode;
    const meta = document.querySelector<HTMLMetaElement>('meta[name="theme-color"]');
    if (meta) meta.content = tokens.themeColorMeta;
  }
  try {
    window.localStorage.setItem(THEME_STORAGE_KEY, mode);
  } catch {
    // Ignore storage restriction
  }
}
