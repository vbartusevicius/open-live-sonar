import { type PaletteId } from '../dsp/types.js';
import { type StreamHealth } from '../protocol/stream_tracker.js';
import { type StatusPayload, TripFlagBit } from '../protocol/types.js';
import { type ImuGuidanceSnapshot } from './imu_guidance.js';
import { NORDIC_THEMES, type NordicThemeTokens, type UiThemeMode } from './theme.js';
import { computeFanViewport, polarToCanvas } from './webgl_fan_renderer.js';

export interface HudRenderState {
  readonly rangeMaxM: number;
  readonly gainDb: number;
  readonly boostOn: boolean;
  readonly depthShade: boolean;
  readonly channelCount: number;
  readonly beamwidthDeg: number;
  readonly soundSpeedMps: number;
  readonly fps: number;
  readonly missingBeams: number;
  readonly paused: boolean;
  readonly recording: boolean;
  readonly showGrid: boolean;
  readonly paletteId: PaletteId;
  readonly colorLimit: number;
  readonly themeMode: UiThemeMode;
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

const CARDINALS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'] as const;

function cardinalOf(deg: number): string {
  return CARDINALS[Math.round((((deg % 360) + 360) % 360) / 45) % 8];
}

// Centered Nordic Blue marine HUD: pure unobstructed 120 deg radar + single 2-D Depth x Size scale legend.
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
    const t = NORDIC_THEMES[state.themeMode];
    ctx.clearRect(0, 0, this.width, this.height);
    const vp = computeFanViewport(this.width, this.height, state.imu.mode);

    if (state.showGrid) {
      this.drawGridLabels(vp, state.rangeMaxM, t);
    }
    this.drawTransducerApex(vp, t);
    this.drawTopLeftReadout(state, t);
    this.drawTopRightCompass(state.imu, t);
    this.drawTripAlarms(state.status, t);
  }

  private drawHaloText(text: string, x: number, y: number, fill: string, halo: string): void {
    const ctx = this.ctx;
    ctx.lineJoin = 'round';
    ctx.lineWidth = 3;
    ctx.strokeStyle = halo;
    ctx.strokeText(text, x, y);
    ctx.fillStyle = fill;
    ctx.fillText(text, x, y);
  }

  private drawGridLabels(
    vp: ReturnType<typeof computeFanViewport>,
    rangeMaxM: number,
    t: NordicThemeTokens,
  ): void {
    const ctx = this.ctx;
    ctx.font = '600 11px ui-monospace, SFMono-Regular, Menlo, monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';

    for (const deg of [-60, -30, 0, 30, 60]) {
      const pt = polarToCanvas(vp, 1.045, deg);
      const x = Math.max(22, Math.min(this.width - 28, pt.x));
      this.drawHaloText(`${deg > 0 ? '+' : ''}${deg}°`, x, pt.y, t.inkSecondary, t.textHalo);
    }

    const rings = rangeMaxM <= 15 ? 3 : rangeMaxM <= 30 ? 4 : 6;
    ctx.textAlign = 'left';
    for (let i = 1; i <= rings; i++) {
      const norm = i / rings;
      const dist = (rangeMaxM * norm).toFixed(0);
      const pt = polarToCanvas(vp, norm, 60);
      const dy = i === rings ? 14 : 4;
      const lx = Math.min(this.width - 36, pt.x + 8);
      this.drawHaloText(`${dist}m`, lx, pt.y + dy, t.inkPrimary, t.textHalo);
    }
  }

  private drawTransducerApex(vp: ReturnType<typeof computeFanViewport>, t: NordicThemeTokens): void {
    const ctx = this.ctx;
    ctx.save();
    ctx.translate(vp.apexX, vp.apexY);
    ctx.fillStyle = t.cardBg;
    ctx.strokeStyle = t.accent;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.roundRect(-10, -4, 20, 8, 3);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  private drawTopLeftReadout(state: HudRenderState, t: NordicThemeTokens): void {
    const ctx = this.ctx;
    const compact = this.width < 560 || this.height < 480;
    const tempC = state.status ? (state.status.waterTempCx100 / 100).toFixed(1) : '4.0';
    const x = 16;
    const y = compact ? 12 : 16;

    ctx.textAlign = 'left';
    ctx.textBaseline = 'top';

    const rangeTxt = `${state.rangeMaxM.toFixed(0)} m`;
    ctx.font = compact
      ? '700 26px -apple-system, BlinkMacSystemFont, Roboto, sans-serif'
      : '700 32px -apple-system, BlinkMacSystemFont, Roboto, sans-serif';
    ctx.fillStyle = t.inkPrimary;
    ctx.fillText(rangeTxt, x, y);

    const rangeW = ctx.measureText(rangeTxt).width;
    const modeTxt = state.imu.mode.toUpperCase();
    ctx.font = '700 10px -apple-system, BlinkMacSystemFont, Roboto, sans-serif';
    const pillW = ctx.measureText(modeTxt).width + 14;
    const pillX = x + rangeW + 10;
    const pillY = y + (compact ? 4 : 7);
    ctx.fillStyle = t.accentSoft;
    ctx.strokeStyle = t.accent;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(pillX, pillY, pillW, 20, 5);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = t.accent;
    ctx.textBaseline = 'middle';
    ctx.fillText(modeTxt, pillX + 7, pillY + 10);

    ctx.textBaseline = 'top';
    const y2 = y + (compact ? 30 : 38);
    const liveOk = !state.paused && state.health.lost === 0 && (state.status?.tripFlags ?? 0) === 0;
    ctx.fillStyle = state.paused ? t.warn : liveOk ? t.ok : t.warn;
    ctx.beginPath();
    ctx.arc(x + 4, y2 + 6, 3.5, 0, Math.PI * 2);
    ctx.fill();

    ctx.font = '600 12px -apple-system, BlinkMacSystemFont, Roboto, sans-serif';
    ctx.fillStyle = t.inkSecondary;
    const statusSuffix = state.paused ? '  ·  PAUSED' : '';
    ctx.fillText(`${tempC}°C${statusSuffix}`, x + 13, y2);

    const y3 = y2 + 18;
    const gainSign = state.gainDb >= 0 ? '+' : '';
    const boostTag = state.boostOn ? '  ·  BOOST' : '';
    ctx.font = '600 11px ui-monospace, SFMono-Regular, Menlo, monospace';
    ctx.fillStyle = state.boostOn ? t.accent : t.inkMuted;
    ctx.fillText(`Gain ${gainSign}${state.gainDb} dB${boostTag}`, x, y3);

    if (state.recording) {
      const y4 = y3 + 18;
      ctx.fillStyle = t.fault;
      ctx.beginPath();
      ctx.arc(x + 5, y4 + 6, 4, 0, Math.PI * 2);
      ctx.fill();
      ctx.font = '700 11px -apple-system, BlinkMacSystemFont, Roboto, sans-serif';
      ctx.fillStyle = t.inkPrimary;
      ctx.fillText('RECORDING', x + 14, y4);
    }
  }

  private drawTopRightCompass(imu: ImuGuidanceSnapshot, t: NordicThemeTokens): void {
    const ctx = this.ctx;
    const compact = this.width < 560 || this.height < 480;
    const r = compact ? 18 : 22;
    const cx = this.width - (compact ? 30 : 38);
    const cy = compact ? 28 : 36;

    ctx.fillStyle = t.cardBg;
    ctx.strokeStyle = t.cardBorder;
    ctx.lineWidth = 1.25;
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    const hdgRad = ((imu.headingDeg - 90) * Math.PI) / 180;
    ctx.fillStyle = t.accentSoft;
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.arc(cx, cy, r - 2, hdgRad - Math.PI / 3, hdgRad + Math.PI / 3);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = t.inkSecondary;
    ctx.font = '700 9px ui-monospace, SFMono-Regular, monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('N', cx, cy - r - 6);

    const offLevel = imu.levelState !== 'level';
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate((imu.rollDeg * Math.PI) / 180);
    const pitchPx = Math.max(-8, Math.min(8, -imu.pitchDeg * 2.2));
    ctx.strokeStyle = offLevel ? t.warn : t.ok;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(-8, pitchPx);
    ctx.lineTo(8, pitchPx);
    ctx.stroke();
    ctx.restore();

    const tx = cx - r - 10;
    ctx.textAlign = 'right';
    ctx.textBaseline = 'top';
    ctx.font = '700 12px -apple-system, BlinkMacSystemFont, Roboto, sans-serif';
    ctx.fillStyle = t.inkPrimary;
    ctx.fillText(`${Math.round(imu.headingDeg)}° ${cardinalOf(imu.headingDeg)}`, tx, cy - 14);

    ctx.font = '600 11px -apple-system, BlinkMacSystemFont, Roboto, sans-serif';
    ctx.fillStyle = offLevel ? t.warn : t.ok;
    const tiltTxt = offLevel
      ? `${imu.pitchErrorDeg > 0 ? 'Tilt Up' : 'Tilt Down'} ${Math.abs(imu.pitchErrorDeg).toFixed(1)}°`
      : `Level ${imu.pitchDeg >= 0 ? '+' : ''}${imu.pitchDeg.toFixed(1)}°`;
    ctx.fillText(tiltTxt, tx, cy + 2);
  }

  private drawTripAlarms(status: StatusPayload | null, t: NordicThemeTokens): void {
    if (!status) return;
    const alarms = decodeTripFlags(status.tripFlags);
    const rh = status.housingEnv?.humidityPct ?? 0;
    if (rh >= 65 && !(status.tripFlags & TripFlagBit.LEAK_HUMIDITY)) {
      alarms.push(`Housing humidity ${rh.toFixed(0)}%`);
    }
    if (alarms.length === 0) return;

    const ctx = this.ctx;
    const critical = status.tripFlags !== 0 || rh >= 80;
    const accent = critical ? t.fault : t.warn;
    const label = alarms.join(' · ');
    ctx.font = '600 12px -apple-system, BlinkMacSystemFont, Roboto, sans-serif';
    const textW = ctx.measureText(label).width;
    const bw = Math.min(this.width - 36, Math.max(180, textW + 40));
    const bx = this.width * 0.5 - bw / 2;

    ctx.fillStyle = t.cardBg;
    ctx.strokeStyle = accent;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.roundRect(bx, 14, bw, 32, 8);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = accent;
    ctx.beginPath();
    ctx.arc(bx + 15, 30, 4, 0, Math.PI * 2);
    ctx.fill();

    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = t.inkPrimary;
    ctx.fillText(label, bx + 26, 30, bw - 34);
  }
}
