import { type AssembledPing } from '../protocol/ping_assembler.js';

export enum PaletteId {
  AmberGold = 0,
  BlackEmerald = 1,
  Lava = 2,
  Aqua = 3,
  HighContrastMono = 4,
}

export interface PaletteMeta {
  readonly id: PaletteId;
  readonly name: string;
  readonly shortName: string;
  readonly stops: readonly string[];
}

export const PALETTE_CATALOG: readonly PaletteMeta[] = [
  { id: PaletteId.AmberGold, name: 'Amber Gold', shortName: 'AMBER', stops: ['#03060c', '#802c06', '#e87c0e', '#ffd648', '#fffdec'] },
  { id: PaletteId.BlackEmerald, name: 'Black Emerald', shortName: 'EMERALD', stops: ['#02070a', '#0a7240', '#30ce5c', '#b6fc56', '#f6ffec'] },
  { id: PaletteId.Lava, name: 'Lava', shortName: 'LAVA', stops: ['#04040e', '#981218', '#ee5c0e', '#ffce34', '#fffee8'] },
  { id: PaletteId.Aqua, name: 'Aqua', shortName: 'AQUA', stops: ['#030812', '#0d3b80', '#0e80ba', '#38d8e0', '#f6ea5c'] },
  { id: PaletteId.HighContrastMono, name: 'Sunlight Mono', shortName: 'MONO', stops: ['#020408', '#38424e', '#808c98', '#dee6ee', '#ffffff'] },
];

export interface WaterConditions {
  readonly temperatureC: number;
  readonly salinityPsu: number;
}

export interface TvgSettings {
  readonly gainDb: number;
  readonly spreadingFactor: number;
  readonly dynamicRangeDb: number;
  readonly noiseFloorDb: number;
  readonly colorGain: number;
  readonly colorLimit: number;
}

export interface ClutterSettings {
  readonly clutterSuppression: number;
  readonly bgAlpha: number;
  readonly mtiEnabled: boolean;
  readonly mtiThresholdDb: number;
  readonly mtiHighlight: boolean;
  readonly noiseReject: number; // 0=Off, 1=Low, 2=Med, 3=High
  readonly trailsDecay: number; // 0.0=Off, 0.45=Short, 0.72=Med, 0.88=Long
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
  colorGain: 1.15,
  colorLimit: 0.06,
};

export const DEFAULT_CLUTTER_SETTINGS: ClutterSettings = {
  clutterSuppression: 0.12,
  bgAlpha: 0.08,
  mtiEnabled: false,
  mtiThresholdDb: 14.0,
  mtiHighlight: false,
  noiseReject: 2,
  trailsDecay: 0.52,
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
