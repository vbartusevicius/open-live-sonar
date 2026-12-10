import { type PaletteId } from '../dsp/types.js';
import { type StreamHealth } from '../protocol/stream_tracker.js';
import { type StatusPayload, TripFlagBit } from '../protocol/types.js';
import { type ImuGuidanceSnapshot, type SonarOrientationMode } from './imu_guidance.js';
import { NORDIC_THEMES, type NordicThemeTokens, type UiThemeMode } from './theme.js';
import { computeFanViewport, polarToCanvas } from './webgl_fan_renderer.js';

export interface HudRenderState {
  readonly rangeMaxM: number;
  readonly activeMode: SonarOrientationMode;
  readonly manualMode: boolean;
  readonly channelCount: number;
  readonly fps: number;
  readonly paused: boolean;
  readonly recording: boolean;
  readonly recElapsedSec: number;
  readonly showGrid: boolean;
  readonly paletteId: PaletteId;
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

export function formatTripAlarmPlain(status: StatusPayload | null): string | null {
  if (!status) return null;
  const parts: string[] = [];
  if (status.tripFlags & TripFlagBit.DRY_SUBMERSION) parts.push('Transmit locked — head out of water');
  if (status.tripFlags & TripFlagBit.HV_OVP) parts.push('HV over-voltage trip');
  if (status.tripFlags & TripFlagBit.OVER_TEMP) parts.push('Head over-temperature');
  const rh = status.housingEnv?.humidityPct ?? 0;
  if (status.tripFlags & TripFlagBit.LEAK_HUMIDITY || rh >= 80) {
    parts.push(`Seal leak (${rh.toFixed(0)}% RH)`);
  } else if (rh >= 65) {
    parts.push(`Seal humidity elevated (${rh.toFixed(0)}% RH)`);
  }
  if (status.tripFlags & TripFlagBit.CAVITATION) parts.push('Cavitation detected');
  return parts.length > 0 ? parts.join(' · ') : null;
}

const CARDINALS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'] as const;

function cardinalOf(deg: number): string {
  return CARDINALS[Math.round((((deg % 360) + 360) % 360) / 45) % 8];
}

function formatTimer(sec: number): string {
  const s = Math.max(0, Math.floor(sec));
  const mm = String(Math.floor(s / 60)).padStart(2, '0');
  const ss = String(s % 60).padStart(2, '0');
  return `${mm}:${ss}`;
}

// Alpine Tactical marine HUD: clean 120-deg polar ticks + enriched low-noise top corners.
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
    const vp = computeFanViewport(this.width, this.height, state.activeMode);

    if (state.showGrid) {
      this.drawGridLabels(vp, state.rangeMaxM, t);
    }
    this.drawTransducerApex(vp, t);
    this.drawTopLeftReadout(state, t);
    this.drawTopRightCompass(state, t);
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
      const y = Math.max(14, Math.min(this.height - 14, pt.y));
      const lbl =
        vp.mode === 'forward'
          ? deg === 60
            ? '0° Surf'
            : deg === -30
              ? '90° Dn'
              : `${60 - deg}°`
          : `${deg > 0 ? '+' : ''}${deg}°`;
      this.drawHaloText(lbl, x, y, t.inkSecondary, t.textHalo);
    }

    const rings = rangeMaxM <= 15 ? 3 : rangeMaxM <= 30 ? 4 : 6;
    ctx.textAlign = vp.mode === 'forward' ? 'center' : 'left';
    for (let i = 1; i <= rings; i++) {
      const norm = i / rings;
      const dist = (rangeMaxM * norm).toFixed(0);
      const pt = polarToCanvas(vp, norm, 60);
      if (vp.mode === 'forward') {
        this.drawHaloText(`${dist}m`, pt.x, Math.max(14, pt.y - 12), t.inkPrimary, t.textHalo);
      } else {
        const dy = i === rings ? 14 : 4;
        const lx = Math.min(this.width - 36, pt.x + 8);
        this.drawHaloText(`${dist}m`, lx, pt.y + dy, t.inkPrimary, t.textHalo);
      }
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
    const waterD = state.imu.depthSlice.waterDepthM.toFixed(1);
    const x = 14;
    const y = compact ? 10 : 14;

    ctx.textAlign = 'left';
    ctx.textBaseline = 'top';

    const rangeTxt = `${state.rangeMaxM.toFixed(0)} m`;
    ctx.font = compact
      ? '700 24px -apple-system, BlinkMacSystemFont, Roboto, sans-serif'
      : '700 30px -apple-system, BlinkMacSystemFont, Roboto, sans-serif';
    ctx.fillStyle = t.inkPrimary;
    ctx.fillText(rangeTxt, x, y);

    const rangeW = ctx.measureText(rangeTxt).width;
    const modeTxt = state.manualMode ? `${state.activeMode.toUpperCase()} · MAN` : state.activeMode.toUpperCase();
    ctx.font = '700 9.5px -apple-system, BlinkMacSystemFont, Roboto, sans-serif';
    const pillW = ctx.measureText(modeTxt).width + 12;
    const pillX = x + rangeW + 10;
    const pillY = y + (compact ? 4 : 7);
    ctx.fillStyle = state.manualMode ? t.accentSoft : t.mode === 'light' ? 'rgba(28,25,23,0.08)' : 'rgba(255,255,255,0.08)';
    ctx.strokeStyle = state.manualMode ? t.accent : t.cardBorder;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(pillX, pillY, pillW, 18, 4);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = state.manualMode ? t.accent : t.inkSecondary;
    ctx.textBaseline = 'middle';
    ctx.fillText(modeTxt, pillX + 6, pillY + 9);

    ctx.textBaseline = 'top';
    const y2 = y + (compact ? 28 : 35);
    ctx.font = '600 12px -apple-system, BlinkMacSystemFont, Roboto, sans-serif';
    ctx.fillStyle = t.inkSecondary;
    const pausePrefix = state.paused ? 'PAUSED · ' : '';
    ctx.fillText(`${pausePrefix}${tempC}°C  ·  Depth ${waterD} m`, x, y2);

    let nextY = y2 + 17;
    if (state.activeMode === 'perspective') {
      const ds = state.imu.depthSlice;
      const hitsBed = ds.hitsBottomAtM !== null && ds.hitsBottomAtM < state.rangeMaxM;
      const sliceTxt = hitsBed
        ? `Scan ${ds.topDepthM.toFixed(1)}–${ds.bottomDepthM.toFixed(1)} m · Hits bottom @ ${ds.hitsBottomAtM?.toFixed(0)} m`
        : `Scan ${ds.topDepthM.toFixed(1)}–${ds.bottomDepthM.toFixed(1)} m`;
      ctx.font = '600 11px ui-monospace, SFMono-Regular, Menlo, monospace';
      ctx.fillStyle = hitsBed ? t.warn : t.accent;
      ctx.fillText(sliceTxt, x, nextY);
      nextY += 16;
    }

    if (state.recording) {
      ctx.fillStyle = t.fault;
      ctx.beginPath();
      ctx.arc(x + 4, nextY + 6, 3.8, 0, Math.PI * 2);
      ctx.fill();
      ctx.font = '700 11px ui-monospace, SFMono-Regular, Menlo, monospace';
      ctx.fillStyle = t.inkPrimary;
      ctx.fillText(`REC ${formatTimer(state.recElapsedSec)}`, x + 13, nextY);
    }
  }

  private drawTopRightCompass(state: HudRenderState, t: NordicThemeTokens): void {
    const ctx = this.ctx;
    const imu = state.imu;
    const compact = this.width < 560 || this.height < 480;
    const r = compact ? 15 : 18;
    const rightX = this.width - 14;
    const cx = rightX - r;
    const cy = (compact ? 12 : 16) + r;

    ctx.fillStyle = t.cardBg;
    ctx.strokeStyle = t.cardBorder;
    ctx.lineWidth = 1.2;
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

    const offLevel = imu.levelState !== 'level';
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate((imu.rollDeg * Math.PI) / 180);
    const pitchPx = Math.max(-7, Math.min(7, -imu.pitchDeg * 2.0));
    ctx.strokeStyle = offLevel ? t.warn : t.ok;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(-7, pitchPx);
    ctx.lineTo(7, pitchPx);
    ctx.stroke();
    ctx.restore();

    const tx = cx - r - 9;
    ctx.textAlign = 'right';
    ctx.textBaseline = 'top';
    ctx.font = '700 12px ui-monospace, SFMono-Regular, Menlo, monospace';
    ctx.fillStyle = t.inkPrimary;
    ctx.fillText(`${Math.round(imu.headingDeg)}° ${cardinalOf(imu.headingDeg)}`, tx, cy - 13);

    ctx.font = '600 11px -apple-system, BlinkMacSystemFont, Roboto, sans-serif';
    ctx.fillStyle = offLevel ? t.warn : t.ok;
    const tiltTxt = offLevel
      ? `${imu.pitchErrorDeg > 0 ? 'Tilt Up' : 'Tilt Down'} ${Math.abs(imu.pitchErrorDeg).toFixed(1)}°`
      : `Level ${imu.pitchDeg >= 0 ? '+' : ''}${imu.pitchDeg.toFixed(1)}°`;
    ctx.fillText(tiltTxt, tx, cy + 2);

    // Quiet hardware/link telemetry directly beneath compass (channel count, fps, 3-bar signal health)
    const py = cy + r + 7;
    ctx.font = '600 10.5px ui-monospace, SFMono-Regular, Menlo, monospace';
    ctx.fillStyle = t.inkSecondary;
    ctx.fillText(`${state.channelCount}ch · ${Math.round(state.fps)} fps`, rightX - 20, py);
    const bars = state.health.lost === 0 ? 3 : state.health.lost < 10 ? 2 : 1;
    for (let b = 0; b < 3; b++) {
      ctx.fillStyle = b < bars ? t.ok : t.inkMuted;
      const bh = 4 + b * 3;
      ctx.fillRect(rightX - 14 + b * 5, py + 11 - bh, 3, bh);
    }
  }
}
