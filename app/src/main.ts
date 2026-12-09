import { AppController } from './app_controller.js';
import { PaletteId } from './dsp/types.js';
import { WasmDspEngine } from './dsp/wasm_engine.js';
import { Fls1Codec } from './protocol/codecs.js';
import { type BeamFramePayload, MessageType, type StatusPayload } from './protocol/types.js';
import { ReplayRecorder } from './transport/replay_recorder.js';
import { WebSocketSonarTransport } from './transport/ws_transport.js';
import { ControlsView } from './ui/controls_view.js';
import { DepthSizeLegendView } from './ui/depth_slice_renderer.js';
import { HudOverlay } from './ui/hud_overlay.js';
import { SizeSliderRailView } from './ui/size_slider_rail.js';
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

// Offline high-resolution synthetic FLS1 fallback when launched without a live head/bridge.
function emitSyntheticDemoPing(
  controller: AppController,
  codec: Fls1Codec,
  channels: 32 | 128,
  pingIndex: number,
  seqStart: number,
): number {
  const beams = 121;
  const bins = 180;
  const tsUs = BigInt(Date.now()) * 1000n + BigInt(pingIndex);
  const mask = channels === 128 ? 0x0f : 0x01;
  const angBlur = channels === 128 ? 1.15 : 3.8;
  const gainScale = channels === 128 ? 1.0 : 0.25;
  let seq = seqStart;

  const fishB = beams * (0.44 + 0.14 * Math.sin(pingIndex * 0.08));
  const fishR = bins * (0.48 + 0.06 * Math.cos(pingIndex * 0.06));
  const lureR = bins * (0.72 - ((pingIndex * 0.015) % 0.52));

  for (let b = 0; b < beams; b++) {
    const mags = new Uint16Array(bins);
    for (let r = 0; r < bins; r++) {
      let v = (48 + ((b * 37 + r * 19 + pingIndex * 11) % 34)) * gainScale;
      const treeDist = Math.abs((b - beams * 0.30) * 1.1 - (r - bins * 0.50) * 0.45);
      if (r > bins * 0.36 && r < bins * 0.66) {
        v += 1800 * gainScale * Math.exp(-(treeDist * treeDist) / (angBlur * angBlur * 1.4));
      }
      const shelfR = bins * (0.82 + 0.04 * Math.sin(b * 0.14));
      v += 420 * gainScale * Math.exp(-((r - shelfR) ** 2) / 5.0);
      const df = Math.hypot((b - fishB) / angBlur, (r - fishR) / 2.2);
      const dl = Math.hypot((b - beams * 0.50) / angBlur, (r - lureR) / 1.4);
      v += 6400 * gainScale * Math.exp(-df * df * 0.7);
      v += 2800 * gainScale * Math.exp(-dl * dl * 0.9);
      mags[r] = Math.min(65535, Math.round(v));
    }
    const pl: BeamFramePayload = {
      settingsId: controller.control.lastSettingsId,
      calibrationId: 1,
      activeSlotsMask: mask,
      channelCount: channels,
      beamIndex: b,
      rangeBinStart: 0,
      magnitudes: mags,
    };
    controller.ingestRawFrame(codec.encodeMessage(MessageType.BEAM_FRAME, seq++, tsUs, pl));
  }

  const status: StatusPayload = {
    activeSlotsMask: mask,
    channelCount: channels,
    txVpp: controller.control.current.txVpp,
    waterTempCx100: 400,
    hvPosVx10: controller.control.current.txVpp * 5,
    hvNegVx10: controller.control.current.txVpp * 5,
    submersionKhz: 85,
    tripFlags: 0,
    imu: {
      pitchDeg: 0.15 * Math.sin(pingIndex * 0.08),
      rollDeg: 0.1 * Math.cos(pingIndex * 0.05),
      headingDeg: (52.0 + pingIndex * 0.12) % 360,
    },
    housingEnv: {
      humidityPct: 33.4,
      internalTempC: 21.8,
    },
    depth: {
      waterDepthM: Number((1.7 + 0.3 * Math.sin(pingIndex * 0.05)).toFixed(2)),
      headDepthM: 0.75,
    },
  };
  controller.ingestRawFrame(codec.encodeMessage(MessageType.STATUS, seq++, tsUs, status));
  return seq;
}

const PALETTE_QUERY_MAP: Record<string, PaletteId> = {
  amber: PaletteId.AmberGold,
  emerald: PaletteId.BlackEmerald,
  lava: PaletteId.Lava,
  aqua: PaletteId.Aqua,
  mono: PaletteId.HighContrastMono,
};

async function bootstrap(): Promise<void> {
  const glCanvas = document.getElementById('sonar-gl') as HTMLCanvasElement;
  const hudCanvas = document.getElementById('sonar-hud') as HTMLCanvasElement;
  const legendRoot = document.getElementById('sonar-legend') as HTMLElement;
  const sizeRailRoot = document.getElementById('size-rail') as HTMLElement;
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
  const rawMin = Number(query.get('mincm') ?? 30);
  let minSizeCm: number = SIZE_TIERS_CM.reduce((best, cur) =>
    Math.abs(cur - (Number.isFinite(rawMin) ? rawMin : 30)) < Math.abs(best - (Number.isFinite(rawMin) ? rawMin : 30))
      ? cur
      : best,
  );
  // Hide 2-D legend behind the Scale button by default on short landscape phones
  const isPhoneLandscape = window.innerWidth > window.innerHeight && window.innerHeight <= 500;
  let legendOpen = query.get('scale') === 'open' ? true : !isPhoneLandscape;
  let themeMode: UiThemeMode = getInitialUiTheme(query.get('theme'));
  applyUiTheme(themeMode);

  const legendView = new DepthSizeLegendView(legendRoot);
  let controlsView!: ControlsView;
  const sizeRailView = new SizeSliderRailView(sizeRailRoot, minSizeCm, (nextCm) => {
    minSizeCm = nextCm;
    controlsView?.syncMinSizeUi(nextCm);
  });

  const syncDockHeight = () => {
    const rect = dockRoot.getBoundingClientRect();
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
  let demoPing = 0;
  let demoSeq = 1;
  const demoCodec = new Fls1Codec();

  const setDemo = (channels: 32 | 128 | null) => {
    if (demoTimer !== null) {
      clearInterval(demoTimer);
      demoTimer = null;
    }
    if (channels !== null) {
      transport.disconnect();
      controller.resetSession();
      demoSeq = 1;
      demoPing = 0;
      demoTimer = setInterval(() => {
        if (!paused) {
          demoSeq = emitSyntheticDemoPing(controller, demoCodec, channels, demoPing++, demoSeq);
        }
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
    onRecordingToggled: (rec) => controlsView.syncRecordingUi(rec),
    onClose: () => {},
  });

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
        if (controller.recorder.isRecording) controller.recorder.stop();
        else controller.recorder.start();
        const rec = controller.recorder.isRecording;
        systemModal.syncRecordingUi(rec);
        return rec;
      },
      onSetTheme: (mode) => {
        themeMode = mode;
        applyUiTheme(themeMode);
      },
      onSetMinSizeCm: (nextCm) => {
        minSizeCm = nextCm;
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
      onOpenSystem: () => systemModal.setOpen(true),
    },
    themeMode,
    minSizeCm,
  );
  controlsView.syncThemeUi(themeMode);
  controlsView.syncDepthUi(depthShade);
  controlsView.syncLegendUi(legendOpen);
  syncDockHeight();

  if (query.get('tune') === 'open' || query.get('menu') === 'open') controlsView.setTuneOpen(true);
  if (query.get('sys') === 'open') systemModal.setOpen(true);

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
  const loop = (now: number) => {
    const dt = Math.max(1, now - lastTs);
    lastTs = now;
    fps = fps * 0.9 + (1000 / dt) * 0.1;

    const imu = controller.getImuSnapshot(Date.now());
    const processed = controller.processedFrame;
    const ping = controller.assembledPing;
    if (!paused && !systemModal.isOpen) {
      renderer.render(imu.mode, controller.control.current.rangeM, showGrid, {
        themeMode,
        sunContrast: sunContrast || controlsView.isBoostOn,
        depthShade,
        paletteId: controller.processingOptions.palette,
        sizeGrayCutoff: sizeCmToCutoffNorm(minSizeCm),
        waterDepthM: imu.depthSlice.waterDepthM,
        targets: controller.status?.targets ?? [],
      });
    }
    legendRoot.classList.toggle('hidden', systemModal.isOpen || !legendOpen);
    sizeRailRoot.classList.toggle(
      'hidden',
      systemModal.isOpen || tuneRoot.classList.contains('open') || !legendOpen,
    );
    if (!systemModal.isOpen) {
      sizeRailView.sync(minSizeCm, themeMode);
      legendView.sync({
        depthShade,
        paletteId: controller.processingOptions.palette,
        waterDepthM: imu.depthSlice.waterDepthM,
        minSizeCm,
        themeMode,
      });
      hud.draw({
        rangeMaxM: controller.control.current.rangeM,
        gainDb: controller.processingOptions.tvg.gainDb,
        boostOn: controlsView.isBoostOn,
        depthShade,
        channelCount: processed?.channelCount ?? 128,
        beamwidthDeg: processed?.beamwidthDeg ?? 0.74,
        soundSpeedMps: processed?.soundSpeedMps ?? dsp.soundSpeedMps(controller.processingOptions.water),
        fps,
        missingBeams: ping?.missingBeams ?? 0,
        paused,
        recording: controller.recorder.isRecording,
        showGrid,
        paletteId: controller.processingOptions.palette,
        colorLimit: controller.processingOptions.tvg.colorLimit,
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
