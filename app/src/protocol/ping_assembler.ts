import { type BeamFramePayload } from './types.js';

export interface AssembledPing {
  readonly timestampUs: bigint;
  readonly settingsId: number;
  readonly calibrationId: number;
  readonly activeSlotsMask: number;
  readonly channelCount: number;
  readonly beamCount: number;
  readonly rangeBins: number;
  readonly magnitudes: Uint16Array;
  readonly beamValid: Uint8Array;
  readonly receivedBeams: number;
  readonly missingBeams: number;
}

export interface PingAssemblerConfig {
  readonly defaultBeamCount?: number;
}

// Reassembles FLS1 BEAM_FRAME slices into complete polar frames.
// Auto-adapts to 32/64/96/128ch geometry and leaves dropped slices explicitly marked as gaps (beamValid[b] = 0).
export class PingAssembler {
  private currentTimestampUs: bigint | null = null;
  private settingsId = 0;
  private calibrationId = 0;
  private activeSlotsMask = 0x01;
  private channelCount = 32;
  private observedMaxBeamCount: number;
  private rangeBins = 0;
  private slices = new Map<number, BeamFramePayload>();

  constructor(config?: PingAssemblerConfig) {
    this.observedMaxBeamCount = config?.defaultBeamCount ?? 0;
  }

  ingestSlice(timestampUs: bigint, slice: BeamFramePayload): AssembledPing | null {
    let completed: AssembledPing | null = null;

    if (this.currentTimestampUs !== null && timestampUs !== this.currentTimestampUs) {
      completed = this.flush();
    }

    // Channel count change (e.g. hot-swapping 32ch <-> 128ch head or replay) resets beam-count watermark
    if (this.slices.size === 0 && slice.channelCount !== this.channelCount) {
      this.observedMaxBeamCount = 0;
    }

    if (this.currentTimestampUs === null) {
      this.currentTimestampUs = timestampUs;
      this.settingsId = slice.settingsId;
      this.calibrationId = slice.calibrationId;
      this.activeSlotsMask = slice.activeSlotsMask;
      this.channelCount = slice.channelCount;
      this.rangeBins = 0;
    }

    const endBin = slice.rangeBinStart + slice.magnitudes.length;
    if (endBin > this.rangeBins) {
      this.rangeBins = endBin;
    }
    if (slice.beamIndex + 1 > this.observedMaxBeamCount) {
      this.observedMaxBeamCount = slice.beamIndex + 1;
    }
    this.slices.set(slice.beamIndex, slice);
    return completed;
  }

  flush(): AssembledPing | null {
    if (this.currentTimestampUs === null || this.slices.size === 0 || this.rangeBins === 0) {
      this.clearCurrent();
      return null;
    }

    const beamCount = Math.max(this.observedMaxBeamCount, ...Array.from(this.slices.keys(), (k) => k + 1));
    const magnitudes = new Uint16Array(beamCount * this.rangeBins);
    const beamValid = new Uint8Array(beamCount);

    let receivedBeams = 0;
    for (const [beamIdx, slice] of this.slices.entries()) {
      if (beamIdx >= beamCount) continue;
      beamValid[beamIdx] = 1;
      receivedBeams += 1;
      const base = beamIdx * this.rangeBins + slice.rangeBinStart;
      const copyLen = Math.min(slice.magnitudes.length, this.rangeBins - slice.rangeBinStart);
      for (let i = 0; i < copyLen; i++) {
        magnitudes[base + i] = slice.magnitudes[i];
      }
    }

    const assembled: AssembledPing = {
      timestampUs: this.currentTimestampUs,
      settingsId: this.settingsId,
      calibrationId: this.calibrationId,
      activeSlotsMask: this.activeSlotsMask,
      channelCount: this.channelCount,
      beamCount,
      rangeBins: this.rangeBins,
      magnitudes,
      beamValid,
      receivedBeams,
      missingBeams: Math.max(0, beamCount - receivedBeams),
    };
    this.clearCurrent();
    return assembled;
  }

  reset(): void {
    this.observedMaxBeamCount = 0;
    this.clearCurrent();
  }

  private clearCurrent(): void {
    this.currentTimestampUs = null;
    this.slices.clear();
    this.rangeBins = 0;
  }
}
