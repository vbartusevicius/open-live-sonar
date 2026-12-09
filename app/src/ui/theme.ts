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
    themeColorMeta: '#0b0f14',
    outerBg: { r: 0.043, g: 0.059, b: 0.078 }, // #0b0f14 Nordic deep slate
    fanBg: { r: 0.008, g: 0.014, b: 0.024 },   // #020406 jet-black acoustic pit
    gridCol: { r: 0.56, g: 0.72, b: 0.86 },
    borderCol: { r: 0.32, g: 0.74, b: 0.96 },  // Nordic sky-blue outer arc
    gridStrength: 0.34,
    contrastBoost: 1.24,
    grayFloor: 0.06, // Darker, quieter slate-gray for small fish at dusk/night
    grayGain: 0.36,
    inkPrimary: '#f1f5f9',
    inkSecondary: '#94a3b8',
    inkMuted: '#64748b',
    textHalo: 'rgba(6, 10, 16, 0.85)',
    cardBg: 'rgba(18, 24, 33, 0.88)',
    cardBorder: 'rgba(148, 163, 184, 0.22)',
    wellBg: 'rgba(8, 12, 18, 0.92)',
    accent: '#38bdf8',
    accentSoft: 'rgba(56, 189, 248, 0.18)',
    ok: '#22c55e',
    warn: '#f59e0b',
    fault: '#ef4444',
    // 2-Hue Scientific Diverging Depth Ramp (Crameri vik-inspired, CVD-safe, zero rainbow)
    depthSurface: '#28d0ff',
    depthMid: '#dceaf4',
    depthBottom: '#ff9824',
  },
  light: {
    mode: 'light',
    themeColorMeta: '#e8edf3',
    outerBg: { r: 0.910, g: 0.929, b: 0.953 }, // #e8edf3 soft matte daylight surround
    fanBg: { r: 1.000, g: 1.000, b: 1.000 },   // #ffffff crisp white paper-sonar daylight canvas (UI-3)
    gridCol: { r: 0.10, g: 0.16, b: 0.24 },    // crisp dark slate polar rings on white
    borderCol: { r: 0.012, g: 0.412, b: 0.631 }, // deep Nordic marine blue rim
    gridStrength: 0.24,
    contrastBoost: 1.38,
    grayFloor: 0.84, // Light silver-gray on white for weak/small echoes
    grayGain: -0.44, // Darkens smoothly toward mid-gray with size on white canvas
    inkPrimary: '#0f172a',
    inkSecondary: '#334155',
    inkMuted: '#475569',
    textHalo: 'rgba(232, 237, 243, 0.94)',
    cardBg: 'rgba(255, 255, 255, 0.95)',
    cardBorder: 'rgba(15, 23, 42, 0.16)',
    wellBg: 'rgba(226, 232, 240, 0.92)',
    accent: '#0284c7',
    accentSoft: 'rgba(2, 132, 199, 0.14)',
    ok: '#16a34a',
    warn: '#d97706',
    fault: '#dc2626',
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
