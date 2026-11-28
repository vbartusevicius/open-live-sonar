import { type AssembledPing } from '../protocol/ping_assembler.js';
import {
  type DisplayProcessingOptions,
  type IDspEngine,
  type ProcessedFanFrame,
  type WaterConditions,
} from './types.js';

export interface FlsDspWasmExports {
  HEAPU8: Uint8Array;
  HEAPU16: Uint16Array;
  HEAP16: Int16Array;
  _malloc(bytes: number): number;
  _free(ptr: number): void;
  _fls_sound_speed_mps(tempC: number, salinityPsu: number): number;
  _fls_absorption_db_per_m(tempC: number, salinityPsu: number, freqHz: number): number;
  _fls_beamwidth_deg(channels: number, tempC: number, salinityPsu: number): number;
  _fls_processor_create(): number;
  _fls_processor_destroy(handle: number): void;
  _fls_processor_reset(handle: number): void;
  _fls_processor_process(
    handle: number,
    magsPtr: number,
    validPtr: number,
    beamCount: number,
    rangeBins: number,
    rangeStartM: number,
    rangeStepM: number,
    tempC: number,
    salinityPsu: number,
    gainDb: number,
    spreadingFactor: number,
    dynamicRangeDb: number,
    noiseFloorDb: number,
    colorGain: number,
    colorLimit: number,
    clutterSuppression: number,
    bgAlpha: number,
    mtiEnabled: number,
    mtiThresholdDb: number,
    mtiHighlight: number,
    noiseReject: number,
    trailsDecay: number,
    paletteId: number,
    outRgbaPtr: number,
    outIntensityPtr: number,
    outMtiPtr: number,
  ): number;
  _fls_beamform_pixel(
    channels: number,
    modeFresnel: number,
    iqPtr: number,
    rangeM: number,
    angleDeg: number,
    tempC: number,
    salinityPsu: number,
  ): number;
}

export type WasmModuleFactory = (opts?: {
  wasmBinary?: Uint8Array;
  locateFile?: (path: string) => string;
}) => Promise<FlsDspWasmExports>;

interface ScratchBuffers {
  capacityPixels: number;
  capacityBeams: number;
  magsPtr: number;
  validPtr: number;
  rgbaPtr: number;
  intensityPtr: number;
  mtiPtr: number;
}

// Wraps the compiled C++20 dsp/ WebAssembly module with reusable heap scratch buffers for >=30 fps.
export class WasmDspEngine implements IDspEngine {
  private readonly mod: FlsDspWasmExports;
  private handle: number;
  private scratch: ScratchBuffers | null = null;
  private disposed = false;

  constructor(mod: FlsDspWasmExports) {
    this.mod = mod;
    this.handle = mod._fls_processor_create();
    if (this.handle === 0) {
      throw new Error('Failed to create C++20 DisplayPostProcessor in WASM');
    }
  }

  static async createFromUrl(
    mjsUrl = './wasm/fls_dsp.mjs',
    wasmUrl = './wasm/fls_dsp.wasm',
  ): Promise<WasmDspEngine> {
    const base = typeof window !== 'undefined' ? window.location.href : import.meta.url;
    const resolvedMjs = new URL(mjsUrl, base).href;
    const resolvedWasm = new URL(wasmUrl, base).href;
    const imported = (await import(/* @vite-ignore */ resolvedMjs)) as { default: WasmModuleFactory };
    const resp = await fetch(resolvedWasm);
    if (!resp.ok) {
      throw new Error(`Failed to fetch DSP WASM binary from ${resolvedWasm}: HTTP ${resp.status}`);
    }
    const wasmBinary = new Uint8Array(await resp.arrayBuffer());
    const mod = await imported.default({ wasmBinary });
    return new WasmDspEngine(mod);
  }

  static async createFromFactory(
    factory: WasmModuleFactory,
    wasmBinary: Uint8Array,
  ): Promise<WasmDspEngine> {
    const mod = await factory({ wasmBinary });
    return new WasmDspEngine(mod);
  }

  soundSpeedMps(water: WaterConditions): number {
    this.assertAlive();
    const c = this.mod._fls_sound_speed_mps(water.temperatureC, water.salinityPsu);
    if (c < 0) throw new Error(`Invalid water conditions: T=${water.temperatureC}C, S=${water.salinityPsu}`);
    return c;
  }

  absorptionDbPerM(water: WaterConditions, freqHz = 512000): number {
    this.assertAlive();
    const a = this.mod._fls_absorption_db_per_m(water.temperatureC, water.salinityPsu, freqHz);
    if (a < 0) throw new Error('Invalid absorption parameters');
    return a;
  }

  beamwidthDeg(channels: number, water: WaterConditions): number {
    this.assertAlive();
    const bw = this.mod._fls_beamwidth_deg(channels, water.temperatureC, water.salinityPsu);
    if (bw < 0) throw new Error(`Unsupported channel count for Stake head: ${channels}`);
    return bw;
  }

  processPing(ping: AssembledPing, options: DisplayProcessingOptions): ProcessedFanFrame {
    this.assertAlive();
    const pixels = ping.beamCount * ping.rangeBins;
    const buf = this.ensureScratch(pixels, ping.beamCount);

    // Copy inputs into WASM linear memory (always re-read HEAP views in case memory grew)
    this.mod.HEAPU16.set(ping.magnitudes, buf.magsPtr >>> 1);
    this.mod.HEAPU8.set(ping.beamValid, buf.validPtr);

    const rc = this.mod._fls_processor_process(
      this.handle,
      buf.magsPtr,
      buf.validPtr,
      ping.beamCount,
      ping.rangeBins,
      options.rangeStartM,
      options.rangeStepM,
      options.water.temperatureC,
      options.water.salinityPsu,
      options.tvg.gainDb,
      options.tvg.spreadingFactor,
      options.tvg.dynamicRangeDb,
      options.tvg.noiseFloorDb,
      options.tvg.colorGain,
      options.tvg.colorLimit,
      options.clutter.clutterSuppression,
      options.clutter.bgAlpha,
      options.clutter.mtiEnabled ? 1 : 0,
      options.clutter.mtiThresholdDb,
      options.clutter.mtiHighlight ? 1 : 0,
      options.clutter.noiseReject,
      options.clutter.trailsDecay,
      options.palette,
      buf.rgbaPtr,
      buf.intensityPtr,
      buf.mtiPtr,
    );
    if (rc !== 0) {
      throw new Error(`WASM fls_processor_process failed with code ${rc}`);
    }

    const rgba = this.mod.HEAPU8.slice(buf.rgbaPtr, buf.rgbaPtr + pixels * 4);
    const intensity = this.mod.HEAPU8.slice(buf.intensityPtr, buf.intensityPtr + pixels);
    const mti = this.mod.HEAPU8.slice(buf.mtiPtr, buf.mtiPtr + pixels);
    const ch = ping.channelCount === 32 || ping.channelCount === 64 || ping.channelCount === 96 || ping.channelCount === 128
      ? ping.channelCount
      : 32;

    return {
      beamCount: ping.beamCount,
      rangeBins: ping.rangeBins,
      channelCount: ping.channelCount,
      soundSpeedMps: this.soundSpeedMps(options.water),
      absorptionDbPerM: this.absorptionDbPerM(options.water),
      beamwidthDeg: this.beamwidthDeg(ch, options.water),
      rgba,
      intensity,
      mti,
    };
  }

  beamformPixel(
    channels: number,
    mode: 'das' | 'fresnel',
    iqInterleaved: Int16Array,
    rangeM: number,
    angleDeg: number,
    water: WaterConditions,
  ): number {
    this.assertAlive();
    if (iqInterleaved.length < channels * 2) {
      throw new Error(`Expected at least ${channels * 2} interleaved Q15 samples`);
    }
    const ptr = this.mod._malloc(channels * 4);
    try {
      this.mod.HEAP16.set(iqInterleaved.subarray(0, channels * 2), ptr >>> 1);
      const mag = this.mod._fls_beamform_pixel(
        channels,
        mode === 'fresnel' ? 1 : 0,
        ptr,
        rangeM,
        angleDeg,
        water.temperatureC,
        water.salinityPsu,
      );
      if (mag < 0) throw new Error(`WASM beamform failed with code ${mag}`);
      return mag;
    } finally {
      this.mod._free(ptr);
    }
  }

  resetHistory(): void {
    this.assertAlive();
    this.mod._fls_processor_reset(this.handle);
  }

  dispose(): void {
    if (this.disposed) return;
    this.freeScratch();
    if (this.handle !== 0) {
      this.mod._fls_processor_destroy(this.handle);
      this.handle = 0;
    }
    this.disposed = true;
  }

  private ensureScratch(pixels: number, beams: number): ScratchBuffers {
    if (
      this.scratch &&
      this.scratch.capacityPixels >= pixels &&
      this.scratch.capacityBeams >= beams
    ) {
      return this.scratch;
    }
    this.freeScratch();
    this.scratch = {
      capacityPixels: pixels,
      capacityBeams: beams,
      magsPtr: this.mod._malloc(pixels * 2),
      validPtr: this.mod._malloc(beams),
      rgbaPtr: this.mod._malloc(pixels * 4),
      intensityPtr: this.mod._malloc(pixels),
      mtiPtr: this.mod._malloc(pixels),
    };
    return this.scratch;
  }

  private freeScratch(): void {
    if (!this.scratch) return;
    this.mod._free(this.scratch.magsPtr);
    this.mod._free(this.scratch.validPtr);
    this.mod._free(this.scratch.rgbaPtr);
    this.mod._free(this.scratch.intensityPtr);
    this.mod._free(this.scratch.mtiPtr);
    this.scratch = null;
  }

  private assertAlive(): void {
    if (this.disposed) {
      throw new Error('WasmDspEngine has been disposed');
    }
  }
}
