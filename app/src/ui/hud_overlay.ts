import { type StreamHealth } from '../protocol/stream_tracker.js';
import { type StatusPayload, TripFlagBit } from '../protocol/types.js';
import { type ImuGuidanceSnapshot } from './imu_guidance.js';
import { computeFanViewport, polarToCanvas } from './webgl_fan_renderer.js';

export interface HudRenderState {
  readonly rangeMaxM: number;
  readonly channelCount: number;
  readonly beamwidthDeg: number;
  readonly soundSpeedMps: number;
  readonly fps: number;
  readonly missingBeams: number;
  readonly status: StatusPayload | null;
  readonly imu: ImuGuidanceSnapshot;
  readonly health: Readonly<StreamHealth>;
}

export function decodeTripFlags(flags: number): string[] {
  const labels: string[] = [];
  if (flags & TripFlagBit.HV_OVP) labels.push('HV OVP TRIP');
  if (flags & TripFlagBit.DRY_SUBMERSION) labels.push('DRY INHIBIT');
  if (flags & TripFlagBit.OVER_TEMP) labels.push('OVER-TEMP');
  if (flags & TripFlagBit.LEAK_HUMIDITY) labels.push('LEAK ALARM');
  if (flags & TripFlagBit.CAVITATION) labels.push('CAVITATION');
  return labels;
}

// High-contrast sunlight Canvas2D HUD overlay for range/azimuth markings and +/-0.1 deg IMU level (UI-2/3).
export class HudOverlay {
  private readonly ctx: CanvasRenderingContext2D;
  private width = 1;
  private height = 1;

  constructor(canvas: HTMLCanvasElement) {
    const ctx = canvas.getContext('2d');
    if (!ctx) throw new Error('2D HUD canvas context unavailable');
    this.ctx = ctx;
    this.resize(canvas.width || 640, canvas.height || 400);
  }

  resize(width: number, height: number): void {
    this.width = Math.max(1, Math.floor(width));
    this.height = Math.max(1, Math.floor(height));
  }

  draw(state: HudRenderState): void {
    const ctx = this.ctx;
    ctx.clearRect(0, 0, this.width, this.height);
    const vp = computeFanViewport(this.width, this.height, state.imu.mode);

    // Azimuth labels (-60..+60 deg)
    ctx.font = '700 13px ui-monospace, SFMono-Regular, monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    for (const deg of [-60, -30, 0, 30, 60]) {
      const pt = polarToCanvas(vp, 1.045, deg);
      ctx.fillStyle = '#05080f';
      ctx.fillText(`${deg > 0 ? '+' : ''}${deg}°`, pt.x + 1, pt.y + 1);
      ctx.fillStyle = '#f8fafc';
      ctx.fillText(`${deg > 0 ? '+' : ''}${deg}°`, pt.x, pt.y);
    }

    // Range ring labels along right edge (offset below +60 deg rim so 20m never touches +60 deg)
    const rings = state.rangeMaxM <= 15 ? 3 : state.rangeMaxM <= 30 ? 4 : 6;
    ctx.textAlign = 'left';
    for (let i = 1; i <= rings; i++) {
      const norm = i / rings;
      const dist = (state.rangeMaxM * norm).toFixed(0);
      const pt = polarToCanvas(vp, norm, 60);
      const dy = i === rings ? 16 : 6;
      ctx.fillStyle = '#05080f';
      ctx.fillText(`${dist}m`, pt.x + 9, pt.y + dy + 1);
      ctx.fillStyle = '#fde047';
      ctx.fillText(`${dist}m`, pt.x + 8, pt.y + dy);
    }

    this.drawImuBubble(state.imu);
    this.drawTopBadges(state);
    this.drawTripAlarms(state.status);
  }

  private drawImuBubble(imu: ImuGuidanceSnapshot): void {
    const ctx = this.ctx;
    const bx = 18;
    const by = this.width < 680 ? 62 : 56;
    const bw = 200;
    const bh = 68;

    ctx.fillStyle = 'rgba(5, 8, 15, 0.86)';
    ctx.strokeStyle =
      imu.levelState === 'level' ? '#22c55e' : imu.levelState === 'adjust' ? '#facc15' : '#ef4444';
    ctx.lineWidth = 2.5;
    ctx.fillRect(bx, by, bw, bh);
    ctx.strokeRect(bx, by, bw, bh);

    ctx.font = '700 13px ui-monospace, SFMono-Regular, monospace';
    ctx.textAlign = 'left';
    ctx.fillStyle = '#f8fafc';
    ctx.fillText(
      `P:${imu.pitchDeg.toFixed(1)}° R:${imu.rollDeg.toFixed(1)}°`,
      bx + 10,
      by + 20,
    );
    ctx.fillStyle = '#38bdf8';
    ctx.fillText(`HDG ${imu.headingDeg.toFixed(1)}° · ${imu.mode.toUpperCase()}`, bx + 10, by + 39);
    ctx.fillStyle =
      imu.levelState === 'level' ? '#4ade80' : imu.levelState === 'adjust' ? '#fde047' : '#f87171';
    ctx.fillText(imu.instruction, bx + 10, by + 57);
  }

  private drawTopBadges(state: HudRenderState): void {
    const ctx = this.ctx;
    const tempC = state.status ? (state.status.waterTempCx100 / 100).toFixed(1) : '4.0';
    const hvPos = state.status ? (state.status.hvPosVx10 / 10).toFixed(1) : '--';
    const partA =
      `${state.channelCount}ch (${state.beamwidthDeg.toFixed(2)}°) · ` +
      `${tempC}°C · c=${state.soundSpeedMps.toFixed(1)}m/s`;
    const partB =
      `HV±${hvPos}V · ${state.fps.toFixed(0)}fps · ` +
      `RX:${state.health.received} LOST:${state.health.lost} GAP:${state.missingBeams}`;
    const compact = this.width < 680;
    const boxW = Math.min(this.width - 28, compact ? this.width - 28 : 760);
    const boxH = compact ? 44 : 34;

    ctx.fillStyle = 'rgba(5, 8, 15, 0.88)';
    ctx.fillRect(14, 10, boxW, boxH);
    ctx.strokeStyle = '#334155';
    ctx.lineWidth = 1.5;
    ctx.strokeRect(14, 10, boxW, boxH);

    ctx.font = compact
      ? '700 12px ui-monospace, SFMono-Regular, monospace'
      : '700 13px ui-monospace, SFMono-Regular, monospace';
    ctx.textAlign = 'left';
    ctx.fillStyle = '#f8fafc';
    if (compact) {
      ctx.fillText(partA, 22, 24);
      ctx.fillStyle = '#cbd5e1';
      ctx.fillText(partB, 22, 41);
    } else {
      ctx.fillText(`${partA} · ${partB}`, 24, 28);
    }
  }

  private drawTripAlarms(status: StatusPayload | null): void {
    if (!status || status.tripFlags === 0) return;
    const alarms = decodeTripFlags(status.tripFlags);
    if (alarms.length === 0) return;
    const ctx = this.ctx;
    const banner = `TX INHIBITED: ${alarms.join(' · ')}`;
    ctx.fillStyle = '#dc2626';
    ctx.fillRect(this.width * 0.5 - 210, 56, 420, 36);
    ctx.strokeStyle = '#fef08a';
    ctx.lineWidth = 2;
    ctx.strokeRect(this.width * 0.5 - 210, 56, 420, 36);
    ctx.font = '800 14px ui-monospace, SFMono-Regular, monospace';
    ctx.textAlign = 'center';
    ctx.fillStyle = '#ffffff';
    ctx.fillText(banner, this.width * 0.5, 74);
  }
}
