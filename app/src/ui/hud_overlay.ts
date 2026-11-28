import { PALETTE_CATALOG, type PaletteId } from '../dsp/types.js';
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
  readonly paused: boolean;
  readonly recording: boolean;
  readonly showGrid: boolean;
  readonly paletteId: PaletteId;
  readonly colorLimit: number;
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

// Quiet-dark native marine HUD: borderless numeric readouts, restrained monochrome icons, color only for alerts.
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

    if (state.showGrid) {
      this.drawGridLabels(vp, state.rangeMaxM);
    }
    this.drawTransducerApex(vp);
    this.drawTopLeftReadout(state);
    this.drawTopRightAimAndLevel(state.imu);
    this.drawColorScaleBar(state.paletteId, state.colorLimit);
    this.drawTripAlarms(state.status);
  }

  private drawGridLabels(vp: ReturnType<typeof computeFanViewport>, rangeMaxM: number): void {
    const ctx = this.ctx;
    ctx.font = '500 11px system-ui, -apple-system, Roboto, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';

    for (const deg of [-60, -30, 0, 30, 60]) {
      const pt = polarToCanvas(vp, 1.042, deg);
      const x = Math.max(20, Math.min(this.width - 28, pt.x));
      ctx.fillStyle = '#8b929a';
      ctx.fillText(`${deg > 0 ? '+' : ''}${deg}°`, x, pt.y);
    }

    const rings = rangeMaxM <= 15 ? 3 : rangeMaxM <= 30 ? 4 : 6;
    ctx.textAlign = 'left';
    for (let i = 1; i <= rings; i++) {
      const norm = i / rings;
      const dist = (rangeMaxM * norm).toFixed(0);
      const pt = polarToCanvas(vp, norm, 60);
      const dy = i === rings ? 14 : 4;
      const lx = Math.min(this.width - 34, pt.x + 8);
      ctx.fillStyle = '#c4c9cf';
      ctx.fillText(`${dist}m`, lx, pt.y + dy);
    }
  }

  private drawTransducerApex(vp: ReturnType<typeof computeFanViewport>): void {
    const ctx = this.ctx;
    ctx.save();
    ctx.translate(vp.apexX, vp.apexY);
    ctx.fillStyle = '#1c1f24';
    ctx.strokeStyle = '#6c737c';
    ctx.lineWidth = 1.25;
    ctx.beginPath();
    ctx.roundRect(-10, -4, 20, 8, 3);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }

  private drawTopLeftReadout(state: HudRenderState): void {
    const ctx = this.ctx;
    const compact = this.width < 520 || this.height < 480;
    const tempC = state.status ? (state.status.waterTempCx100 / 100).toFixed(1) : '4.0';
    const slice = state.imu.depthSlice;
    const x = 18;
    const y = compact ? 12 : 16;

    ctx.textAlign = 'left';
    ctx.textBaseline = 'top';

    // Borderless primary range numeral (glance economy: biggest = most important)
    ctx.font = compact
      ? '600 26px system-ui, -apple-system, Roboto, sans-serif'
      : '600 32px system-ui, -apple-system, Roboto, sans-serif';
    ctx.fillStyle = '#f2f4f7';
    ctx.fillText(`${state.rangeMaxM.toFixed(0)} m`, x, y);

    // Quiet secondary telemetry line (no colored badges)
    ctx.font = '500 12px system-ui, -apple-system, Roboto, sans-serif';
    ctx.fillStyle = '#9aa1aa';
    const y2 = y + (compact ? 30 : 38);
    ctx.fillText(`${tempC}°C  ·  ${state.channelCount}ch (${state.beamwidthDeg.toFixed(2)}°)`, x, y2);

    // Plain-language beam depth window (replaces cryptic SLAB / BED HIT)
    ctx.fillStyle = '#7c848e';
    ctx.fillText(
      `Beam depth ${slice.topDepthM.toFixed(1)}–${slice.bottomDepthM.toFixed(1)} m`,
      x,
      y2 + 18,
    );

    // Only light up a status pill when recording or paused (quiet-dark: normal LIVE needs no green badge)
    if (state.recording || state.paused) {
      const y3 = y2 + 40;
      const col = state.recording ? '#dc2626' : '#d97706';
      const txt = state.recording ? 'REC' : 'PAUSED';
      ctx.fillStyle = col;
      ctx.beginPath();
      ctx.arc(x + 5, y3 + 6, 4, 0, Math.PI * 2);
      ctx.fill();
      ctx.font = '600 11px system-ui, -apple-system, Roboto, sans-serif';
      ctx.fillStyle = '#f2f4f7';
      ctx.fillText(txt, x + 14, y3);
    }
  }

  private drawTopRightAimAndLevel(imu: ImuGuidanceSnapshot): void {
    const ctx = this.ctx;
    const compact = this.width < 520 || this.height < 480;
    const r = compact ? 22 : 26;
    const cx = this.width - (compact ? 38 : 46);
    const cy = compact ? 34 : 42;

    // Minimal monochrome head-direction ring (shows compass direction the transducer is aimed)
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.22)';
    ctx.lineWidth = 1.25;
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.stroke();

    // Subtle fan direction wedge
    const hdgRad = ((imu.headingDeg - 90) * Math.PI) / 180;
    ctx.fillStyle = 'rgba(255, 255, 255, 0.16)';
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.arc(cx, cy, r - 2, hdgRad - Math.PI / 3, hdgRad + Math.PI / 3);
    ctx.closePath();
    ctx.fill();

    // North tick
    ctx.fillStyle = '#8b929a';
    ctx.font = '600 9px system-ui, -apple-system, Roboto, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('N', cx, cy - r - 7);

    // Center bubble-level bar (monochrome white when level; amber only if off-level)
    const offLevel = imu.levelState !== 'level';
    const levelCol = offLevel ? '#f59e0b' : '#d1d5db';
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate((imu.rollDeg * Math.PI) / 180);
    const pitchPx = Math.max(-10, Math.min(10, -imu.pitchDeg * 2.4));
    ctx.strokeStyle = levelCol;
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.moveTo(-10, pitchPx);
    ctx.lineTo(10, pitchPx);
    ctx.stroke();
    ctx.restore();

    // Borderless plain-language direction & tilt line right below (zero neon boxes!)
    ctx.textAlign = 'right';
    ctx.textBaseline = 'top';
    ctx.font = '600 12px system-ui, -apple-system, Roboto, sans-serif';
    ctx.fillStyle = '#e5e7eb';
    const rx = this.width - 18;
    const ty = cy + r + 8;
    ctx.fillText(`${Math.round(imu.headingDeg)}° ${cardinalOf(imu.headingDeg)}`, rx, ty);

    ctx.font = '500 11px system-ui, -apple-system, Roboto, sans-serif';
    ctx.fillStyle = offLevel ? '#f59e0b' : '#8b929a';
    const tiltTxt = offLevel
      ? `${imu.pitchErrorDeg > 0 ? 'Tilt ↑' : 'Tilt ↓'} ${Math.abs(imu.pitchErrorDeg).toFixed(1)}°`
      : `Level ${imu.pitchDeg >= 0 ? '+' : ''}${imu.pitchDeg.toFixed(1)}°`;
    ctx.fillText(tiltTxt, rx, ty + 16);
  }

  private drawColorScaleBar(paletteId: PaletteId, colorLimit: number): void {
    if (this.width < 520) return;
    const ctx = this.ctx;
    const meta = PALETTE_CATALOG.find((p) => p.id === paletteId) ?? PALETTE_CATALOG[0];
    const barW = 6;
    const barH = Math.min(180, this.height * 0.30);
    const x = this.width - 20;
    const y = Math.round((this.height - barH) * 0.54);

    const grad = ctx.createLinearGradient(0, y + barH, 0, y);
    meta.stops.forEach((col, i) => grad.addColorStop(i / (meta.stops.length - 1), col));
    ctx.fillStyle = grad;
    ctx.fillRect(x, y, barW, barH);

    const limY = y + barH * (1 - Math.max(0, Math.min(0.9, colorLimit)));
    ctx.fillStyle = '#e5e7eb';
    ctx.fillRect(x - 2, limY - 1, barW + 4, 1.5);
  }

  private drawTripAlarms(status: StatusPayload | null): void {
    if (!status) return;
    const alarms = decodeTripFlags(status.tripFlags);
    const rh = status.housingEnv?.humidityPct ?? 0;
    if (rh >= 65 && !(status.tripFlags & TripFlagBit.LEAK_HUMIDITY)) {
      alarms.push(`Housing humidity ${rh.toFixed(0)}%`);
    }
    if (alarms.length === 0) return;
    const ctx = this.ctx;
    const bw = Math.min(this.width - 32, 360);
    const critical = status.tripFlags !== 0 || rh >= 80;
    ctx.fillStyle = critical ? '#b91c1c' : '#b45309';
    ctx.beginPath();
    ctx.roundRect(this.width * 0.5 - bw / 2, 14, bw, 32, 6);
    ctx.fill();
    ctx.font = '600 12px system-ui, -apple-system, Roboto, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = '#ffffff';
    ctx.fillText(alarms.join(' · '), this.width * 0.5, 30);
  }
}
