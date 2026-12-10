import { PALETTE_CATALOG, type PaletteId } from '../dsp/types.js';
import {
  DEPTH_BANDS,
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

// 2-in-1 Vertical-Depth (0m top -> Bed bottom) x Horizontal-Size (All -> 80+ cm) interactive legend & cutoff slider.
export class DepthSizeLegendView {
  private readonly root: HTMLElement;
  private readonly onChangeMinSize: (minSizeCm: number) => void;
  private lastSig = '';
  private currentMinSize = 30;

  constructor(root: HTMLElement, onChangeMinSize: (minSizeCm: number) => void) {
    this.root = root;
    this.onChangeMinSize = onChangeMinSize;
    this.root.addEventListener('click', (e) => {
      const target = (e.target as HTMLElement | null)?.closest<HTMLElement>('[data-sz]');
      if (!target) return;
      const cm = Number(target.dataset.sz);
      if (Number.isFinite(cm) && cm !== this.currentMinSize) {
        this.currentMinSize = cm;
        this.onChangeMinSize(cm);
      }
    });
  }

  sync(state: LegendSyncState): void {
    const waterD = Math.max(0.5, state.waterDepthM);
    this.currentMinSize = state.minSizeCm;
    const sig = `${state.depthShade}|${state.paletteId}|${waterD.toFixed(1)}|${state.minSizeCm}|${state.themeMode}`;
    if (sig === this.lastSig) return;
    this.lastSig = sig;

    const isDay = state.themeMode === 'light';
    const pal = PALETTE_CATALOG.find((p) => p.id === state.paletteId) ?? PALETTE_CATALOG[0];
    const [sr, sg, sb] = sampleDepthRgb(0.05, state.paletteId, state.themeMode);
    const [mr, mg, mb] = sampleDepthRgb(0.5, state.paletteId, state.themeMode);
    const [br, bg, bb] = sampleDepthRgb(0.95, state.paletteId, state.themeMode);

    const cutColIdx = Math.max(0, SIZE_TIERS_CM.indexOf(state.minSizeCm as (typeof SIZE_TIERS_CM)[number]));
    const handleLeftPct = cutColIdx * (100 / SIZE_BANDS);
    const depthRows = state.depthShade ? Array.from({ length: DEPTH_BANDS }, (_, i) => i) : [2];

    const rowsHtml = depthRows
      .map((dIdx) => {
        const dFrac = state.depthShade ? (dIdx + 0.5) / DEPTH_BANDS : 0.72;
        const [dr, dg, db] = sampleDepthRgb(dFrac, state.paletteId, state.themeMode);
        const cells = SIZE_TIERS_CM.map((cm, tierIdx) => {
          const qSize = (tierIdx + 0.5) / SIZE_BANDS;
          const [cr, cg, cb] = state.depthShade
            ? isDay
              ? applySizeTierDayRgb(dr, dg, db, tierIdx)
              : applySizeTierDarkRgb(dr, dg, db, tierIdx)
            : isDay
              ? applySizeTierDayRgb(dr, dg, db, tierIdx)
              : sampleStops(pal.stops, qSize);
          const grayed = cm < state.minSizeCm;
          return `<span class="s21-cell ${grayed ? 'grayed' : ''}" data-sz="${cm}" style="background:rgb(${Math.round(cr)},${Math.round(cg)},${Math.round(cb)})"></span>`;
        }).join('');
        return `<div class="s21-drow ${state.depthShade ? '' : 'mode-1d'}">${cells}</div>`;
      })
      .join('');

    this.root.innerHTML = `
      <div class="s21-head">
        <span class="s21-title">${state.depthShade ? 'Depth (m)' : 'Echo'}</span>
        <span class="mono" style="font-size:8.5px;color:var(--ink-muted)">${state.minSizeCm > 15 ? `&lt;${state.minSizeCm} gray` : 'All color'}</span>
      </div>
      <div class="s21-body">
        <div class="s21-depth-col mono">
          ${
            state.depthShade
              ? `<span style="color:rgb(${sr},${sg},${sb})">0m</span>
                 <span style="color:rgb(${mr},${mg},${mb})">${(waterD * 0.5).toFixed(1)}</span>
                 <span style="color:rgb(${br},${bg},${bb})">${waterD.toFixed(1)}m</span>`
              : `<span style="color:var(--ink-muted)">Echo</span>`
          }
        </div>
        <div class="s21-matrix-wrap" data-s21-drag>
          ${rowsHtml}
          <div class="s21-vhandle" style="left:${handleLeftPct}%">
            <div class="s21-vhandle-line"></div>
            <div class="s21-vhandle-grip mono">↔</div>
          </div>
        </div>
      </div>
      <div class="s21-size-row">
        <span></span>
        <div class="s21-size-btns">
          ${SIZE_TIERS_CM.map((cm) => {
            const lbl = cm === 15 ? 'All' : cm === 80 ? '80+' : String(cm);
            const active = cm === state.minSizeCm;
            const grayed = cm < state.minSizeCm;
            return `<button type="button" class="s21-szbtn mono ${active ? 'active' : ''} ${grayed ? 'grayed' : ''}" data-sz="${cm}">${lbl}</button>`;
          }).join('')}
        </div>
      </div>
      <div class="s21-size-row">
        <span></span>
        <div class="s21-foot">
          <span class="s21-title" style="font-size:8.5px">Size (cm)</span>
          <span>drag ↔ or tap</span>
        </div>
      </div>
    `;

    const dragZone = this.root.querySelector<HTMLElement>('[data-s21-drag]');
    if (dragZone) {
      const applyX = (clientX: number) => {
        const rect = dragZone.getBoundingClientRect();
        if (rect.width <= 1) return;
        const rel = Math.max(0, Math.min(0.999, (clientX - rect.left) / rect.width));
        const nextCm = SIZE_TIERS_CM[Math.floor(rel * SIZE_TIERS_CM.length)];
        if (nextCm !== undefined && nextCm !== this.currentMinSize) {
          this.currentMinSize = nextCm;
          this.onChangeMinSize(nextCm);
        }
      };
      dragZone.onpointerdown = (e) => {
        dragZone.setPointerCapture(e.pointerId);
        applyX(e.clientX);
      };
      dragZone.onpointermove = (e) => {
        if (e.buttons & 1) applyX(e.clientX);
      };
    }
  }
}
