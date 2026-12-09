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

function formatLinkState(raw: string): string {
  if (raw === 'connected') return 'Connected';
  if (raw === 'connecting') return 'Connecting...';
  if (raw === 'error') return 'Link error';
  return 'Offline (Demo)';
}

function formatSlotList(mask: number): string {
  const slots: number[] = [];
  for (let i = 0; i < 4; i++) {
    if (mask & (1 << i)) slots.push(i + 1);
  }
  return slots.length > 0 ? `Slots ${slots.join('+')}` : 'None';
}

// Tier 3 full-screen System & Safety view (Pocket Pod link, HV preconditions, capture, OTA).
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
      btn.textContent = recording ? 'Stop recording' : 'Start recording';
      btn.classList.toggle('danger', recording);
    }
    const st = this.root.querySelector<HTMLElement>('#sys-rec-stats');
    if (st) {
      const n = this.controller.recorder.frameCount;
      st.textContent = recording
        ? `Recording active — ${n} pings captured.`
        : `Idle — ${n} pings buffered.`;
    }
  }

  refreshStatus(): void {
    const diag = this.root.querySelector<HTMLElement>('#sys-diag');
    if (diag) {
      const h = this.controller.streamHealth;
      const st = this.controller.status;
      const tripped = Boolean(st && st.tripFlags !== 0);
      const trips = st && st.tripFlags ? decodeTripFlags(st.tripFlags).join(', ') : 'All clear';
      const temp = st ? `${(st.waterTempCx100 / 100).toFixed(1)} °C` : '--';
      const hv = st ? `+${(st.hvPosVx10 / 10).toFixed(1)}V / -${(st.hvNegVx10 / 10).toFixed(1)}V` : '--';
      const wet = st ? (st.submersionKhz > 10 ? `Submerged (${st.submersionKhz} kHz)` : 'Out of water') : '--';
      const env = st?.housingEnv;
      const humState = !env
        ? '--'
        : env.humidityPct >= 80
          ? `${env.humidityPct.toFixed(1)}% RH · ${env.internalTempC.toFixed(1)} °C — Leak detected`
          : env.humidityPct >= 65
            ? `${env.humidityPct.toFixed(1)}% RH · ${env.internalTempC.toFixed(1)} °C — Elevated`
            : `${env.humidityPct.toFixed(1)}% RH · ${env.internalTempC.toFixed(1)} °C — Dry`;
      const humClass = !env ? '' : env.humidityPct >= 80 ? 'diag-bad' : env.humidityPct >= 65 ? 'diag-warn' : 'diag-ok';
      const tripClass = tripped ? 'diag-bad' : 'diag-ok';

      diag.innerHTML = `
        <div class="diag-row"><span>Link status</span><strong>${formatLinkState(this.wsTransport.state)}</strong></div>
        <div class="diag-row"><span>Transducer array</span><strong>${st ? `${st.channelCount}ch (${formatSlotList(st.activeSlotsMask)})` : '--'}</strong></div>
        <div class="diag-row"><span>Stream packets</span><strong>${h.received} rx · ${h.lost} lost · ${h.malformed} bad</strong></div>
        <div class="diag-row"><span>High-voltage rails</span><strong>${hv}</strong></div>
        <div class="diag-row"><span>Water &amp; submersion</span><strong>${temp} · ${wet}</strong></div>
        <div class="diag-row"><span>Housing seal</span><strong class="${humClass}">${humState}</strong></div>
        <div class="diag-row"><span>Safety interlocks</span><strong class="${tripClass}">${trips}</strong></div>
      `;

      const note = this.root.querySelector<HTMLElement>('#sys-rearm-note');
      if (note) {
        note.textContent = tripped
          ? 'Transmit is locked. Confirm the transducer is submerged and internal humidity is below 65% before re-arming.'
          : 'All safety preconditions clear. High-voltage transmit is armed.';
      }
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
        st.textContent = 'Select a head FPGA bitstream (.bit) first.';
        return;
      }
      try {
        const res = await this.controller.uploadFirmware(
          new OtaUploader(this.wsTransport),
          new Uint8Array(await f.arrayBuffer()),
          (p) => {
            bar.style.width = `${p.percent}%`;
            st.textContent = `Updating (${p.stage}) ${p.percent}% — ${p.completedUnits}/${p.totalUnits}`;
          },
        );
        bar.style.width = '100%';
        st.textContent = `Update complete: ${res.bytesWritten} B verified (CRC 0x${res.crc32.toString(16)}) — rebooting head.`;
      } catch (err) {
        st.textContent = `Update failed: ${(err as Error).message}`;
      }
    };
  }
}
