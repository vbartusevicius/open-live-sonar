import { type AppController } from '../app_controller.js';
import { OtaUploader } from '../control/ota_uploader.js';
import { PaletteId } from '../dsp/types.js';
import { WaveformMode } from '../protocol/types.js';
import { type WebSocketSonarTransport } from '../transport/ws_transport.js';
import { type TargetWaterLayer } from './imu_guidance.js';

export interface ControlsViewCallbacks {
  onConnectWs(url: string): void;
  onDisconnectWs(): void;
  onToggleDemo(channels: 32 | 128 | null): void;
  onReplayBlob(blob: Uint8Array): void;
}

// High-contrast wet-finger (>=48px tap targets) UI panel for CONTROL, TVG/MTI, Replay & OTA (UI-3, SW-1).
export class ControlsView {
  private readonly root: HTMLElement;
  private readonly controller: AppController;
  private readonly wsTransport: WebSocketSonarTransport;
  private readonly callbacks: ControlsViewCallbacks;
  private activeDemo: 32 | 128 | null = null;

  constructor(
    root: HTMLElement,
    controller: AppController,
    wsTransport: WebSocketSonarTransport,
    callbacks: ControlsViewCallbacks,
  ) {
    this.root = root;
    this.controller = controller;
    this.wsTransport = wsTransport;
    this.callbacks = callbacks;
    this.render();
    this.bindEvents();
  }

  private render(): void {
    this.root.innerHTML = `
      <section class="panel-group">
        <h2>LINK &amp; MODE</h2>
        <div class="row">
          <input id="ws-url" type="text" value="ws://127.0.0.1:8080" aria-label="WebSocket URL" />
          <button id="btn-connect" class="btn primary">CONNECT</button>
          <button id="btn-disconnect" class="btn">STOP</button>
        </div>
        <div class="row">
          <button id="btn-demo-32" class="btn">DEMO 32CH</button>
          <button id="btn-demo-128" class="btn">DEMO 128CH</button>
          <button id="btn-rec" class="btn">REC</button>
          <button id="btn-save-rec" class="btn">SAVE .FLS1</button>
        </div>
        <label class="file-btn btn">LOAD REPLAY (.FLS1)<input id="replay-file" type="file" /></label>
      </section>

      <section class="panel-group">
        <h2>HEAD CONTROL (FLS1)</h2>
        <label class="slider-row"><span>RANGE <strong id="val-range">20 m</strong></span>
          <input id="ctrl-range" type="range" min="5" max="60" step="1" value="20" />
        </label>
        <label class="slider-row"><span>TX DRIVE <strong id="val-vpp">100 Vpp</strong></span>
          <input id="ctrl-vpp" type="range" min="50" max="200" step="5" value="100" />
        </label>
        <div class="row">
          <button id="btn-wf-chirp" class="btn active">LFM CHIRP</button>
          <button id="btn-wf-cw" class="btn">CW</button>
          <button id="btn-rearm" class="btn danger">RE-ARM HV</button>
        </div>
      </section>

      <section class="panel-group">
        <h2>WASM DSP · TVG · MTI</h2>
        <label class="slider-row"><span>GAIN <strong id="val-gain">0 dB</strong></span>
          <input id="dsp-gain" type="range" min="-20" max="30" step="1" value="0" />
        </label>
        <label class="slider-row"><span>CLUTTER <strong id="val-clutter">35%</strong></span>
          <input id="dsp-clutter" type="range" min="0" max="100" step="5" value="35" />
        </label>
        <div class="row">
          <select id="dsp-palette" aria-label="Color palette">
            <option value="${PaletteId.AmberGold}">AMBER GOLD</option>
            <option value="${PaletteId.CopperIce}">COPPER ICE</option>
            <option value="${PaletteId.HighContrastMono}">SUNLIGHT MONO</option>
            <option value="${PaletteId.BlueFire}">BLUE FIRE</option>
          </select>
          <button id="btn-mti" class="btn">MTI ONLY: OFF</button>
        </div>
        <div class="row">
          <button data-layer="surface" class="btn layer-btn">SURFACE</button>
          <button data-layer="mid" class="btn layer-btn active">MID</button>
          <button data-layer="bottom" class="btn layer-btn">BOTTOM</button>
        </div>
      </section>

      <section class="panel-group">
        <h2>WI-FI OTA FLASH (SW-1 · &ge;0x200000)</h2>
        <label class="file-btn btn">SELECT .BIT<input id="ota-file" type="file" accept=".bit,.bin" /></label>
        <button id="btn-ota-flash" class="btn warn">FLASH PRIMARY SLOT</button>
        <div id="ota-status" class="ota-status">Golden slot 0x000000–0x1FFFFF write-protected</div>
      </section>
    `;
  }

  private bindEvents(): void {
    const q = <T extends HTMLElement>(id: string) => this.root.querySelector(`#${id}`) as T;

    q<HTMLButtonElement>('btn-connect').onclick = () => {
      this.activeDemo = null;
      this.callbacks.onToggleDemo(null);
      this.callbacks.onConnectWs(q<HTMLInputElement>('ws-url').value.trim());
    };
    q<HTMLButtonElement>('btn-disconnect').onclick = () => {
      this.activeDemo = null;
      this.callbacks.onToggleDemo(null);
      this.callbacks.onDisconnectWs();
    };
    q<HTMLButtonElement>('btn-demo-32').onclick = () => {
      this.activeDemo = this.activeDemo === 32 ? null : 32;
      this.callbacks.onToggleDemo(this.activeDemo);
    };
    q<HTMLButtonElement>('btn-demo-128').onclick = () => {
      this.activeDemo = this.activeDemo === 128 ? null : 128;
      this.callbacks.onToggleDemo(this.activeDemo);
    };

    const recBtn = q<HTMLButtonElement>('btn-rec');
    recBtn.onclick = () => {
      if (this.controller.recorder.isRecording) {
        this.controller.recorder.stop();
        recBtn.textContent = 'REC';
        recBtn.classList.remove('danger');
      } else {
        this.controller.recorder.start();
        recBtn.textContent = 'REC ●';
        recBtn.classList.add('danger');
      }
    };

    q<HTMLButtonElement>('btn-save-rec').onclick = () => {
      const data = this.controller.recorder.exportCapture();
      const blob = new Blob([data], { type: 'application/octet-stream' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `fls-capture-${Date.now()}.fls1`;
      a.click();
      URL.revokeObjectURL(a.href);
    };

    q<HTMLInputElement>('replay-file').onchange = async (ev) => {
      const file = (ev.target as HTMLInputElement).files?.[0];
      if (!file) return;
      this.callbacks.onReplayBlob(new Uint8Array(await file.arrayBuffer()));
    };

    q<HTMLInputElement>('ctrl-range').oninput = (ev) => {
      const rangeM = Number((ev.target as HTMLInputElement).value);
      q<HTMLElement>('val-range').textContent = `${rangeM} m`;
      this.controller.applyControl({ rangeM });
    };
    q<HTMLInputElement>('ctrl-vpp').oninput = (ev) => {
      const txVpp = Number((ev.target as HTMLInputElement).value);
      q<HTMLElement>('val-vpp').textContent = `${txVpp} Vpp`;
      this.controller.applyControl({ txVpp });
    };
    const btnChirp = q<HTMLButtonElement>('btn-wf-chirp');
    const btnCw = q<HTMLButtonElement>('btn-wf-cw');
    btnChirp.onclick = () => {
      btnChirp.classList.add('active');
      btnCw.classList.remove('active');
      this.controller.applyControl({ waveformMode: WaveformMode.LFM_CHIRP });
    };
    btnCw.onclick = () => {
      btnCw.classList.add('active');
      btnChirp.classList.remove('active');
      this.controller.applyControl({ waveformMode: WaveformMode.CW });
    };
    q<HTMLButtonElement>('btn-rearm').onclick = () => this.controller.rearmHv();

    q<HTMLInputElement>('dsp-gain').oninput = (ev) => {
      const gainDb = Number((ev.target as HTMLInputElement).value);
      q<HTMLElement>('val-gain').textContent = `${gainDb} dB`;
      this.controller.updateDisplayOptions({ tvg: { gainDb } });
    };
    q<HTMLInputElement>('dsp-clutter').oninput = (ev) => {
      const pct = Number((ev.target as HTMLInputElement).value);
      q<HTMLElement>('val-clutter').textContent = `${pct}%`;
      this.controller.updateDisplayOptions({ clutter: { clutterSuppression: pct / 100 } });
    };
    q<HTMLSelectElement>('dsp-palette').onchange = (ev) => {
      const palette = Number((ev.target as HTMLSelectElement).value) as PaletteId;
      this.controller.updateDisplayOptions({ palette });
    };
    const btnMti = q<HTMLButtonElement>('btn-mti');
    btnMti.onclick = () => {
      const next = !this.controller.processingOptions.clutter.mtiEnabled;
      this.controller.updateDisplayOptions({ clutter: { mtiEnabled: next } });
      btnMti.textContent = next ? 'MTI ONLY: ON' : 'MTI ONLY: OFF';
      btnMti.classList.toggle('active', next);
    };

    for (const btn of this.root.querySelectorAll<HTMLButtonElement>('.layer-btn')) {
      btn.onclick = () => {
        for (const other of this.root.querySelectorAll('.layer-btn')) other.classList.remove('active');
        btn.classList.add('active');
        this.controller.updateDisplayOptions({
          targetLayer: btn.dataset.layer as TargetWaterLayer,
        });
      };
    }

    q<HTMLButtonElement>('btn-ota-flash').onclick = async () => {
      const file = q<HTMLInputElement>('ota-file').files?.[0];
      const statusEl = q<HTMLElement>('ota-status');
      if (!file) {
        statusEl.textContent = 'Select an ECP5 .bit bitstream first.';
        return;
      }
      try {
        const bytes = new Uint8Array(await file.arrayBuffer());
        const uploader = new OtaUploader(this.wsTransport);
        const res = await this.controller.uploadFirmware(uploader, bytes, (p) => {
          statusEl.textContent = `OTA ${p.stage.toUpperCase()} ${p.percent}% (${p.completedUnits}/${p.totalUnits})`;
        });
        statusEl.textContent = `OTA OK: ${res.bytesWritten} B · CRC 0x${res.crc32.toString(16)}`;
      } catch (err) {
        statusEl.textContent = `OTA FAILED: ${(err as Error).message}`;
      }
    };
  }
}
