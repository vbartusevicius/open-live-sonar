import fs from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import { TargetClassifier } from '../src/dsp/target_classifier.js';
import { TripFlagBit } from '../src/protocol/types.js';
import { FishPathTracker } from '../src/ui/fish_path_tracker.js';
import { decodeTripFlags } from '../src/ui/hud_overlay.js';
import { ImuGuidanceModel } from '../src/ui/imu_guidance.js';
import {
  DEPTH_BANDS,
  depthToColor,
  depthZoneLabel,
  NORDIC_THEMES,
  quantizeDepthBandIndex,
  quantizeSizeBandIndex,
  sampleDepthRgb,
  SIZE_BANDS,
  sizeCmToCutoffNorm,
} from '../src/ui/theme.js';
import {
  computeFanViewport,
  FAN_FRAGMENT_SHADER,
  FAN_VERTEX_SHADER,
  polarToCanvas,
  WebGL2FanRenderer,
} from '../src/ui/webgl_fan_renderer.js';

const APP_ROOT = path.resolve(__dirname, '..');

function walkFiles(dir: string, exts: string[]): string[] {
  const out: string[] = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walkFiles(full, exts));
    else if (exts.some((ext) => entry.name.endsWith(ext))) out.push(full);
  }
  return out;
}

describe('IMU level/tilt guidance (UI-2), WebGL2 fan geometry (UI-1/3), and AGENTS.md hygiene', () => {
  it('evaluates +/-0.1 deg level, target-layer tilt guidance, >=10 Hz rate, and auto head mode (IMG-9)', () => {
    const model = new ImuGuidanceModel();
    const cfg = {
      waterDepthM: 1.5,
      headDepthM: 0.75,
      targetRangeM: 15.0,
      targetLayer: 'mid' as const,
    };

    const s1 = model.evaluate({ pitchDeg: 0.04, rollDeg: 0.12, headingDeg: 90.06 }, cfg, 1000);
    const s2 = model.evaluate({ pitchDeg: 0.14, rollDeg: -0.08, headingDeg: 90.16 }, cfg, 1050);
    expect(s1.mode).toBe('perspective');
    expect(s2.pitchDeg).toBe(0.1);
    expect(s2.rollDeg).toBe(-0.1);
    expect(s2.headingDeg).toBe(90.2);
    expect(s2.levelState).toBe('level');
    expect(s2.updateHz).toBeGreaterThanOrEqual(10);

    // Bottom layer in 1.5 m water (head at 0.75 m, target 1.35 m @ 15 m -> -2.3 deg desired pitch)
    const bottom = model.evaluate(
      { pitchDeg: 0.0, rollDeg: 0.0, headingDeg: 45 },
      { ...cfg, targetLayer: 'bottom' },
      1100,
    );
    expect(bottom.desiredPitchDeg).toBeLessThan(-1.5);
    expect(bottom.levelState).toBe('steep');
    expect(bottom.instruction).toContain('TILT DOWN');

    // Surface layer tilts up
    const surface = model.evaluate(
      { pitchDeg: -1.0, rollDeg: 0.0, headingDeg: 45 },
      { ...cfg, targetLayer: 'surface' },
      1150,
    );
    expect(surface.desiredPitchDeg).toBeGreaterThan(1.5);
    expect(surface.instruction).toContain('TILT UP');

    // Rotating head 90 deg switches automatically to Forward / Down modes (IMG-9)
    expect(model.detectMode({ pitchDeg: 0, rollDeg: 88, headingDeg: 0 })).toBe('forward');
    expect(model.detectMode({ pitchDeg: -75, rollDeg: 90, headingDeg: 0 })).toBe('down');

    // Beam-depth slice geometry: 2.8 deg vertical slab @ 15 m (head 0.75 m, bed 1.5 m)
    expect(s1.depthSlice.topDepthM).toBeLessThan(0.5);
    expect(s1.depthSlice.bottomDepthM).toBeGreaterThan(1.0);
    const pitchedDown = model.computeDepthSlice(-2.0, cfg);
    expect(pitchedDown.centerDepthM).toBeGreaterThan(1.1);
    expect(pitchedDown.hitsBottomAtM).not.toBeNull();
  });

  it('computes accurate 120-deg polar fan viewport and valid WebGL2 ES 3.00 shaders', () => {
    const vpPersp = computeFanViewport(1200, 800, 'perspective');
    const center = polarToCanvas(vpPersp, 1.0, 0);
    const left = polarToCanvas(vpPersp, 1.0, -60);
    const right = polarToCanvas(vpPersp, 1.0, 60);
    expect(center.x).toBeCloseTo(vpPersp.apexX, 3);
    expect(center.y).toBeLessThan(vpPersp.apexY);
    expect(left.x).toBeGreaterThanOrEqual(0);
    expect(right.x).toBeLessThanOrEqual(1200);
    expect(right.x - vpPersp.apexX).toBeCloseTo(vpPersp.apexX - left.x, 3);

    const vpDown = computeFanViewport(1200, 800, 'down');
    expect(vpDown.invertY).toBe(true);
    expect(polarToCanvas(vpDown, 1.0, 0).y).toBeGreaterThan(vpDown.apexY);

    expect(FAN_VERTEX_SHADER).toContain('#version 300 es');
    expect(FAN_FRAGMENT_SHADER).toContain('#version 300 es');
    expect(FAN_FRAGMENT_SHADER).toContain('uHalfAngleRad');
    expect(FAN_FRAGMENT_SHADER).toContain('uContrastBoost');
    expect(FAN_FRAGMENT_SHADER).toContain('uOuterBg');
    expect(FAN_FRAGMENT_SHADER).toContain('uDepthShade');
    expect(FAN_FRAGMENT_SHADER).toContain('uLightMode');
    expect(FAN_FRAGMENT_SHADER).toContain('uPaletteId');
    expect(FAN_FRAGMENT_SHADER).toContain('uSizeGrayCutoff');
    expect(FAN_FRAGMENT_SHADER).toContain('uGrayFloor');
    expect(FAN_FRAGMENT_SHADER).toContain('peakLuma');
    expect(decodeTripFlags(TripFlagBit.HV_OVP | TripFlagBit.DRY_SUBMERSION)).toEqual([
      'HV OVP TRIP',
      'DRY INHIBIT',
    ]);

    // 5x5 discrete depth & size quantization + true white-canvas Day mode inversion
    expect(DEPTH_BANDS).toBe(5);
    expect(SIZE_BANDS).toBe(5);
    expect(quantizeDepthBandIndex(0.0)).toBe(0);
    expect(quantizeDepthBandIndex(0.5)).toBe(2);
    expect(quantizeDepthBandIndex(1.0)).toBe(4);
    expect(quantizeSizeBandIndex(0.05)).toBe(0);
    expect(quantizeSizeBandIndex(0.55)).toBe(2);
    expect(quantizeSizeBandIndex(0.95)).toBe(4);
    expect(sampleDepthRgb(0.0, 0, 'dark')).not.toEqual(sampleDepthRgb(0.0, 3, 'dark'));
    expect(sampleDepthRgb(0.0, 0, 'light')).not.toEqual(sampleDepthRgb(0.0, 0, 'dark'));
    expect(NORDIC_THEMES.light.fanBg).toEqual({ r: 1, g: 1, b: 1 });
    expect(NORDIC_THEMES.light.contrastBoost).toBeGreaterThan(NORDIC_THEMES.dark.contrastBoost);
    expect(NORDIC_THEMES.light.grayFloor).toBeGreaterThan(NORDIC_THEMES.dark.grayFloor);
    expect(depthZoneLabel(0.2, 1.5)).toBe('Surface');
    expect(depthZoneLabel(0.75, 1.5)).toBe('Mid');
    expect(depthZoneLabel(1.3, 1.5)).toBe('Bottom');
    expect(depthToColor(0.0, 1.5, 'dark')).toBe('rgb(40, 208, 255)');
    expect(depthToColor(0.75, 1.5, 'dark')).toBe('rgb(220, 234, 244)');
    expect(depthToColor(1.5, 1.5, 'dark')).toBe('rgb(255, 152, 36)');
    expect(sampleDepthRgb(0.0, 0, 'dark')[2]).toBeGreaterThan(240);
    expect(sampleDepthRgb(1.0, 0, 'dark')[0]).toBeGreaterThan(240);
    expect(sizeCmToCutoffNorm(15)).toBe(0);
    expect(sizeCmToCutoffNorm(45)).toBe(0.42);
    expect(sizeCmToCutoffNorm(80)).toBe(0.80);

    // Multi-frame fish path tracker continuity & rising/diving vertical trend
    const pt = new FishPathTracker();
    pt.update([{ rangeM: 9.0, bearingDeg: -5.0, depthM: 1.4, sizeCm: 75 }], 1000);
    pt.update([{ rangeM: 9.1, bearingDeg: -4.2, depthM: 1.0, sizeCm: 75 }], 1500);
    const tracks = pt.update([{ rangeM: 9.2, bearingDeg: -3.5, depthM: 0.6, sizeCm: 75 }], 2000);
    expect(tracks.length).toBe(1);
    expect(tracks[0].points.length).toBe(3);
    expect(tracks[0].verticalTrendMps).toBeLessThan(-0.5);
  });

  it('uploads 32ch->128ch polar textures, draws 120-deg fan, and disposes WebGL2 resources cleanly', () => {
    const calls: string[] = [];
    const mockGl = {
      VERTEX_SHADER: 1,
      FRAGMENT_SHADER: 2,
      COMPILE_STATUS: 3,
      LINK_STATUS: 4,
      TEXTURE_2D: 5,
      TEXTURE_MIN_FILTER: 6,
      TEXTURE_MAG_FILTER: 7,
      TEXTURE_WRAP_S: 8,
      TEXTURE_WRAP_T: 9,
      LINEAR: 10,
      CLAMP_TO_EDGE: 11,
      RGBA: 12,
      UNSIGNED_BYTE: 13,
      UNPACK_ALIGNMENT: 14,
      TEXTURE0: 15,
      TRIANGLE_STRIP: 16,
      createShader: () => ({}),
      shaderSource: () => {},
      compileShader: () => {},
      getShaderParameter: () => true,
      createProgram: () => ({}),
      attachShader: () => {},
      linkProgram: () => {},
      deleteShader: () => {},
      getProgramParameter: () => true,
      createVertexArray: () => ({}),
      createTexture: () => ({}),
      bindTexture: () => {},
      texParameteri: () => {},
      pixelStorei: () => {},
      texImage2D: () => calls.push('texImage2D'),
      texSubImage2D: () => calls.push('texSubImage2D'),
      getUniformLocation: (_p: unknown, name: string) => name,
      viewport: () => calls.push('viewport'),
      useProgram: () => {},
      bindVertexArray: () => {},
      activeTexture: () => {},
      uniform1i: () => {},
      uniform2f: () => {},
      uniform3f: () => {},
      uniform4fv: () => {},
      uniform1f: () => {},
      drawArrays: () => calls.push('drawArrays'),
      deleteTexture: () => calls.push('deleteTexture'),
      deleteVertexArray: () => calls.push('deleteVertexArray'),
      deleteProgram: () => calls.push('deleteProgram'),
    };
    const mockCanvas = {
      width: 1024,
      height: 600,
      getContext: (kind: string) => (kind === 'webgl2' ? mockGl : null),
    } as unknown as HTMLCanvasElement;

    const renderer = new WebGL2FanRenderer(mockCanvas);
    const frame32 = {
      beamCount: 45,
      rangeBins: 39,
      channelCount: 32,
      soundSpeedMps: 1421.6,
      absorptionDbPerM: 0.105,
      beamwidthDeg: 2.96,
      rgba: new Uint8Array(45 * 39 * 4),
      intensity: new Uint8Array(45 * 39),
      mti: new Uint8Array(45 * 39),
    };
    renderer.uploadFrame(frame32);
    renderer.uploadFrame(frame32); // same dimensions -> fast texSubImage2D
    renderer.uploadFrame({ ...frame32, beamCount: 121, channelCount: 128, rgba: new Uint8Array(121 * 39 * 4) });
    renderer.render('perspective', 20, true, { themeMode: 'dark', sunContrast: false });
    renderer.render('perspective', 20, true, {
      themeMode: 'light',
      sunContrast: true,
      depthShade: true,
      waterDepthM: 1.7,
      targets: [{ rangeM: 9.5, bearingDeg: -8, depthM: 0.4, sizeCm: 75 }],
    });
    renderer.dispose();

    // Seed 1x1 + 32ch alloc + 128ch realloc = 3 texImage2D; second 32ch upload = 1 texSubImage2D
    expect(calls.filter((c) => c === 'texImage2D').length).toBe(3);
    expect(calls.filter((c) => c === 'texSubImage2D').length).toBe(1);
    expect(calls).toContain('drawArrays');
    expect(calls).toContain('deleteProgram');
  });

  it('classifies static rock, drifting debris, scintillating bubbles, and swimming fish (TRK-1/3)', () => {
    const clf = new TargetClassifier();
    const beams = 121;
    const bins = 120;
    const makeFrame = (
      spots: Array<{ x: number; z: number; val: number }>,
    ) => {
      const intensity = new Uint8Array(beams * bins);
      for (const s of spots) {
        const r = Math.hypot(s.x, s.z);
        const deg = (Math.atan2(s.x, s.z) * 180) / Math.PI;
        const bc = Math.round(((deg + 60) / 120) * (beams - 1));
        const rc = Math.round(((r - 1.0) / 19.0) * (bins - 1));
        for (let db = -1; db <= 1; db++) {
          for (let dr = -1; dr <= 1; dr++) {
            const b = bc + db;
            const rr = rc + dr;
            if (b >= 0 && b < beams && rr >= 0 && rr < bins) {
              intensity[b * bins + rr] = Math.max(intensity[b * bins + rr], s.val);
            }
          }
        }
      }
      return {
        beamCount: beams,
        rangeBins: bins,
        channelCount: 128,
        soundSpeedMps: 1421.6,
        absorptionDbPerM: 0.105,
        beamwidthDeg: 0.74,
        rgba: new Uint8Array(beams * bins * 4),
        intensity,
        mti: new Uint8Array(beams * bins),
      };
    };

    const cfg = { currentMps: 0.85, rangeStartM: 1.0, rangeMaxM: 20.0, minIntensity: 115 };
    let out: ReturnType<TargetClassifier['update']> = [];
    for (let step = 0; step < 5; step++) {
      const dt = step * 0.25;
      const f = makeFrame([
        { x: -3.5, z: 7.0, val: 210 },                                           // static rock
        { x: -1.5 + 0.85 * dt, z: 6.2, val: 160 },                               // passive debris @ current
        { x: 1.8 + 0.82 * dt, z: 8.5, val: step % 2 === 0 ? 230 : 120 },         // scintillating bubbles
        { x: 0.0 - 0.75 * dt, z: 12.0 + 0.45 * dt, val: 245 },                   // fish swimming against current
      ]);
      out = clf.update(f, BigInt(Math.round((10 + dt) * 1e6)), cfg);
    }
    const kinds = new Set(out.map((t) => t.kind));
    expect(kinds.has('structure')).toBe(true);
    expect(kinds.has('debris')).toBe(true);
    expect(kinds.has('bubbles')).toBe(true);
    expect(kinds.has('fish')).toBe(true);
  });

  it('enforces AGENTS.md file line budgets (<=400 prod / <=600 test) and pinned package versions', () => {
    const prodFiles = [
      ...walkFiles(path.join(APP_ROOT, 'src'), ['.ts', '.css']),
      ...walkFiles(path.join(APP_ROOT, 'bridge'), ['.mjs', '.ts']),
    ];
    expect(prodFiles.length).toBeGreaterThan(10);
    for (const file of prodFiles) {
      const lines = fs.readFileSync(file, 'utf8').split(/\r?\n/).length;
      expect(lines, `${path.relative(APP_ROOT, file)} exceeds 400 lines`).toBeLessThanOrEqual(400);
    }

    const testFiles = walkFiles(path.join(APP_ROOT, 'tests'), ['.ts']);
    for (const file of testFiles) {
      const lines = fs.readFileSync(file, 'utf8').split(/\r?\n/).length;
      expect(lines, `${path.relative(APP_ROOT, file)} exceeds 600 lines`).toBeLessThanOrEqual(600);
    }

    const pkg = JSON.parse(fs.readFileSync(path.join(APP_ROOT, 'package.json'), 'utf8')) as {
      dependencies: Record<string, string>;
      devDependencies: Record<string, string>;
    };
    const allDeps = { ...pkg.dependencies, ...pkg.devDependencies };
    for (const [name, version] of Object.entries(allDeps)) {
      expect(version, `${name} must use an exact pinned version`).toMatch(/^\d+\.\d+\.\d+$/);
    }
  });
});
