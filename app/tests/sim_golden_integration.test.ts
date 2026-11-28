import { execFileSync, spawn } from 'node:child_process';
import dgram from 'node:dgram';
import fs from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import WebSocket from 'ws';
import { UdpWsBridge } from '../bridge/udp_ws_bridge.mjs';
import { AppController } from '../src/app_controller.js';
import { WasmDspEngine, type WasmModuleFactory } from '../src/dsp/wasm_engine.js';
import { type ProcessedFanFrame } from '../src/dsp/types.js';
import { Fls1Codec } from '../src/protocol/codecs.js';
import { type ControlPayload, WaveformMode } from '../src/protocol/types.js';
import { type WebSocketLike, WebSocketSonarTransport } from '../src/transport/ws_transport.js';

const REPO_ROOT = path.resolve(__dirname, '../..');
const WASM_DIR = path.join(REPO_ROOT, 'build/dsp-wasm');

async function loadWasmDsp(): Promise<WasmDspEngine> {
  const mod = (await import(path.join(WASM_DIR, 'fls_dsp.mjs'))) as {
    default: WasmModuleFactory;
  };
  return WasmDspEngine.createFromFactory(mod.default, fs.readFileSync(path.join(WASM_DIR, 'fls_dsp.wasm')));
}

function runSimToBridge(channels: 32 | 128, udpPort: number): Promise<void> {
  return new Promise((resolve, reject) => {
    const child = spawn(
      'python3',
      [
        path.join(REPO_ROOT, 'sim/run_sim.py'),
        '--channels',
        String(channels),
        '--mode',
        'fresnel',
        '--scenario',
        'gate-g0',
        '--pings',
        '1',
        '--udp',
        `127.0.0.1:${udpPort}`,
      ],
      { cwd: REPO_ROOT, stdio: ['ignore', 'pipe', 'pipe'] },
    );
    let stderr = '';
    child.stderr.on('data', (d) => {
      stderr += String(d);
    });
    child.on('exit', (code) => {
      if (code === 0) resolve();
      else reject(new Error(`sim/run_sim.py exited ${code}: ${stderr}`));
    });
  });
}

describe('Gate G0 end-to-end integration: sim/ -> C++20 dsp -> FLS1 UDP -> WS bridge -> app/ WASM', () => {
  for (const channels of [32, 128] as const) {
    it(`detects 38.1 mm WC sphere at 15 m, +12 deg in 1.5 m 4 C water for ${channels}ch Stake head`, async () => {
      const bridge = new UdpWsBridge({ udpHost: '127.0.0.1', udpPort: 0, wsHost: '127.0.0.1', wsPort: 0 });
      const { udpPort, wsPort } = await bridge.start();
      const dsp = await loadWasmDsp();
      const transport = new WebSocketSonarTransport(
        (url) => new WebSocket(url) as unknown as WebSocketLike,
      );
      const controller = new AppController(dsp, transport);
      controller.updateDisplayOptions({
        rangeStartM: 1.0,
        rangeStepM: 0.5,
        clutter: { clutterSuppression: 0.0 },
      });

      const connected = new Promise<void>((resolve) => {
        const unsub = controller.subscribe({
          onTransportState(state) {
            if (state === 'connected') {
              unsub();
              resolve();
            }
          },
        });
      });

      const frameReady = new Promise<ProcessedFanFrame>((resolve) => {
        const unsub = controller.subscribe({
          onFrame(frame) {
            unsub();
            resolve(frame);
          },
        });
      });

      try {
        transport.connect(`ws://127.0.0.1:${wsPort}`);
        await connected;
        await runSimToBridge(channels, udpPort);
        const frame = await frameReady;

        // Zero packet loss / corruption across UDP -> WebSocket -> StreamTracker
        expect(controller.streamHealth.malformed).toBe(0);
        expect(controller.streamHealth.lost).toBe(0);
        expect(controller.streamHealth.reordered).toBe(0);
        expect(controller.assembledPing?.missingBeams).toBe(0);

        // Auto-adapted Stake head metadata from FLS1 BEAM_FRAME + STATUS
        expect(frame.channelCount).toBe(channels);
        expect(controller.status?.channelCount).toBe(channels);
        expect(controller.status?.waterTempCx100).toBe(400);
        expect(frame.soundSpeedMps).toBeCloseTo(1421.63, 1);
        expect(frame.beamwidthDeg).toBeCloseTo(channels === 128 ? 0.74 : 2.96, 1);

        // sim/run_sim.py emits 45 beams (-55..+55 deg, 2.5 deg step) and 39 range bins (1.0..20.0 m, 0.5 m step)
        // Expected WC sphere peak: range 15.0 m -> bin 28; bearing +12.0 deg -> beam 27 (+12.5 deg)
        const ping = controller.assembledPing!;
        let peakVal = -1;
        let peakBeam = -1;
        let peakBin = -1;
        for (let b = 0; b < ping.beamCount; b++) {
          for (let r = 0; r < ping.rangeBins; r++) {
            const v = ping.magnitudes[b * ping.rangeBins + r];
            if (v > peakVal) {
              peakVal = v;
              peakBeam = b;
              peakBin = r;
            }
          }
        }
        const detectedRangeM = 1.0 + peakBin * 0.5;
        const detectedBearingDeg = -55.0 + peakBeam * 2.5;
        expect(Math.abs(detectedRangeM - 15.0)).toBeLessThanOrEqual(0.5);
        expect(Math.abs(detectedBearingDeg - 12.0)).toBeLessThanOrEqual(2.5);

        // Rendered WASM fan RGBA peak pixel must be high-luminance and clearly above background
        const peakIdx = peakBeam * frame.rangeBins + peakBin;
        expect(frame.intensity[peakIdx]).toBeGreaterThan(160);
        expect(frame.intensity[peakIdx]).toBeGreaterThan(frame.intensity[0] + 60);
      } finally {
        transport.disconnect();
        controller.dispose();
        await bridge.stop();
      }
    });
  }

  it('matches native C++20 fls_dsp_sim Fresnel-FFT pixel output in WASM (DAT-3)', async () => {
    const pyCheck = `
import json, sys
sys.path.insert(0, ${JSON.stringify(path.join(REPO_ROOT, 'sim'))})
from fls_sim.domain import SimConfig, WaterEnv, wc_sphere_38mm
from fls_sim.echo_synth import BistaticEchoSynthesizer
from fls_sim.dsp_bridge import CppDspBridge
water = WaterEnv(temperature_c=4.0, salinity_psu=0.0, depth_m=1.5, head_depth_m=0.75)
cfg = SimConfig(channels=32, range_start_m=15.0, range_end_m=15.5, range_step_m=0.5, noise_std_q15=0.0)
cube = BistaticEchoSynthesizer(cfg, include_multipath=False).synthesize_ping(water, [wc_sphere_38mm(15.0, 12.0, 0.75)])
frame = CppDspBridge(cfg).beamform(cube, water, [12.0, -25.0], mode="fresnel")
iq = [v for pair in cube.iq_rows[0] for v in pair]
print(json.dumps({"iq": iq, "on_target": frame.grid[0][0], "off_target": frame.grid[0][1]}))
`;
    const golden = JSON.parse(execFileSync('python3', ['-c', pyCheck], { encoding: 'utf8' })) as {
      iq: number[];
      on_target: number;
      off_target: number;
    };
    const dsp = await loadWasmDsp();
    try {
      const iq = new Int16Array(golden.iq);
      const water = { temperatureC: 4.0, salinityPsu: 0.0 };
      const wasmOn = dsp.beamformPixel(32, 'fresnel', iq, 15.0, 12.0, water);
      const wasmOff = dsp.beamformPixel(32, 'fresnel', iq, 15.0, -25.0, water);
      expect(wasmOn).toBe(golden.on_target);
      expect(wasmOff).toBe(golden.off_target);
      expect(wasmOn).toBeGreaterThan(wasmOff * 10);
    } finally {
      dsp.dispose();
    }
  });

  it('forwards binary FLS1 CONTROL commands back from app/ WebSocket to UDP head', async () => {
    const headUdp = dgram.createSocket('udp4');
    await new Promise<void>((resolve) => headUdp.bind(0, '127.0.0.1', () => resolve()));
    const headPort = headUdp.address().port;

    const bridge = new UdpWsBridge({
      udpHost: '127.0.0.1',
      udpPort: 0,
      wsHost: '127.0.0.1',
      wsPort: 0,
      headHost: '127.0.0.1',
      headPort,
    });
    const { wsPort } = await bridge.start();
    const dsp = await loadWasmDsp();
    const transport = new WebSocketSonarTransport(
      (url) => new WebSocket(url) as unknown as WebSocketLike,
    );
    const controller = new AppController(dsp, transport);
    const codec = new Fls1Codec();

    const receivedUdp = new Promise<Uint8Array>((resolve) => {
      headUdp.once('message', (msg) => resolve(new Uint8Array(msg)));
    });
    const connected = new Promise<void>((resolve) => {
      const unsub = controller.subscribe({
        onTransportState(state) {
          if (state === 'connected') {
            unsub();
            resolve();
          }
        },
      });
    });

    try {
      transport.connect(`ws://127.0.0.1:${wsPort}`);
      await connected;
      controller.applyControl({ rangeM: 35, txVpp: 180, waveformMode: WaveformMode.LFM_CHIRP });
      const raw = await receivedUdp;
      const decoded = codec.decodePayload(codec.decodeFrame(raw)) as ControlPayload;
      expect(decoded.rangeMx10).toBe(350);
      expect(decoded.txVpp).toBe(180);
      expect(decoded.waveformMode).toBe(WaveformMode.LFM_CHIRP);
    } finally {
      transport.disconnect();
      controller.dispose();
      await bridge.stop();
      await new Promise<void>((resolve) => headUdp.close(() => resolve()));
    }
  });
});
