import { type AssembledPing } from '../protocol/ping_assembler.js';

export enum PaletteId {
  AmberGold = 0,
  CopperIce = 1,
  HighContrastMono = 2,
  BlueFire = 3,
}

export interface WaterConditions {
  readonly temperatureC: number;
  readonly salinityPsu: number;
}

export interface TvgSettings {
  readonly gainDb: number;
  readonly spreadingFactor: number;
  readonly dynamicRangeDb: number;
  readonly noiseFloorDb: number;
}

export interface ClutterSettings {
  readonly clutterSuppression: number;
  readonly bgAlpha: number;
  readonly mtiEnabled: boolean;
  readonly mtiThresholdDb: number;
  readonly mtiHighlight: boolean;
}

export interface DisplayProcessingOptions {
  readonly rangeStartM: number;
  readonly rangeStepM: number;
  readonly water: WaterConditions;
  readonly tvg: TvgSettings;
  readonly clutter: ClutterSettings;
  readonly palette: PaletteId;
}

export interface ProcessedFanFrame {
  readonly beamCount: number;
  readonly rangeBins: number;
  readonly channelCount: number;
  readonly soundSpeedMps: number;
  readonly absorptionDbPerM: number;
  readonly beamwidthDeg: number;
  readonly rgba: Uint8Array;
  readonly intensity: Uint8Array;
  readonly mti: Uint8Array;
}

export const DEFAULT_TVG_SETTINGS: TvgSettings = {
  gainDb: 0.0,
  spreadingFactor: 20.0,
  dynamicRangeDb: 46.0,
  noiseFloorDb: 62.0,
};

export const DEFAULT_CLUTTER_SETTINGS: ClutterSettings = {
  clutterSuppression: 0.35,
  bgAlpha: 0.12,
  mtiEnabled: false,
  mtiThresholdDb: 14.0,
  mtiHighlight: true,
};

// Dependency-inverted DSP engine contract fulfilled by WasmDspEngine (real C++20 dsp/ WASM).
export interface IDspEngine {
  soundSpeedMps(water: WaterConditions): number;
  absorptionDbPerM(water: WaterConditions, freqHz?: number): number;
  beamwidthDeg(channels: number, water: WaterConditions): number;
  processPing(ping: AssembledPing, options: DisplayProcessingOptions): ProcessedFanFrame;
  beamformPixel(
    channels: number,
    mode: 'das' | 'fresnel',
    iqInterleaved: Int16Array,
    rangeM: number,
    angleDeg: number,
    water: WaterConditions,
  ): number;
  resetHistory(): void;
  dispose(): void;
}
