import fs from 'node:fs';
import path from 'node:path';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { AppController } from '../src/app_controller.js';
import {
  DEFAULT_CLUTTER_SETTINGS,
  DEFAULT_TVG_SETTINGS,
  PaletteId,
} from '../src/dsp/types.js';
import { WasmDspEngine, type WasmModuleFactory } from '../src/dsp/wasm_engine.js';
import { Fls1Codec } from '../src/protocol/codecs.js';
import { type AssembledPing } from '../src/protocol/ping_assembler.js';
import { MessageType } from '../src/protocol/types.js';
import { ReplayRecorder, ReplayTransport } from '../src/transport/replay_recorder.js';

const WASM_DIR = path.resolve(__dirname, '../../build/dsp-wasm');

async function createRealWasmEngine(): Promise<WasmDspEngine> {
  const mjsPath = path.join(WASM_DIR, 'fls_dsp.mjs');
  const wasmPath = path.join(WASM_DIR, 'fls_dsp.wasm');
  const mod = (await import(mjsPath)) as { default: WasmModuleFactory };
  return WasmDspEngine.createFromFactory(mod.default, fs.readFileSync(wasmPath));
}

describe('Real C++20 dsp/ WebAssembly engine & bit-exact replay (DAT-3)', () => {
  let dsp: WasmDspEngine;

  beforeAll(async () => {
    dsp = await createRealWasmEngine();
  });

  afterAll(() => {
    dsp.dispose();
  });

  it('computes Marczak sound speed, 4 C fresh absorption, and 32ch/128ch beamwidths in WASM', () => {
    const c4 = dsp.soundSpeedMps({ temperatureC: 4.0, salinityPsu: 0.0 });
    const c15 = dsp.soundSpeedMps({ temperatureC: 15.0, salinityPsu: 0.0 });
    expect(c4).toBeCloseTo(1421.63, 1);
    expect(c15).toBeCloseTo(1465.93, 1);
    expect(c15 - c4).toBeGreaterThan(40);

    const alpha4 = dsp.absorptionDbPerM({ temperatureC: 4.0, salinityPsu: 0.0 }, 512000);
    const alpha20 = dsp.absorptionDbPerM({ temperatureC: 20.0, salinityPsu: 0.0 }, 512000);
    expect(alpha4).toBeGreaterThan(0.095);
    expect(alpha4).toBeLessThan(0.115);
    expect(alpha4).toBeGreaterThan(alpha20);

    const bw32 = dsp.beamwidthDeg(32, { temperatureC: 4.0, salinityPsu: 0.0 });
    const bw128 = dsp.beamwidthDeg(128, { temperatureC: 4.0, salinityPsu: 0.0 });
    expect(bw32).toBeCloseTo(2.96, 1);
    expect(bw128).toBeCloseTo(0.74, 1);
  });

  it('applies TVG, clutter/MTI highlight, palettes, and explicit missing-slice gaps in WASM', () => {
    dsp.resetHistory();
    const basePing: AssembledPing = {
      timestampUs: 1000n,
      settingsId: 1,
      calibrationId: 1,
      activeSlotsMask: 0x01,
      channelCount: 32,
      beamCount: 3,
      rangeBins: 4,
      magnitudes: new Uint16Array([
        100, 100, 100, 100,
        100, 2200, 100, 100,
        100, 100, 100, 100,
      ]),
      beamValid: new Uint8Array([1, 1, 0]),
      receivedBeams: 2,
      missingBeams: 1,
    };

    const opts = {
      rangeStartM: 2.0,
      rangeStepM: 4.0,
      water: { temperatureC: 4.0, salinityPsu: 0.0 },
      tvg: { ...DEFAULT_TVG_SETTINGS, noiseFloorDb: 20.0, colorLimit: 0.0, colorGain: 1.0 },
      clutter: {
        ...DEFAULT_CLUTTER_SETTINGS,
        clutterSuppression: 0.0,
        noiseReject: 0,
        trailsDecay: 0.0,
        mtiThresholdDb: 6.0,
        mtiHighlight: true,
      },
      palette: PaletteId.AmberGold,
    };

    const f1 = dsp.processPing(basePing, opts);
    // TVG boosts farther equal-magnitude bin
    expect(f1.intensity[3]).toBeGreaterThan(f1.intensity[0]);
    // Missing beam 2 renders as gap (alpha = 90, intensity = 0)
    expect(f1.intensity[2 * 4 + 1]).toBe(0);
    expect(f1.rgba[(2 * 4 + 1) * 4 + 3]).toBe(90);

    // Ping 2: static boulder stays 2200 (MTI=0); moving fish jumps at (beam 0, bin 2) (MTI>100)
    const mags2 = new Uint16Array(basePing.magnitudes);
    mags2[0 * 4 + 2] = 6000;
    const f2 = dsp.processPing(
      { ...basePing, timestampUs: 2000n, magnitudes: mags2, beamValid: new Uint8Array([1, 1, 1]) },
      opts,
    );
    expect(f2.mti[1 * 4 + 1]).toBe(0);
    expect(f2.mti[0 * 4 + 2]).toBeGreaterThan(100);

    // Different sunlight palettes map the same bright echo to distinct RGBA colors
    dsp.resetHistory();
    const mono = dsp.processPing(basePing, { ...opts, palette: PaletteId.HighContrastMono });
    const peakOff = (1 * 4 + 1) * 4;
    expect(mono.rgba[peakOff]).toBe(mono.rgba[peakOff + 1]);
    expect(mono.rgba[peakOff + 2]).not.toBe(f1.rgba[peakOff + 2]);
  });

  it('produces bit-exact RGBA8 frames on lossless FLS1 replay (DAT-3) at >= 30 fps budget', async () => {
    const codec = new Fls1Codec();
    const transportA = new ReplayTransport();
    const ctrlA = new AppController(await createRealWasmEngine(), transportA, null, codec);
    ctrlA.recorder.start();

    const beams = 121;
    const bins = 64;
    const ts = 50000n;
    let seq = 1;
    for (let b = 0; b < beams; b++) {
      const mags = new Uint16Array(bins);
      for (let r = 0; r < bins; r++) mags[r] = (b * 17 + r * 31) % 4096;
      const pkt = codec.encodeMessage(MessageType.BEAM_FRAME, seq++, ts, {
        settingsId: 1,
        calibrationId: 1,
        activeSlotsMask: 0x0f,
        channelCount: 128,
        beamIndex: b,
        rangeBinStart: 0,
        magnitudes: mags,
      });
      ctrlA.ingestRawFrame(pkt);
    }
    const statusPkt = codec.encodeMessage(MessageType.STATUS, seq++, ts, {
      activeSlotsMask: 0x0f,
      channelCount: 128,
      txVpp: 120,
      waterTempCx100: 400,
      hvPosVx10: 600,
      hvNegVx10: 600,
      submersionKhz: 85,
      tripFlags: 0,
    });
    const t0 = performance.now();
    const liveFrame = ctrlA.ingestRawFrame(statusPkt)!;
    const elapsedMs = performance.now() - t0;
    expect(liveFrame).not.toBeNull();
    // 128ch full-fan WASM DSP must stay far below the 33.3 ms frame budget for >= 30 fps (UI-1)
    expect(elapsedMs).toBeLessThan(25);

    const captureBlob = ctrlA.recorder.exportCapture();
    expect(ReplayRecorder.parseCapture(captureBlob).length).toBe(beams + 1);

    // Replay into a fresh AppController + fresh WASM DSP instance -> bit-exact match
    const transportB = new ReplayTransport();
    const ctrlB = new AppController(await createRealWasmEngine(), transportB, null, codec);
    transportB.loadCapture(captureBlob);
    transportB.replayAll();
    const replayedFrame = ctrlB.processedFrame!;
    expect(replayedFrame).not.toBeNull();
    expect(Buffer.compare(Buffer.from(replayedFrame.rgba), Buffer.from(liveFrame.rgba))).toBe(0);
    expect(Buffer.compare(Buffer.from(replayedFrame.intensity), Buffer.from(liveFrame.intensity))).toBe(0);
    expect(Buffer.compare(Buffer.from(replayedFrame.mti), Buffer.from(liveFrame.mti))).toBe(0);

    ctrlA.dispose();
    ctrlB.dispose();
  });
});
