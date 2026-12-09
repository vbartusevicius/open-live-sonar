import { PALETTE_CATALOG, type PaletteId } from '../dsp/types.js';
import {
  DEPTH_BANDS,
  NORDIC_THEMES,
  sampleDepthRgb,
  SIZE_BANDS,
  SIZE_TIERS_CM,
  type UiThemeMode,
} from './theme.js';

export interface LegendSyncState {
  readonly depthShade: boolean;
  readonly paletteId: PaletteId;
  readonly waterDepthM: number;
  readonly minSizeCm: number;
  readonly themeMode: UiThemeMode;
}

function parseHex(hex: string): [number, number, number] {
  const n = Number.parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function sampleStops(stops: readonly string[], t: number): [number, number, number] {
  const c = Math.max(0, Math.min(1, t));
  const s = c * (stops.length - 1);
  const i = Math.min(stops.length - 2, Math.floor(s));
  const f = s - i;
  const a = parseHex(stops[i]);
  const b = parseHex(stops[i + 1]);
  return [
    a[0] + (b[0] - a[0]) * f,
    a[1] + (b[1] - a[1]) * f,
    a[2] + (b[2] - a[2]) * f,
  ];
}

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = Math.max(0, Math.min(1, (x - edge0) / Math.max(1e-5, edge1 - edge0)));
  return t * t * (3 - 2 * t);
}

function applySizeTierDarkRgb(r: number, g: number, b: number, tier: number): [number, number, number] {
  const lum = 0.299 * r + 0.587 * g + 0.114 * b;
  const satMix = (s: number, m: number): [number, number, number] => [
    Math.min(255, Math.max(0, (lum + (r - lum) * s) * m)),
    Math.min(255, Math.max(0, (lum + (g - lum) * s) * m)),
    Math.min(255, Math.max(0, (lum + (b - lum) * s) * m)),
  ];
  if (tier === 0) return satMix(0.45, 0.22);
  if (tier === 1) return satMix(0.68, 0.38);
  if (tier === 2) return satMix(0.90, 0.60);
  if (tier === 3) return [Math.min(255, r * 0.98), Math.min(255, g * 0.98), Math.min(255, b * 0.98)];
  return [
    Math.min(255, (r + (255 - r) * 0.46) * 1.08),
    Math.min(255, (g + (255 - g) * 0.46) * 1.08),
    Math.min(255, (b + (255 - b) * 0.46) * 1.08),
  ];
}

function applySizeTierDayRgb(r: number, g: number, b: number, tier: number): [number, number, number] {
  const tint = (bg: number, w: number): [number, number, number] => [
    bg + (r - bg) * w,
    bg + (g - bg) * w,
    bg + (b - bg) * w,
  ];
  if (tier === 0) return tint(247, 0.16);
  if (tier === 1) return tint(242, 0.36);
  if (tier === 2) return tint(235, 0.66);
  if (tier === 3) return [r * 0.92, g * 0.92, b * 0.92];
  return [r * 0.32, g * 0.32, b * 0.32];
}

// 90-deg rotated vertical 2-D SIZE x DEPTH legend anchored to the left wing of the radar.
// Y-axis (top -> bottom) = visible colored fish size tiers (80+ -> minSizeCm) + separated bottom Gray bar (<minSizeCm).
// X-axis (left -> right) = 5 discrete depth bands (0m surface -> waterDepthM riverbed).
export class DepthSizeLegendView {
  private readonly root: HTMLElement;
  private readonly canvas: HTMLCanvasElement;
  private readonly ctx: CanvasRenderingContext2D;
  private readonly titleEl: HTMLElement;
  private readonly sizeAxisEl: HTMLElement;
  private readonly depthTicksEl: HTMLElement;
  private readonly surfTickEl: HTMLElement;
  private readonly midTickEl: HTMLElement;
  private readonly bedTickEl: HTMLElement;
  private readonly grayRowEl: HTMLElement;
  private readonly grayChipEl: HTMLElement;
  private readonly grayLblEl: HTMLElement;
  private lastSig = '';

  constructor(root: HTMLElement) {
    this.root = root;
    this.root.innerHTML = `
      <div id="leg-depth-hd" class="legend-grid-row legend-depth-hd">
        <span></span>
        <div class="leg-ax-depth-wrap">
          <span id="leg-title" class="leg-ax-title">DEPTH</span>
          <div id="leg-depth-ticks" class="legend-depth-row" aria-hidden="true">
            <span id="leg-d-surf" class="dt-surf">0m</span>
            <span id="leg-d-mid" class="dt-mid">0.8</span>
            <span id="leg-d-bed" class="dt-bed">1.7m</span>
          </div>
        </div>
      </div>
      <div class="legend-grid-row">
        <div id="leg-size-axis" class="legend-size-col" aria-hidden="true"></div>
        <canvas id="leg-canvas" class="legend-canvas" width="160" height="190"></canvas>
      </div>
      <div class="legend-grid-row legend-size-foot">
        <span class="leg-ax-size">SIZE</span>
        <span class="leg-ax-unit">cm</span>
      </div>
      <div id="leg-gray-row" class="legend-grid-row legend-gray-row">
        <span id="leg-gray-lbl" class="legend-gray-lbl">&lt;30</span>
        <div id="leg-gray-chip" class="legend-gray-chip" title="Smaller fish shown in gray"></div>
      </div>
    `;

    this.canvas = this.root.querySelector('#leg-canvas') as HTMLCanvasElement;
    const ctx = this.canvas.getContext('2d');
    if (!ctx) throw new Error('Legend 2D context unavailable');
    this.ctx = ctx;
    this.titleEl = this.root.querySelector('#leg-title') as HTMLElement;
    this.sizeAxisEl = this.root.querySelector('#leg-size-axis') as HTMLElement;
    this.depthTicksEl = this.root.querySelector('#leg-depth-ticks') as HTMLElement;
    this.surfTickEl = this.root.querySelector('#leg-d-surf') as HTMLElement;
    this.midTickEl = this.root.querySelector('#leg-d-mid') as HTMLElement;
    this.bedTickEl = this.root.querySelector('#leg-d-bed') as HTMLElement;
    this.grayRowEl = this.root.querySelector('#leg-gray-row') as HTMLElement;
    this.grayChipEl = this.root.querySelector('#leg-gray-chip') as HTMLElement;
    this.grayLblEl = this.root.querySelector('#leg-gray-lbl') as HTMLElement;
  }

  sync(state: LegendSyncState): void {
    const waterD = Math.max(0.5, state.waterDepthM);
    const sig = `${state.depthShade}|${state.paletteId}|${waterD.toFixed(1)}|${state.minSizeCm}|${state.themeMode}`;
    if (sig === this.lastSig) return;
    this.lastSig = sig;

    // Visible colored size tiers ordered top (largest 80+) -> bottom (smallest active) to mirror right vertical slider
    const visibleDesc: number[] = [];
    for (let i = SIZE_BANDS - 1; i >= 0; i--) {
      if (SIZE_TIERS_CM[i] >= state.minSizeCm) visibleDesc.push(i);
    }
    if (visibleDesc.length === 0) visibleDesc.push(SIZE_BANDS - 1);
    const hasGray = state.minSizeCm > SIZE_TIERS_CM[0];

    this.root.classList.toggle('mode-1d', !state.depthShade);
    this.titleEl.textContent = state.depthShade ? 'DEPTH' : 'ECHO';

    this.sizeAxisEl.innerHTML = visibleDesc
      .map((idx) => {
        const cm = SIZE_TIERS_CM[idx];
        return `<span>${idx === SIZE_BANDS - 1 ? `${cm}+` : cm}</span>`;
      })
      .join('');

    this.depthTicksEl.style.display = state.depthShade ? 'flex' : 'none';
    this.midTickEl.textContent = `${(waterD * 0.5).toFixed(1)}`;
    this.bedTickEl.textContent = `${waterD.toFixed(1)}m`;

    const [sr, sg, sb] = sampleDepthRgb(0.05, state.paletteId, state.themeMode);
    const [mr, mg, mb] = sampleDepthRgb(0.5, state.paletteId, state.themeMode);
    const [br, bg, bb] = sampleDepthRgb(0.95, state.paletteId, state.themeMode);
    this.surfTickEl.style.color = `rgb(${sr},${sg},${sb})`;
    this.midTickEl.style.color = `rgb(${mr},${mg},${mb})`;
    this.bedTickEl.style.color = `rgb(${br},${bg},${bb})`;

    this.grayRowEl.style.display = hasGray ? 'flex' : 'none';
    if (hasGray) {
      const t = NORDIC_THEMES[state.themeMode];
      const gLo = Math.round(Math.max(0.05, Math.min(0.92, t.grayFloor + 0.1 * t.grayGain)) * 255);
      const gHi = Math.round(Math.max(0.05, Math.min(0.92, t.grayFloor + 0.4 * t.grayGain)) * 255);
      this.grayChipEl.style.background = `linear-gradient(90deg, rgb(${gLo},${gLo},${gLo}), rgb(${gHi},${gHi},${gHi}))`;
      this.grayLblEl.textContent = `<${state.minSizeCm}`;
    }

    this.drawRotatedGrid(state, visibleDesc);
  }

  private drawRotatedGrid(state: LegendSyncState, visibleDesc: readonly number[]): void {
    const W = state.depthShade ? 160 : 48;
    const H = 190;
    if (this.canvas.width !== W) this.canvas.width = W;
    if (this.canvas.height !== H) this.canvas.height = H;
    const ctx = this.ctx;
    const isDay = state.themeMode === 'light';
    const pal = PALETTE_CATALOG.find((p) => p.id === state.paletteId) ?? PALETTE_CATALOG[0];
    const day1dMid: readonly [number, number, number][] = [
      [194, 82, 10], [15, 133, 66], [189, 36, 31], [5, 107, 184], [46, 56, 71],
    ];
    const mid1d = day1dMid[state.paletteId % day1dMid.length] ?? day1dMid[0];

    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = isDay ? '#ffffff' : '#020406';
    ctx.fillRect(0, 0, W, H);

    const cols = state.depthShade ? DEPTH_BANDS : 1;
    const rows = visibleDesc.length;
    const cw = W / cols;
    const ch = H / rows;

    for (let r = 0; r < rows; r++) {
      const tierIdx = visibleDesc[r];
      const qSize = (tierIdx + 0.5) / SIZE_BANDS;
      for (let c = 0; c < cols; c++) {
        const dFrac = cols > 1 ? (c + 0.5) / cols : 0.5;
        const [dr, dg, db] = sampleDepthRgb(dFrac, state.paletteId, state.themeMode);
        let cr: number;
        let cg: number;
        let cb: number;
        if (state.depthShade) {
          [cr, cg, cb] = isDay
            ? applySizeTierDayRgb(dr, dg, db, tierIdx)
            : applySizeTierDarkRgb(dr, dg, db, tierIdx);
        } else if (isDay) {
          const w1 = smoothstep(0.0, 0.55, qSize);
          const lr = 235 + (mid1d[0] - 235) * w1;
          const lg = 235 + (mid1d[1] - 235) * w1;
          const lb = 235 + (mid1d[2] - 235) * w1;
          const w2 = smoothstep(0.55, 1.0, qSize);
          cr = lr + (mid1d[0] * 0.22 - lr) * w2;
          cg = lg + (mid1d[1] * 0.22 - lg) * w2;
          cb = lb + (mid1d[2] * 0.22 - lb) * w2;
        } else {
          [cr, cg, cb] = sampleStops(pal.stops, qSize);
        }
        ctx.fillStyle = `rgb(${Math.round(cr)},${Math.round(cg)},${Math.round(cb)})`;
        ctx.fillRect(c * cw, r * ch, cw + 0.8, ch + 0.8);
      }
    }

    ctx.strokeStyle = isDay ? 'rgba(255, 255, 255, 0.72)' : 'rgba(2, 4, 8, 0.65)';
    ctx.lineWidth = 1.5;
    for (let r = 1; r < rows; r++) {
      const by = Math.round(r * ch) + 0.5;
      ctx.beginPath();
      ctx.moveTo(0, by);
      ctx.lineTo(W, by);
      ctx.stroke();
    }
    for (let c = 1; c < cols; c++) {
      const bx = Math.round(c * cw) + 0.5;
      ctx.beginPath();
      ctx.moveTo(bx, 0);
      ctx.lineTo(bx, H);
      ctx.stroke();
    }
  }
}
