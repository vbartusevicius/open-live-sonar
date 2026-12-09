import { type AppController } from '../app_controller.js';
import { PALETTE_CATALOG, type PaletteId } from '../dsp/types.js';
import { ApodizationWindow, WaveformMode } from '../protocol/types.js';
import { buildDockHtml, buildTuneDrawerHtml, TRAILS_STEPS } from './controls_template.js';
import { type TargetWaterLayer } from './imu_guidance.js';
import { type UiThemeMode } from './theme.js';

export interface ControlsViewCallbacks {
  onTogglePause(): boolean;
  onToggleGrid(): boolean;
  onToggleRecording(): boolean;
  onSetTheme(mode: UiThemeMode): void;
  onSetMinSizeCm(minSizeCm: number): void;
  onToggleSunContrast(): boolean;
  onToggleDepthShade(): boolean;
  onToggleLegend(): boolean;
  onOpenSystem(): void;
}

// Tier 1 slim quick-dock (distance, gain dB, boost, depth, scale, rec, menu) + Tier 2 slide-over drawer.
export class ControlsView {
  private readonly dockRoot: HTMLElement;
  private readonly tuneRoot: HTMLElement;
  private readonly controller: AppController;
  private readonly callbacks: ControlsViewCallbacks;
  private trailsIdx = 1;
  private tuneOpen = false;
  private boostOn = false;
  private activeTab: 'dsp' | 'color' | 'carrier' = 'dsp';

  constructor(
    dockRoot: HTMLElement,
    tuneRoot: HTMLElement,
    controller: AppController,
    callbacks: ControlsViewCallbacks,
    initialTheme: UiThemeMode = 'dark',
    initialMinSizeCm = 30,
  ) {
    this.dockRoot = dockRoot;
    this.tuneRoot = tuneRoot;
    this.controller = controller;
    this.callbacks = callbacks;
    const pal = PALETTE_CATALOG[this.controller.processingOptions.palette] ?? PALETTE_CATALOG[0];
    this.dockRoot.innerHTML = buildDockHtml(this.controller.control.current.rangeM);
    this.tuneRoot.innerHTML = buildTuneDrawerHtml(pal, this.trailsIdx, initialTheme, initialMinSizeCm);
    this.bindEvents();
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
    const recBtn = this.dockRoot.querySelector<HTMLElement>('#dock-rec');
    const lbl = this.dockRoot.querySelector<HTMLElement>('#dock-rec-lbl');
    recBtn?.classList.toggle('recording', recording);
    if (lbl) lbl.textContent = recording ? 'Stop' : 'Rec';
  }

  syncThemeUi(mode: UiThemeMode): void {
    this.tuneRoot.querySelectorAll<HTMLElement>('#seg-theme .seg-btn').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.theme === mode);
    });
  }

  syncDepthUi(on: boolean): void {
    this.dockRoot.querySelector('#dock-depth-shade')?.classList.toggle('active', on);
  }

  syncLegendUi(open: boolean): void {
    this.dockRoot.querySelector('#dock-legend')?.classList.toggle('active', open);
  }

  syncMinSizeUi(minSizeCm: number): void {
    this.tuneRoot.querySelectorAll<HTMLElement>('#seg-minsize .seg-btn').forEach((btn) => {
      btn.classList.toggle('active', Number(btn.dataset.mincm) === minSizeCm);
    });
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
      const formatted = `${clamped >= 0 ? '+' : ''}${clamped} dB`;
      qd('dock-gain-val').textContent = formatted;
      qt('val-gain').textContent = formatted;
      qt<HTMLInputElement>('dsp-gain').value = String(clamped);
    };
    qd('dock-gain-dec').onclick = () => setGain(this.controller.processingOptions.tvg.gainDb - 2);
    qd('dock-gain-inc').onclick = () => setGain(this.controller.processingOptions.tvg.gainDb + 2);
    qt<HTMLInputElement>('dsp-gain').oninput = (e) => setGain(Number((e.target as HTMLInputElement).value));

    this.tuneRoot.querySelectorAll<HTMLElement>('.palette-card').forEach((el) => {
      el.onclick = () => {
        const id = Number(el.dataset.pal) as PaletteId;
        this.controller.updateDisplayOptions({ palette: id });
        this.tuneRoot.querySelectorAll<HTMLElement>('.palette-card').forEach((card) => {
          card.classList.toggle('active', Number(card.dataset.pal) === id);
        });
      };
    });

    qd('dock-boost').onclick = () => {
      this.boostOn = !this.boostOn;
      this.controller.updateDisplayOptions({
        tvg: {
          colorGain: this.boostOn ? 1.50 : 1.15,
          colorLimit: this.boostOn ? 0.14 : 0.06,
        },
        clutter: {
          clutterSuppression: this.boostOn ? 0.42 : 0.12,
          noiseReject: this.boostOn ? 3 : 2,
        },
      });
      this.controller.applyControl({ cfExponent: this.boostOn ? 0.5 : 0.0 });
      qd('dock-boost').classList.toggle('active', this.boostOn);
    };
    qd('dock-depth-shade').onclick = () => {
      const on = this.callbacks.onToggleDepthShade();
      this.syncDepthUi(on);
    };
    qd('dock-legend').onclick = () => {
      const open = this.callbacks.onToggleLegend();
      this.syncLegendUi(open);
    };
    qd('dock-rec').onclick = () => {
      const rec = this.callbacks.onToggleRecording();
      this.syncRecordingUi(rec);
    };
    qd('dock-tune').onclick = () => this.setTuneOpen(!this.tuneOpen);
    qt('tune-close').onclick = () => this.setTuneOpen(false);
    const openSys = () => {
      this.setTuneOpen(false);
      this.callbacks.onOpenSystem();
    };
    qd('dock-sys').onclick = openSys;
    qt('drawer-sys').onclick = openSys;

    qt('dock-pause').onclick = () => {
      const paused = this.callbacks.onTogglePause();
      qt('dock-pause').textContent = paused ? 'Resume Scan' : 'Pause Scan';
      qt('dock-pause').classList.toggle('active', paused);
    };

    // Drawer tabs: DSP / Display / Transmitter
    this.tuneRoot.querySelectorAll<HTMLElement>('.tab-btn').forEach((btn) => {
      btn.onclick = () => {
        this.activeTab = btn.dataset.tab as 'dsp' | 'color' | 'carrier';
        this.tuneRoot.querySelectorAll('.tab-btn').forEach((b) => b.classList.toggle('active', b === btn));
        this.tuneRoot.querySelectorAll<HTMLElement>('.tab-pane').forEach((p) => {
          p.classList.toggle('active', p.dataset.pane === this.activeTab);
        });
      };
    });

    qt<HTMLInputElement>('dsp-cgain').oninput = (e) => {
      const pct = Number((e.target as HTMLInputElement).value);
      qt('val-cgain').textContent = `${pct}%`;
      this.controller.updateDisplayOptions({ tvg: { colorGain: pct / 100 } });
    };
    qt<HTMLInputElement>('dsp-climit').oninput = (e) => {
      const pct = Number((e.target as HTMLInputElement).value);
      qt('val-climit').textContent = `${pct}%`;
      this.controller.updateDisplayOptions({ tvg: { colorLimit: pct / 100 } });
    };
    qt<HTMLInputElement>('dsp-clutter').oninput = (e) => {
      const pct = Number((e.target as HTMLInputElement).value);
      qt('val-clutter').textContent = `${pct}%`;
      this.controller.updateDisplayOptions({ clutter: { clutterSuppression: pct / 100 } });
    };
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

    // Display tab (Night/Day, Palette, Min Fish Size, IMU Tilt Target, Grid, Sun Punch)
    this.bindSeg('#seg-theme', (el) => {
      this.callbacks.onSetTheme(el.dataset.theme as UiThemeMode);
    });
    this.bindSeg('#seg-minsize', (el) => {
      this.callbacks.onSetMinSizeCm(Number(el.dataset.mincm));
    });
    this.bindSeg('#seg-layer', (el) => {
      this.controller.updateDisplayOptions({ targetLayer: el.dataset.layer as TargetWaterLayer });
    });
    qt<HTMLInputElement>('view-hdepth').oninput = (e) => {
      const m = Number((e.target as HTMLInputElement).value) / 10;
      qt('val-hdepth').textContent = `${m.toFixed(1)} m`;
      this.controller.updateDisplayOptions({ headDepthM: m });
    };
    qt<HTMLInputElement>('view-wdepth').oninput = (e) => {
      const m = Number((e.target as HTMLInputElement).value) / 10;
      qt('val-wdepth').textContent = `${m.toFixed(1)} m`;
      this.controller.updateDisplayOptions({ waterDepthM: m });
    };
    qt('btn-grid').onclick = () => {
      const on = this.callbacks.onToggleGrid();
      qt('btn-grid').textContent = on ? 'Grid: On' : 'Grid: Off';
      qt('btn-grid').classList.toggle('active', on);
    };
    qt('btn-sun-contrast').onclick = () => {
      const on = this.callbacks.onToggleSunContrast();
      qt('btn-sun-contrast').textContent = on ? 'Sun Punch: On' : 'Sun Punch';
      qt('btn-sun-contrast').classList.toggle('active', on);
    };

    // Transmitter (FPGA hardware controls via FLS1 CONTROL v1.1)
    qt<HTMLInputElement>('ctrl-vpp').oninput = (e) => {
      const txVpp = Number((e.target as HTMLInputElement).value);
      qt('val-vpp').textContent = `${txVpp} Vpp`;
      this.controller.applyControl({ txVpp });
    };
    this.bindSeg('#seg-pga', (el) => {
      this.controller.applyControl({ rxPgaCode: Number(el.dataset.pga) });
    });
    this.bindSeg('#seg-cf', (el) => {
      this.controller.applyControl({ cfExponent: Number(el.dataset.cf) });
    });
    this.bindSeg('#seg-win', (el) => {
      this.controller.applyControl({ windowMode: Number(el.dataset.win) as ApodizationWindow });
    });
    qt<HTMLInputElement>('ctrl-burst').oninput = (e) => {
      const burstCycles = Number((e.target as HTMLInputElement).value);
      qt('val-burst').textContent = `${burstCycles} cyc`;
      this.controller.applyControl({ burstCycles });
    };
    qt<HTMLInputElement>('ctrl-blank').oninput = (e) => {
      const blankingM = Number((e.target as HTMLInputElement).value) / 10;
      qt('val-blank').textContent = `${blankingM.toFixed(1)} m`;
      this.controller.applyControl({ blankingM });
    };
    qt('btn-wf-chirp').onclick = () => {
      qt('btn-wf-chirp').classList.add('active');
      qt('btn-wf-cw').classList.remove('active');
      this.controller.applyControl({ waveformMode: WaveformMode.LFM_CHIRP });
    };
    qt('btn-wf-cw').onclick = () => {
      qt('btn-wf-cw').classList.add('active');
      qt('btn-wf-chirp').classList.remove('active');
      this.controller.applyControl({ waveformMode: WaveformMode.CW });
    };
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
