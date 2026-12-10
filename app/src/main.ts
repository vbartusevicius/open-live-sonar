import { AppController } from './app_controller.js';
import { PaletteId } from './dsp/types.js';
import { WasmDspEngine } from './dsp/wasm_engine.js';
import { Fls1Codec } from './protocol/codecs.js';
import { ReplayRecorder } from './transport/replay_recorder.js';
import { WebSocketSonarTransport } from './transport/ws_transport.js';
import { type ViewModeSelection } from './ui/controls_template.js';
import { ControlsView } from './ui/controls_view.js';
import { emitSyntheticDemoPing } from './ui/demo_emulator.js';
import { DepthSizeLegendView } from './ui/depth_slice_renderer.js';
import { formatTripAlarmPlain, HudOverlay } from './ui/hud_overlay.js';
import { SystemModalView } from './ui/system_modal_view.js';
import {
  applyUiTheme,
  getInitialUiTheme,
  SIZE_TIERS_CM,
  sizeCmToCutoffNorm,
  type UiThemeMode,
} from './ui/theme.js';
import { WebGL2FanRenderer } from './ui/webgl_fan_renderer.js';
import './ui/styles.css';

const PALETTE_QUERY_MAP: Record<string, PaletteId> = {
  amber: PaletteId.AmberGold,
  emerald: PaletteId.BlackEmerald,
  lava: PaletteId.Lava,
  aqua: PaletteId.Aqua,
  mono: PaletteId.HighContrastMono,
};

function parseViewModeQuery(raw: string | null): ViewModeSelection {
  if (raw === 'perspective' || raw === 'forward' || raw === 'down') return raw;
  return 'auto';
}

async function bootstrap(): Promise<void> {
  const glCanvas = document.getElementById('sonar-gl') as HTMLCanvasElement;
  const hudCanvas = document.getElementById('sonar-hud') as HTMLCanvasElement;
  const faultBtn = document.getElementById('fault-banner') as HTMLButtonElement;
  const legendRoot = document.getElementById('sonar-legend') as HTMLElement;
  const dockRoot = document.getElementById('quick-dock') as HTMLElement;
  const tuneRoot = document.getElementById('tune-drawer') as HTMLElement;
  const sysRoot = document.getElementById('system-modal') as HTMLElement;

  const dsp = await WasmDspEngine.createFromUrl('./wasm/fls_dsp.mjs', './wasm/fls_dsp.wasm');
  const transport = new WebSocketSonarTransport();
  const renderer = new WebGL2FanRenderer(glCanvas);
  const hud = new HudOverlay(hudCanvas);
  const controller = new AppController(dsp, transport, renderer);

  const query = new URLSearchParams(window.location.search);
  const palName = query.get('palette')?.toLowerCase();
  if (palName && palName in PALETTE_QUERY_MAP) {
    controller.updateDisplayOptions({ palette: PALETTE_QUERY_MAP[palName] });
  }

  let paused = false;
  let showGrid = true;
  let sunContrast = false;
  let depthShade = query.get('depth') !== '0';
  let viewModeOverride: ViewModeSelection = parseViewModeQuery(query.get('mode'));
  let recStartMs = 0;

  const rawMin = Number(query.get('mincm') ?? 30);
  let minSizeCm: number = SIZE_TIERS_CM.reduce((best, cur) =>
    Math.abs(cur - (Number.isFinite(rawMin) ? rawMin : 30)) < Math.abs(best - (Number.isFinite(rawMin) ? rawMin : 30))
      ? cur
      : best,
  );
  const isPhoneLandscape = window.innerWidth > window.innerHeight && window.innerHeight <= 500;
  let legendOpen = query.get('scale') === 'open' ? true : query.get('scale') === 'closed' ? false : !isPhoneLandscape;
  let themeMode: UiThemeMode = getInitialUiTheme(query.get('theme'));
  applyUiTheme(themeMode);

  let controlsView!: ControlsView;
  const legendView = new DepthSizeLegendView(legendRoot, (nextCm) => {
    minSizeCm = nextCm;
    controlsView?.syncMinSizeUi(nextCm);
  });

  const syncDockHeight = () => {
    const cluster = dockRoot.querySelector<HTMLElement>('.thumb-cluster');
    const rect = (cluster ?? dockRoot).getBoundingClientRect();
    const clearance = Math.ceil(window.innerHeight - rect.top);
    if (clearance > 24 && clearance < 200) {
      document.documentElement.style.setProperty('--dock-h', `${clearance}px`);
    }
  };
  const resize = () => {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.max(320, Math.floor(window.innerWidth * dpr));
    const h = Math.max(240, Math.floor(window.innerHeight * dpr));
    glCanvas.width = w;
    glCanvas.height = h;
    hudCanvas.width = Math.max(320, Math.floor(window.innerWidth));
    hudCanvas.height = Math.max(240, Math.floor(window.innerHeight));
    renderer.resize(w, h);
    hud.resize(hudCanvas.width, hudCanvas.height);
    syncDockHeight();
  };
  resize();
  window.addEventListener('resize', resize);

  let demoTimer: ReturnType<typeof setInterval> | null = null;
  let demoChannels: 32 | 128 | null = null;
  let demoPing = 0;
  let demoSeq = 1;
  const demoCodec = new Fls1Codec();

  const emitOneDemo = () => {
    if (demoChannels === null) return;
    const mode = viewModeOverride === 'auto' ? 'perspective' : viewModeOverride;
    demoSeq = emitSyntheticDemoPing(controller, demoCodec, demoChannels, mode, demoPing++, demoSeq);
  };

  const setDemo = (channels: 32 | 128 | null) => {
    demoChannels = channels;
    if (demoTimer !== null) {
      clearInterval(demoTimer);
      demoTimer = null;
    }
    if (channels !== null) {
      transport.disconnect();
      controller.resetSession();
      demoSeq = 1;
      demoPing = 0;
      emitOneDemo();
      demoTimer = setInterval(() => {
        if (!paused) emitOneDemo();
      }, 90);
    }
  };

  const systemModal = new SystemModalView(sysRoot, controller, transport, {
    onConnectWs: (url) => transport.connect(url),
    onDisconnectWs: () => transport.disconnect(),
    onToggleDemo: setDemo,
    onReplayBlob: (blob) => {
      setDemo(null);
      transport.disconnect();
      controller.resetSession();
      for (const frame of ReplayRecorder.parseCapture(blob)) {
        controller.ingestRawFrame(frame);
      }
      controller.flushPendingPing();
    },
    onRecordingToggled: (rec) => {
      if (rec) recStartMs = Date.now();
      controlsView.syncRecordingUi(rec);
    },
    onClose: () => {},
  });

  faultBtn.onclick = () => {
    controlsView.setTuneOpen(false);
    systemModal.setOpen(true, 'safety');
  };

  controlsView = new ControlsView(
    dockRoot,
    tuneRoot,
    controller,
    {
      onTogglePause: () => {
        paused = !paused;
        return paused;
      },
      onToggleGrid: () => {
        showGrid = !showGrid;
        return showGrid;
      },
      onToggleRecording: () => {
        if (controller.recorder.isRecording) {
          controller.recorder.stop();
        } else {
          recStartMs = Date.now();
          controller.recorder.start();
        }
        const rec = controller.recorder.isRecording;
        systemModal.syncRecordingUi(rec);
        return rec;
      },
      onToggleTheme: () => {
        themeMode = themeMode === 'dark' ? 'light' : 'dark';
        applyUiTheme(themeMode);
        return themeMode;
      },
      onToggleSunContrast: () => {
        sunContrast = !sunContrast;
        return sunContrast;
      },
      onToggleDepthShade: () => {
        depthShade = !depthShade;
        return depthShade;
      },
      onToggleLegend: () => {
        legendOpen = !legendOpen;
        return legendOpen;
      },
      onSetViewMode: (mode) => {
        viewModeOverride = mode;
        dsp.resetHistory();
        if (demoChannels !== null) emitOneDemo();
      },
      onOpenSystem: () => systemModal.setOpen(true, 'safety'),
    },
    themeMode,
    minSizeCm,
    viewModeOverride,
  );
  controlsView.syncThemeUi(themeMode);
  controlsView.syncDepthUi(depthShade);
  controlsView.syncLegendUi(legendOpen);
  controlsView.syncViewModeUi(viewModeOverride);
  syncDockHeight();

  if (query.get('tune') === 'open' || query.get('menu') === 'open') controlsView.setTuneOpen(true);
  if (query.get('sys') === 'open') systemModal.setOpen(true, 'safety');

  const isDev = Boolean((import.meta as { env?: { DEV?: boolean } }).env?.DEV);
  const wsParam = query.get('ws') ?? (isDev ? 'ws://127.0.0.1:8080' : null);
  if (wsParam && query.get('demo') === null) {
    systemModal.setWsUrl(wsParam);
    transport.connect(wsParam);
  } else {
    setDemo(128);
  }

  let lastTs = performance.now();
  let fps = 60;
  let frameTick = 0;
  let lastFaultText = '';
  const loop = (now: number) => {
    const dt = Math.max(1, now - lastTs);
    lastTs = now;
    fps = fps * 0.9 + (1000 / dt) * 0.1;

    const imu = controller.getImuSnapshot(Date.now());
    const activeMode = viewModeOverride === 'auto' ? imu.mode : viewModeOverride;
    const processed = controller.processedFrame;

    if (!paused && !systemModal.isOpen) {
      renderer.render(activeMode, controller.control.current.rangeM, showGrid, {
        themeMode,
        sunContrast: sunContrast || controlsView.isBoostOn,
        depthShade,
        paletteId: controller.processingOptions.palette,
        sizeGrayCutoff: sizeCmToCutoffNorm(minSizeCm),
        waterDepthM: imu.depthSlice.waterDepthM,
        targets: controller.status?.targets ?? [],
      });
    }

    const faultText = systemModal.isOpen ? null : formatTripAlarmPlain(controller.status);
    if (faultText !== lastFaultText) {
      lastFaultText = faultText ?? '';
      faultBtn.classList.toggle('hidden', !faultText);
      if (faultText) {
        faultBtn.innerHTML = `<span>${faultText}</span><span class="cta">Open Safety</span>`;
      }
    }

    legendRoot.classList.toggle('hidden', systemModal.isOpen || !legendOpen);
    if (!systemModal.isOpen) {
      legendView.sync({
        depthShade,
        paletteId: controller.processingOptions.palette,
        waterDepthM: imu.depthSlice.waterDepthM,
        minSizeCm,
        themeMode,
      });
      hud.draw({
        rangeMaxM: controller.control.current.rangeM,
        activeMode,
        manualMode: viewModeOverride !== 'auto',
        channelCount: processed?.channelCount ?? 128,
        fps,
        paused,
        recording: controller.recorder.isRecording,
        recElapsedSec: controller.recorder.isRecording ? (Date.now() - recStartMs) / 1000 : 0,
        showGrid,
        paletteId: controller.processingOptions.palette,
        themeMode,
        status: controller.status,
        imu,
        health: controller.streamHealth,
      });
    } else if (++frameTick % 20 === 0) {
      systemModal.refreshStatus();
    }
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
}

bootstrap().catch((err) => {
  const el = document.getElementById('quick-dock');
  if (el) el.textContent = `Init failed: ${(err as Error).message}`;
});
