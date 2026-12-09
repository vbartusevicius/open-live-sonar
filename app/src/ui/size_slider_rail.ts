import { NORDIC_THEMES, SIZE_TIERS_CM, type UiThemeMode } from './theme.js';

export const SIZE_FILTER_STEPS = SIZE_TIERS_CM;

function formatSizeBadge(cm: number): string {
  if (cm <= 15) return 'All';
  if (cm >= 80) return '80+';
  return `≥${cm}`;
}
export class SizeSliderRailView {
  private readonly root: HTMLElement;
  private readonly valEl: HTMLElement;
  private readonly inputEl: HTMLInputElement;
  private readonly dotEl: HTMLElement;
  private lastSig = '';

  constructor(
    root: HTMLElement,
    initialMinSizeCm: number,
    onChange: (minSizeCm: number) => void,
  ) {
    this.root = root;
    const initIdx = Math.max(0, SIZE_FILTER_STEPS.indexOf(initialMinSizeCm as (typeof SIZE_FILTER_STEPS)[number]));
    this.root.innerHTML = `
      <span class="srail-k">SIZE</span>
      <strong id="srail-val" class="srail-v">${formatSizeBadge(initialMinSizeCm)}</strong>
      <div class="srail-track-wrap">
        <input id="srail-input" class="srail-input" type="range" min="0" max="4" step="1" value="${initIdx}" aria-label="Minimum colored fish size" />
        <div class="srail-ticks" aria-hidden="true">
          <span>80+</span><span>60</span><span>45</span><span>30</span><span>All</span>
        </div>
      </div>
      <div class="srail-foot" title="Smaller fish shown in gray">
        <span id="srail-dot" class="srail-dot"></span>
        <span>Gray</span>
      </div>
    `;

    this.valEl = this.root.querySelector('#srail-val') as HTMLElement;
    this.inputEl = this.root.querySelector('#srail-input') as HTMLInputElement;
    this.dotEl = this.root.querySelector('#srail-dot') as HTMLElement;

    this.inputEl.oninput = () => {
      const idx = Math.max(0, Math.min(SIZE_FILTER_STEPS.length - 1, Number(this.inputEl.value)));
      onChange(SIZE_FILTER_STEPS[idx]);
    };
  }

  sync(minSizeCm: number, themeMode: UiThemeMode): void {
    const sig = `${minSizeCm}|${themeMode}`;
    if (sig === this.lastSig) return;
    this.lastSig = sig;

    const idx = Math.max(0, SIZE_FILTER_STEPS.indexOf(minSizeCm as (typeof SIZE_FILTER_STEPS)[number]));
    this.inputEl.value = String(idx);
    this.valEl.textContent = formatSizeBadge(minSizeCm);

    const t = NORDIC_THEMES[themeMode];
    const g = Math.round(Math.max(0.05, Math.min(0.92, t.grayFloor + 0.3 * t.grayGain)) * 255);
    this.dotEl.style.background = `rgb(${g},${g},${g})`;
  }
}
