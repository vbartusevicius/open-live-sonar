import { type ImuTelemetry } from '../protocol/types.js';

export type SonarOrientationMode = 'perspective' | 'forward' | 'down';
export type TargetWaterLayer = 'surface' | 'mid' | 'bottom';
export type LevelState = 'level' | 'adjust' | 'steep';

export interface TiltGuidanceConfig {
  readonly waterDepthM: number;
  readonly headDepthM: number;
  readonly targetRangeM: number;
  readonly targetLayer: TargetWaterLayer;
  readonly levelToleranceDeg?: number;
}

export interface ImuGuidanceSnapshot {
  readonly mode: SonarOrientationMode;
  readonly pitchDeg: number;
  readonly rollDeg: number;
  readonly headingDeg: number;
  readonly desiredPitchDeg: number;
  readonly pitchErrorDeg: number;
  readonly levelState: LevelState;
  readonly instruction: string;
  readonly updateHz: number;
}

function roundTenth(v: number): number {
  return Math.round(v * 10) / 10;
}

// IMU level, heading & tilt guidance (UI-2: reads +/-0.1 deg, >=10 Hz; IMG-9: mode follows head orientation).
export class ImuGuidanceModel {
  private lastSampleMs: number | null = null;
  private emaHz = 0;

  detectMode(imu: ImuTelemetry): SonarOrientationMode {
    const absRoll = Math.abs(imu.rollDeg);
    if (absRoll < 45) {
      return 'perspective';
    }
    return imu.pitchDeg <= -45 ? 'down' : 'forward';
  }

  computeDesiredPitchDeg(cfg: TiltGuidanceConfig): number {
    const depth = Math.max(0.5, cfg.waterDepthM);
    const headZ = Math.max(0.1, Math.min(depth - 0.1, cfg.headDepthM));
    const range = Math.max(1.0, cfg.targetRangeM);

    let targetZ = depth * 0.5;
    if (cfg.targetLayer === 'surface') {
      targetZ = Math.min(0.25, depth * 0.2);
    } else if (cfg.targetLayer === 'bottom') {
      targetZ = Math.max(0.2, depth - 0.15);
    }
    // Positive pitch tilts beam upward toward surface; negative tilts downward toward riverbed
    const dzUp = headZ - targetZ;
    return roundTenth((Math.atan2(dzUp, range) * 180) / Math.PI);
  }

  evaluate(
    imu: ImuTelemetry,
    cfg: TiltGuidanceConfig,
    nowMs: number,
  ): ImuGuidanceSnapshot {
    if (this.lastSampleMs !== null && nowMs > this.lastSampleMs) {
      const instHz = 1000 / (nowMs - this.lastSampleMs);
      this.emaHz = this.emaHz === 0 ? instHz : this.emaHz * 0.8 + instHz * 0.2;
    }
    this.lastSampleMs = nowMs;

    const tol = cfg.levelToleranceDeg ?? 0.5;
    const mode = this.detectMode(imu);
    const pitchDeg = roundTenth(imu.pitchDeg);
    const rollDeg = roundTenth(imu.rollDeg);
    const headingDeg = roundTenth(((imu.headingDeg % 360) + 360) % 360);
    const desiredPitchDeg = mode === 'perspective' ? this.computeDesiredPitchDeg(cfg) : 0.0;
    const pitchErrorDeg = roundTenth(desiredPitchDeg - pitchDeg);
    const absErr = Math.abs(pitchErrorDeg);

    let levelState: LevelState = 'level';
    let instruction = `LEVEL OK (${cfg.targetLayer.toUpperCase()})`;
    if (absErr > tol * 4) {
      levelState = 'steep';
      instruction =
        pitchErrorDeg > 0
          ? `TILT UP +${absErr.toFixed(1)}°`
          : `TILT DOWN -${absErr.toFixed(1)}°`;
    } else if (absErr > tol) {
      levelState = 'adjust';
      instruction =
        pitchErrorDeg > 0
          ? `NUDGE UP +${absErr.toFixed(1)}°`
          : `NUDGE DOWN -${absErr.toFixed(1)}°`;
    }

    return {
      mode,
      pitchDeg,
      rollDeg,
      headingDeg,
      desiredPitchDeg,
      pitchErrorDeg,
      levelState,
      instruction,
      updateHz: roundTenth(this.emaHz),
    };
  }
}
