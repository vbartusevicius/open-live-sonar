import { type AppController } from '../app_controller.js';
import { PALETTE_CATALOG, type PaletteId } from '../dsp/types.js';
import {
  buildDockHtml,
  buildTuneDrawerHtml,
  formatSizeShort,
  ICON_MOON,
  ICON_SUN,
  TRAILS_STEPS,
  type ViewModeSelection,
  WATER_CLARITY_PRESETS,
  type WaterClarityPreset,
} from './controls_template.js';
import { type TargetWaterLayer } from './imu_guidance.js';
import { sampleDepthRgb, type UiThemeMode } from './theme.js';

export interface ControlsViewCallbacks {
  onTogglePause(): boolean;
  onToggleGrid(): boolean;
  onToggleRecording(): boolean;
  onToggleTheme(): UiThemeMode;
  onToggleSunContrast(): boolean;
  onToggleDepthShade(): boolean;
  onToggleLegend(): boolean;
  onSetViewMode(mode: ViewModeSelection): void;
  onOpenSystem(): void;
}

function setSliderFill(input: HTMLInputElement): void {
  const min = Number(input.min || 0);
  const max = Number(input.max || 100);
  const val = Number(input.value || 0);
  const pct = max > min ? Math.round(((val - min) / (max - min)) * 100) : 0;
  input.style.setProperty('--pct', `${pct}%`);
}

// Tier 1 Two-Thumb Split dock + Tier 2 D2 Compact Tabbed Live Tuning Drawer.
export class ControlsView {
  private readonly dockRoot: HTMLElement;
  private readonly tuneRoot: HTMLElement;
  private readonly controller: AppController;
  private readonly callbacks: ControlsViewCallbacks;
  private trailsIdx = 1;
  private tuneOpen = false;
  private boostOn = false;
  private activeTab: 'image' | 'display' = 'image';

  constructor(
    dockRoot: HTMLElement,
    tuneRoot: HTMLElement,
    controller: AppController,
    callbacks: ControlsViewCallbacks,
    initialTheme: UiThemeMode = 'dark',
    initialMinSizeCm = 30,
    initialViewMode: ViewModeSelection = 'auto',
  ) {
    this.dockRoot = dockRoot;
    this.tuneRoot = tuneRoot;
    this.controller = controller;
    this.callbacks = callbacks;
    const pal = PALETTE_CATALOG[this.controller.processingOptions.palette] ?? PALETTE_CATALOG[0];
    this.dockRoot.innerHTML = buildDockHtml(this.controller.control.current.rangeM, initialMinSizeCm);
    this.tuneRoot.innerHTML = buildTuneDrawerHtml(pal, this.trailsIdx, initialTheme, initialViewMode);
    this.bindEvents();
    this.syncScaleSwatch(pal.id, initialTheme);
  }

  get isBoostOn(): boolean {
    return this.boostOn;
  }

  setTuneOpen(open: boolean): void {
    this.tuneOpen = open;
    this.tuneRoot.classList.toggle('open', open);
    this.dockRoot.querySelector('#dock-tune')?.classList.toggle('active', open);
  }

  syncRecordingUi(recording: boolean): void {
    this.dockRoot.querySelector('#dock-rec')?.classList.toggle('recording', recording);
  }

  syncThemeUi(mode: UiThemeMode): void {
    const btn = this.tuneRoot.querySelector<HTMLElement>('#drawer-theme');
    if (btn) {
      const isDay = mode === 'light';
      btn.innerHTML = `${isDay ? ICON_MOON : ICON_SUN}<span>${isDay ? 'Night' : 'Day'}</span>`;
    }
    this.syncScaleSwatch(this.controller.processingOptions.palette, mode);
  }

  syncDepthUi(on: boolean): void {
    const sw = this.tuneRoot.querySelector<HTMLElement>('#sw-depth');
    if (sw) {
      sw.classList.toggle('on', on);
      sw.setAttribute('aria-pressed', String(on));
    }
  }

  syncLegendUi(open: boolean): void {
    this.dockRoot.querySelector('#dock-legend')?.classList.toggle('active', open);
  }

  syncMinSizeUi(minSizeCm: number): void {
    const lbl = this.dockRoot.querySelector<HTMLElement>('#dock-scale-lbl');
    if (lbl) lbl.textContent = formatSizeShort(minSizeCm);
  }

  syncViewModeUi(mode: ViewModeSelection): void {
    this.tuneRoot.querySelectorAll<HTMLElement>('#seg-vmode .seg-btn').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.vmode === mode);
    });
  }

  private syncScaleSwatch(paletteId: PaletteId, mode: UiThemeMode): void {
    const el = this.dockRoot.querySelector<HTMLElement>('#dock-scale-swatch');
    if (!el) return;
    const stops = [0.05, 0.5, 0.95].map((f) => {
      const [r, g, b] = sampleDepthRgb(f, paletteId, mode);
      return `rgb(${r},${g},${b})`;
    });
    el.style.background = `linear-gradient(180deg, ${stops.join(',')})`;
  }

  private bindEvents(): void {
    const qd = <T extends HTMLElement>(id: string) => this.dockRoot.querySelector(`#${id}`) as T;
    const qt = <T extends HTMLElement>(id: string) => this.tuneRoot.querySelector(`#${id}`) as T;

    const updateRange = (delta: number) => {
      const next = Math.max(5, Math.min(60, this.controller.control.current.rangeM + delta));
      this.controller.applyControl({ rangeM: next });
      qd('dock-rng-val').textContent = `${next} m`;
    };
    qd('dock-rng-dec').onclick = () => updateRange(-5);
    qd('dock-rng-inc').onclick = () => updateRange(5);

    const setGain = (gainDb: number) => {
      const clamped = Math.max(-18, Math.min(24, gainDb));
      this.controller.updateDisplayOptions({ tvg: { gainDb: clamped } });
      qd('dock-gain-val').textContent = `${clamped >= 0 ? '+' : ''}${clamped} dB`;
    };
    qd('dock-gain-dec').onclick = () => setGain(this.controller.processingOptions.tvg.gainDb - 2);
    qd('dock-gain-inc').onclick = () => setGain(this.controller.processingOptions.tvg.gainDb + 2);

    qd('dock-legend').onclick = () => this.syncLegendUi(this.callbacks.onToggleLegend());
    qd('dock-rec').onclick = () => this.syncRecordingUi(this.callbacks.onToggleRecording());
    qd('dock-pause').onclick = () => {
      const paused = this.callbacks.onTogglePause();
      qd('dock-pause').textContent = paused ? 'Resume' : 'Pause';
      qd('dock-pause').classList.toggle('active', paused);
    };
    qd('dock-tune').onclick = () => this.setTuneOpen(!this.tuneOpen);
    qt('tune-close').onclick = () => this.setTuneOpen(false);
    qt('drawer-theme').onclick = () => this.syncThemeUi(this.callbacks.onToggleTheme());
    qt('drawer-sys').onclick = () => {
      this.setTuneOpen(false);
      this.callbacks.onOpenSystem();
    };

    this.tuneRoot.querySelectorAll<HTMLElement>('.tab-btn').forEach((btn) => {
      btn.onclick = () => {
        this.activeTab = btn.dataset.tab as 'image' | 'display';
        this.tuneRoot.querySelectorAll('.tab-btn').forEach((b) => b.classList.toggle('active', b === btn));
        this.tuneRoot.querySelectorAll<HTMLElement>('.tab-pane').forEach((p) => {
          p.classList.toggle('active', p.dataset.pane === this.activeTab);
        });
      };
    });

    this.bindSeg('#seg-clarity', (el) => {
      const key = el.dataset.clarity as WaterClarityPreset;
      const preset = WATER_CLARITY_PRESETS[key];
      if (!preset) return;
      this.boostOn = key === 'murky';
      this.controller.updateDisplayOptions({
        tvg: { colorGain: preset.colorGain, colorLimit: preset.colorLimit },
        clutter: { clutterSuppression: preset.clutterSuppression, noiseReject: preset.noiseReject },
      });
      this.controller.applyControl({ cfExponent: preset.cfExponent });

      const cgain = qt<HTMLInputElement>('dsp-cgain');
      const climit = qt<HTMLInputElement>('dsp-climit');
      const clutter = qt<HTMLInputElement>('dsp-clutter');
      cgain.value = String(Math.round(preset.colorGain * 100));
      climit.value = String(Math.round(preset.colorLimit * 100));
      clutter.value = String(Math.round(preset.clutterSuppression * 100));
      qt('val-cgain').textContent = `${cgain.value}%`;
      qt('val-climit').textContent = `${climit.value}%`;
      qt('val-clutter').textContent = `${clutter.value}%`;
      setSliderFill(cgain);
      setSliderFill(climit);
      setSliderFill(clutter);
      this.tuneRoot.querySelectorAll<HTMLElement>('#seg-nr .seg-btn').forEach((b) => {
        b.classList.toggle('active', Number(b.dataset.nr) === preset.noiseReject);
      });
    });

    const bindSlider = (id: string, valId: string, onPct: (v: number) => void) => {
      const input = qt<HTMLInputElement>(id);
      setSliderFill(input);
      input.oninput = () => {
        const v = Number(input.value);
        qt(valId).textContent = `${v}%`;
        setSliderFill(input);
        onPct(v);
      };
    };
    bindSlider('dsp-clutter', 'val-clutter', (v) =>
      this.controller.updateDisplayOptions({ clutter: { clutterSuppression: v / 100 } }),
    );
    bindSlider('dsp-cgain', 'val-cgain', (v) =>
      this.controller.updateDisplayOptions({ tvg: { colorGain: v / 100 } }),
    );
    bindSlider('dsp-climit', 'val-climit', (v) =>
      this.controller.updateDisplayOptions({ tvg: { colorLimit: v / 100 } }),
    );

    this.bindSeg('#seg-tvg', (el) => {
      this.controller.updateDisplayOptions({ tvg: { spreadingFactor: Number(el.dataset.tvg) } });
    });
    this.bindSeg('#seg-nr', (el) => {
      this.controller.updateDisplayOptions({ clutter: { noiseReject: Number(el.dataset.nr) } });
    });
    this.bindSeg('#seg-trails', (el) => {
      this.trailsIdx = Number(el.dataset.tidx) % TRAILS_STEPS.length;
      this.controller.updateDisplayOptions({ clutter: { trailsDecay: TRAILS_STEPS[this.trailsIdx].decay } });
    });
    this.bindSeg('#seg-mti', (el) => {
      const v = el.dataset.mti;
      this.controller.updateDisplayOptions({
        clutter: { mtiHighlight: v === 'overlay', mtiEnabled: v === 'only' },
      });
    });

    this.bindSeg('#seg-vmode', (el) => {
      this.callbacks.onSetViewMode(el.dataset.vmode as ViewModeSelection);
    });
    this.tuneRoot.querySelectorAll<HTMLElement>('.pal-chip').forEach((el) => {
      el.onclick = () => {
        const id = Number(el.dataset.pal) as PaletteId;
        this.controller.updateDisplayOptions({ palette: id });
        this.tuneRoot.querySelectorAll<HTMLElement>('.pal-chip').forEach((card) => {
          card.classList.toggle('active', Number(card.dataset.pal) === id);
        });
        const mode = (document.documentElement.dataset.theme as UiThemeMode) || 'dark';
        this.syncScaleSwatch(id, mode);
      };
    });
    this.bindSeg('#seg-layer', (el) => {
      this.controller.updateDisplayOptions({ targetLayer: el.dataset.layer as TargetWaterLayer });
    });

    const toggleSwitch = (id: string, fn: () => boolean) => {
      qt(id).onclick = () => {
        const on = fn();
        qt(id).classList.toggle('on', on);
        qt(id).setAttribute('aria-pressed', String(on));
      };
    };
    toggleSwitch('sw-depth', () => this.callbacks.onToggleDepthShade());
    toggleSwitch('sw-grid', () => this.callbacks.onToggleGrid());
    toggleSwitch('sw-sun', () => this.callbacks.onToggleSunContrast());
  }

  private bindSeg(selector: string, onSelect: (el: HTMLElement) => void): void {
    const btns = Array.from(this.tuneRoot.querySelectorAll<HTMLElement>(`${selector} .seg-btn`));
    for (const btn of btns) {
      btn.onclick = () => {
        for (const other of btns) other.classList.toggle('active', other === btn);
        onSelect(btn);
      };
    }
  }
}
