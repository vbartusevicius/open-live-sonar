import { AppController } from './app_controller.js';
import { WasmDspEngine } from './dsp/wasm_engine.js';
import { Fls1Codec } from './protocol/codecs.js';
import { type BeamFramePayload, MessageType, type StatusPayload } from './protocol/types.js';
import { ReplayRecorder } from './transport/replay_recorder.js';
import { WebSocketSonarTransport } from './transport/ws_transport.js';
import { ControlsView } from './ui/controls_view.js';
import { HudOverlay } from './ui/hud_overlay.js';
import { WebGL2FanRenderer } from './ui/webgl_fan_renderer.js';
import './ui/styles.css';

// Offline FLS1 frame generator exercising the exact FLS1 -> StreamTracker -> WASM DSP -> WebGL2 path.
function emitSyntheticDemoPing(
  controller: AppController,
  codec: Fls1Codec,
  channels: 32 | 128,
  pingIndex: number,
  seqStart: number,
): number {
  const beams = channels === 128 ? 121 : 49;
  const bins = 48;
  const tsUs = BigInt(Date.now()) * 1000n + BigInt(pingIndex);
  const mask = channels === 128 ? 0x0f : 0x01;
  let seq = seqStart;

  const fishBeam = Math.round(beams * (0.35 + 0.14 * Math.sin(pingIndex * 0.12)));
  const fishBin = Math.round(bins * (0.52 + 0.06 * Math.cos(pingIndex * 0.08)));
  const sphereBeam = Math.round(beams * 0.6); // +12 deg in 120 deg sector
  const sphereBin = Math.round(bins * 0.72); // ~15 m

  for (let b = 0; b < beams; b++) {
    const mags = new Uint16Array(bins);
    for (let r = 0; r < bins; r++) {
      let v = 30 + ((b * 13 + r * 7 + pingIndex * 5) % 18);
      const ds = Math.hypot((b - sphereBeam) * (channels === 128 ? 1.8 : 0.7), (r - sphereBin) * 1.4);
      const df = Math.hypot((b - fishBeam) * (channels === 128 ? 1.4 : 0.6), (r - fishBin) * 1.1);
      const db = Math.hypot((b - Math.round(beams * 0.78)) * 0.9, (r - Math.round(bins * 0.36)) * 1.1);
      v += Math.round(6200 * Math.exp(-ds * ds * 0.45));
      v += Math.round(4800 * Math.exp(-df * df * 0.35));
      v += Math.round(3100 * Math.exp(-db * db * 0.35));
      mags[r] = Math.min(65535, v);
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
    waterTempCx100: 400, // 4.0 C fresh water
    hvPosVx10: controller.control.current.txVpp * 5,
    hvNegVx10: controller.control.current.txVpp * 5,
    submersionKhz: 85,
    tripFlags: 0,
    imu: {
      pitchDeg: 0.2 * Math.sin(pingIndex * 0.08),
      rollDeg: 0.1 * Math.cos(pingIndex * 0.05),
      headingDeg: (42.5 + pingIndex * 0.2) % 360,
    },
  };
  controller.ingestRawFrame(codec.encodeMessage(MessageType.STATUS, seq++, tsUs, status));
  return seq;
}

async function bootstrap(): Promise<void> {
  const glCanvas = document.getElementById('sonar-gl') as HTMLCanvasElement;
  const hudCanvas = document.getElementById('sonar-hud') as HTMLCanvasElement;
  const controlsRoot = document.getElementById('controls-panel') as HTMLElement;

  const dsp = await WasmDspEngine.createFromUrl('./wasm/fls_dsp.mjs', './wasm/fls_dsp.wasm');
  const transport = new WebSocketSonarTransport();
  const renderer = new WebGL2FanRenderer(glCanvas);
  const hud = new HudOverlay(hudCanvas);
  const controller = new AppController(dsp, transport, renderer);

  const resize = () => {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = glCanvas.getBoundingClientRect();
    const w = Math.max(320, Math.floor(rect.width * dpr));
    const h = Math.max(240, Math.floor(rect.height * dpr));
    glCanvas.width = w;
    glCanvas.height = h;
    hudCanvas.width = w;
    hudCanvas.height = h;
    renderer.resize(w, h);
    hud.resize(w, h);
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
        demoSeq = emitSyntheticDemoPing(controller, demoCodec, channels, demoPing++, demoSeq);
      }, 66);
    }
  };

  new ControlsView(controlsRoot, controller, transport, {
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
  });

  // Auto-connect to live simulator / head WebSocket if ?ws=... is passed, otherwise start offline demo (UI-3)
  const wsParam = new URLSearchParams(window.location.search).get('ws');
  if (wsParam) {
    const urlInput = controlsRoot.querySelector<HTMLInputElement>('#ws-url');
    if (urlInput) urlInput.value = wsParam;
    transport.connect(wsParam);
  } else {
    setDemo(32);
  }

  let lastTs = performance.now();
  let fps = 60;
  const loop = (now: number) => {
    const dt = Math.max(1, now - lastTs);
    lastTs = now;
    fps = fps * 0.9 + (1000 / dt) * 0.1;

    const imu = controller.getImuSnapshot(Date.now());
    const processed = controller.processedFrame;
    const ping = controller.assembledPing;
    renderer.render(imu.mode, controller.control.current.rangeM);
    hud.draw({
      rangeMaxM: controller.control.current.rangeM,
      channelCount: processed?.channelCount ?? 32,
      beamwidthDeg: processed?.beamwidthDeg ?? 2.96,
      soundSpeedMps: processed?.soundSpeedMps ?? dsp.soundSpeedMps(controller.processingOptions.water),
      fps,
      missingBeams: ping?.missingBeams ?? 0,
      status: controller.status,
      imu,
      health: controller.streamHealth,
    });
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
}

bootstrap().catch((err) => {
  const el = document.getElementById('controls-panel');
  if (el) el.textContent = `Init failed: ${(err as Error).message}`;
});
