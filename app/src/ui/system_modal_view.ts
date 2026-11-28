import { type AppController } from '../app_controller.js';
import { OtaUploader } from '../control/ota_uploader.js';
import { type WebSocketSonarTransport } from '../transport/ws_transport.js';
import { buildSystemModalHtml } from './controls_template.js';
import { decodeTripFlags } from './hud_overlay.js';

export interface SystemModalCallbacks {
  onConnectWs(url: string): void;
  onDisconnectWs(): void;
  onToggleDemo(channels: 32 | 128 | null): void;
  onReplayBlob(blob: Uint8Array): void;
  onRecordingToggled(recording: boolean): void;
  onClose(): void;
}

// Tier 3 full-screen System modal (Wi-Fi/Link, HV Safety, Recordings, Firmware OTA) — no live scan needed.
export class SystemModalView {
  private readonly root: HTMLElement;
  private readonly controller: AppController;
  private readonly wsTransport: WebSocketSonarTransport;
  private readonly callbacks: SystemModalCallbacks;
  private open = false;

  constructor(
    root: HTMLElement,
    controller: AppController,
    wsTransport: WebSocketSonarTransport,
    callbacks: SystemModalCallbacks,
  ) {
    this.root = root;
    this.controller = controller;
    this.wsTransport = wsTransport;
    this.callbacks = callbacks;
    this.root.innerHTML = buildSystemModalHtml();
    this.bindEvents();
  }

  setOpen(next: boolean): void {
    this.open = next;
    this.root.classList.toggle('open', next);
    if (next) this.refreshStatus();
  }

  get isOpen(): boolean {
    return this.open;
  }

  setWsUrl(url: string): void {
    const input = this.root.querySelector<HTMLInputElement>('#ws-url');
    if (input) input.value = url;
  }

  syncRecordingUi(recording: boolean): void {
    const btn = this.root.querySelector<HTMLElement>('#btn-rec-sys');
    if (btn) {
      btn.textContent = recording ? 'STOP RECORDING ●' : 'START RECORDING';
      btn.classList.toggle('danger', recording);
    }
    const st = this.root.querySelector<HTMLElement>('#sys-rec-stats');
    if (st) {
      const n = this.controller.recorder.frameCount;
      st.textContent = recording
        ? `Recording active — ${n} FLS1 frames captured.`
        : `Recorder idle — ${n} FLS1 frames buffered.`;
    }
  }

  refreshStatus(): void {
    const diag = this.root.querySelector<HTMLElement>('#sys-diag');
    if (diag) {
      const h = this.controller.streamHealth;
      const st = this.controller.status;
      const trips = st && st.tripFlags ? decodeTripFlags(st.tripFlags).join(', ') : 'NONE (OK)';
      const temp = st ? `${(st.waterTempCx100 / 100).toFixed(1)} °C` : '--';
      const hv = st ? `+${(st.hvPosVx10 / 10).toFixed(1)}V / -${(st.hvNegVx10 / 10).toFixed(1)}V` : '--';
      const sub = st ? `${st.submersionKhz} kHz` : '--';
      const env = st?.housingEnv;
      const humState = !env
        ? '--'
        : env.humidityPct >= 80
          ? `${env.humidityPct.toFixed(1)}% RH · ${env.internalTempC.toFixed(1)} °C (LEAK!)`
          : env.humidityPct >= 65
            ? `${env.humidityPct.toFixed(1)}% RH · ${env.internalTempC.toFixed(1)} °C (WARN)`
            : `${env.humidityPct.toFixed(1)}% RH · ${env.internalTempC.toFixed(1)} °C (DRY)`;
      const humCol = !env
        ? '#e5e7eb'
        : env.humidityPct >= 80
          ? '#ef4444'
          : env.humidityPct >= 65
            ? '#f59e0b'
            : '#e5e7eb';
      diag.innerHTML = `
        <div class="diag-row"><span>Connection</span><strong>${this.wsTransport.state}</strong></div>
        <div class="diag-row"><span>Head array</span><strong>${st ? `${st.channelCount}ch (slots 0x${st.activeSlotsMask.toString(16)})` : '--'}</strong></div>
        <div class="diag-row"><span>Stream</span><strong>${h.received} rx · ${h.lost} lost · ${h.malformed} bad</strong></div>
        <div class="diag-row"><span>HV rails</span><strong>${hv}</strong></div>
        <div class="diag-row"><span>Water &amp; submersion</span><strong>${temp} · ${sub}</strong></div>
        <div class="diag-row"><span>Housing (HDC2080)</span><strong style="color:${humCol}">${humState}</strong></div>
        <div class="diag-row"><span>Safety interlocks</span><strong>${trips}</strong></div>
      `;
    }
    this.syncRecordingUi(this.controller.recorder.isRecording);
  }

  private bindEvents(): void {
    const q = <T extends HTMLElement>(id: string) => this.root.querySelector(`#${id}`) as T;

    q('sys-close').onclick = () => {
      this.setOpen(false);
      this.callbacks.onClose();
    };

    this.root.querySelectorAll<HTMLElement>('.sys-nav').forEach((btn) => {
      btn.onclick = () => {
        const sec = btn.dataset.sec;
        this.root.querySelectorAll('.sys-nav').forEach((b) => b.classList.toggle('active', b === btn));
        this.root.querySelectorAll<HTMLElement>('.sys-sec').forEach((p) => {
          p.classList.toggle('active', p.dataset.secPane === sec);
        });
        this.refreshStatus();
      };
    });

    q('btn-connect').onclick = () => {
      this.callbacks.onToggleDemo(null);
      this.callbacks.onConnectWs(q<HTMLInputElement>('ws-url').value.trim());
      this.setOpen(false);
      this.callbacks.onClose();
    };
    q('btn-disconnect').onclick = () => {
      this.callbacks.onToggleDemo(null);
      this.callbacks.onDisconnectWs();
      this.refreshStatus();
    };
    q('btn-demo-32').onclick = () => {
      this.callbacks.onToggleDemo(32);
      this.setOpen(false);
      this.callbacks.onClose();
    };
    q('btn-demo-128').onclick = () => {
      this.callbacks.onToggleDemo(128);
      this.setOpen(false);
      this.callbacks.onClose();
    };

    q('btn-rearm').onclick = () => {
      this.controller.rearmHv();
      this.refreshStatus();
    };

    q('btn-rec-sys').onclick = () => {
      if (this.controller.recorder.isRecording) {
        this.controller.recorder.stop();
        this.callbacks.onRecordingToggled(false);
      } else {
        this.controller.recorder.start();
        this.callbacks.onRecordingToggled(true);
      }
      this.refreshStatus();
    };

    q('btn-save-rec').onclick = () => {
      const data = this.controller.recorder.exportCapture();
      const blob = new Blob([data], { type: 'application/octet-stream' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `fls-capture-${Date.now()}.fls1`;
      a.click();
      URL.revokeObjectURL(a.href);
    };

    q<HTMLInputElement>('replay-file').onchange = async (e) => {
      const f = (e.target as HTMLInputElement).files?.[0];
      if (!f) return;
      this.callbacks.onReplayBlob(new Uint8Array(await f.arrayBuffer()));
      this.setOpen(false);
      this.callbacks.onClose();
    };

    q('btn-ota-flash').onclick = async () => {
      const f = q<HTMLInputElement>('ota-file').files?.[0];
      const st = q('ota-status');
      const bar = q('ota-bar');
      if (!f) {
        st.textContent = 'Select an ECP5 .bit bitstream first.';
        return;
      }
      try {
        const res = await this.controller.uploadFirmware(
          new OtaUploader(this.wsTransport),
          new Uint8Array(await f.arrayBuffer()),
          (p) => {
            bar.style.width = `${p.percent}%`;
            st.textContent = `OTA ${p.stage.toUpperCase()} ${p.percent}% (${p.completedUnits}/${p.totalUnits})`;
          },
        );
        bar.style.width = '100%';
        st.textContent = `OTA OK: ${res.bytesWritten} B · CRC 0x${res.crc32.toString(16)} · rebooting head`;
      } catch (err) {
        st.textContent = `OTA FAILED: ${(err as Error).message}`;
      }
    };
  }
}
