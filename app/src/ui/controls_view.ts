import { type AppController } from '../app_controller.js';
import { PALETTE_CATALOG, type PaletteId } from '../dsp/types.js';
import { ApodizationWindow, WaveformMode } from '../protocol/types.js';
import { buildDockHtml, buildTuneDrawerHtml, TRAILS_STEPS } from './controls_template.js';
import { type TargetWaterLayer } from './imu_guidance.js';

export interface ControlsViewCallbacks {
  onTogglePause(): boolean;
  onToggleGrid(): boolean;
  onToggleRecording(): boolean;
  onOpenSystem(): void;
}

// Tier 1 HUD quick-dock + Tier 2 non-modal Live Tuning rail (DSP / COLOR / CARRIER).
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
  ) {
    this.dockRoot = dockRoot;
    this.tuneRoot = tuneRoot;
    this.controller = controller;
    this.callbacks = callbacks;
    const pal = PALETTE_CATALOG[this.controller.processingOptions.palette] ?? PALETTE_CATALOG[0];
    this.dockRoot.innerHTML = buildDockHtml(this.controller.control.current.rangeM, pal);
    this.tuneRoot.innerHTML = buildTuneDrawerHtml(pal, this.trailsIdx);
    this.bindEvents();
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
    if (lbl) lbl.textContent = recording ? 'REC ●' : 'REC';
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
      qt('val-gain').textContent = `${clamped >= 0 ? '+' : ''}${clamped} dB`;
      qt<HTMLInputElement>('dsp-gain').value = String(clamped);
    };
    qd('dock-gain-dec').onclick = () => setGain(this.controller.processingOptions.tvg.gainDb - 2);
    qd('dock-gain-inc').onclick = () => setGain(this.controller.processingOptions.tvg.gainDb + 2);
    qt<HTMLInputElement>('dsp-gain').oninput = (e) => setGain(Number((e.target as HTMLInputElement).value));

    const selectPalette = (id: PaletteId) => {
      this.controller.updateDisplayOptions({ palette: id });
      const meta = PALETTE_CATALOG.find((p) => p.id === id) ?? PALETTE_CATALOG[0];
      qd('dock-pal-lbl').textContent = meta.shortName;
      qd('dock-pal-dot').style.background = meta.stops[3];
      this.tuneRoot.querySelectorAll<HTMLElement>('.palette-card').forEach((el) => {
        el.classList.toggle('active', Number(el.dataset.pal) === id);
      });
    };
    qd('dock-palette').onclick = () => {
      const next = ((this.controller.processingOptions.palette + 1) % PALETTE_CATALOG.length) as PaletteId;
      selectPalette(next);
    };
    this.tuneRoot.querySelectorAll<HTMLElement>('.palette-card').forEach((el) => {
      el.onclick = () => selectPalette(Number(el.dataset.pal) as PaletteId);
    });

    const toggleBoost = () => {
      this.boostOn = !this.boostOn;
      this.controller.updateDisplayOptions({
        tvg: {
          colorGain: this.boostOn ? 1.45 : 1.15,
          colorLimit: this.boostOn ? 0.14 : 0.06,
        },
        clutter: {
          clutterSuppression: this.boostOn ? 0.42 : 0.12,
          noiseReject: this.boostOn ? 3 : 2,
        },
      });
      this.controller.applyControl({ cfExponent: this.boostOn ? 0.5 : 0.0 });
      qd('dock-boost').classList.toggle('active', this.boostOn);
      qt('btn-boost').textContent = this.boostOn ? 'Target boost: On' : 'Target boost: Off';
      qt('btn-boost').classList.toggle('active', this.boostOn);
    };
    qd('dock-boost').onclick = toggleBoost;
    qt('btn-boost').onclick = toggleBoost;

    qd('dock-pause').onclick = () => {
      const paused = this.callbacks.onTogglePause();
      qd('dock-pause').textContent = paused ? 'Resume' : 'Pause';
      qd('dock-pause').classList.toggle('active', paused);
    };
    qd('dock-rec').onclick = () => {
      const rec = this.callbacks.onToggleRecording();
      this.syncRecordingUi(rec);
    };
    qd('dock-tune').onclick = () => this.setTuneOpen(!this.tuneOpen);
    qt('tune-close').onclick = () => this.setTuneOpen(false);
    qd('dock-sys').onclick = () => {
      this.setTuneOpen(false);
      this.callbacks.onOpenSystem();
    };

    // Tier 2 tabs: DSP / COLOR / CARRIER
    this.tuneRoot.querySelectorAll<HTMLElement>('.tab-btn').forEach((btn) => {
      btn.onclick = () => {
        this.activeTab = btn.dataset.tab as 'dsp' | 'color' | 'carrier';
        this.tuneRoot.querySelectorAll('.tab-btn').forEach((b) => b.classList.toggle('active', b === btn));
        this.tuneRoot.querySelectorAll<HTMLElement>('.tab-pane').forEach((p) => {
          p.classList.toggle('active', p.dataset.pane === this.activeTab);
        });
      };
    });

    // DSP tab controls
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

    // COLOR & Depth Ref tab controls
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

    // CARRIER (Pre-DSP FPGA hardware controls via live FLS1 CONTROL v1.1)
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
