import { type AppController } from '../app_controller.js';
import { type Fls1Codec } from '../protocol/codecs.js';
import {
  type BeamFramePayload,
  MessageType,
  type StatusPayload,
  type TargetDepthTelemetry,
} from '../protocol/types.js';
import { type SonarOrientationMode } from './imu_guidance.js';

function addBlob(
  mags: Uint16Array,
  b: number,
  bins: number,
  tb: number,
  tr: number,
  sigB: number,
  sigR: number,
  amp: number,
): void {
  const db = (b - tb) / sigB;
  if (Math.abs(db) > 3.5) return;
  const r0 = Math.max(0, Math.floor(tr - sigR * 3.5));
  const r1 = Math.min(bins - 1, Math.ceil(tr + sigR * 3.5));
  const db2 = db * db;
  for (let r = r0; r <= r1; r++) {
    const dr = (r - tr) / sigR;
    const v = amp * Math.exp(-0.5 * (db2 + dr * dr));
    mags[r] = Math.min(65535, mags[r] + Math.round(v));
  }
}

// Mode-aware synthetic FLS1 emulator so Perspective, Forward, and Down each show physically realistic scenes.
export function emitSyntheticDemoPing(
  controller: AppController,
  codec: Fls1Codec,
  channels: 32 | 128,
  mode: SonarOrientationMode,
  pingIndex: number,
  seqStart: number,
): number {
  const beams = 121;
  const bins = 180;
  const rangeM = Math.max(5, controller.control.current.rangeM);
  const tsUs = BigInt(Date.now()) * 1000n + BigInt(pingIndex);
  const mask = channels === 128 ? 0x0f : 0x01;
  const angBlur = channels === 128 ? 1.25 : 3.6;
  const gainScale = channels === 128 ? 1.0 : 0.28;
  const t = pingIndex * 0.09;
  let seq = seqStart;

  const waterDepthM = mode === 'perspective' ? Number((1.7 + 0.15 * Math.sin(t * 0.35)).toFixed(2)) : 6.2;
  const targets: TargetDepthTelemetry[] = [];
  const blobs: Array<{ b: number; r: number; sb: number; sr: number; amp: number }> = [];

  const degToBeam = (deg: number) => ((deg + 60) / 120) * (beams - 1);
  const mToBin = (m: number) => (m / rangeM) * (bins - 1);

  if (mode === 'perspective') {
    const fishSpecs = [
      { rangeM: rangeM * (0.56 + 0.05 * Math.cos(t * 0.5)), deg: -8 + 8 * Math.sin(t * 0.55), depthM: 0.90, sizeCm: 80, amp: 14500 },
      { rangeM: rangeM * (0.68 + 0.04 * Math.sin(t * 0.65)), deg: 22 + 7 * Math.cos(t * 0.6), depthM: 0.25, sizeCm: 56, amp: 7600 },
      { rangeM: rangeM * (0.44 + 0.03 * Math.sin(t * 0.4)), deg: 28 + 5 * Math.cos(t * 0.35), depthM: 1.55, sizeCm: 48, amp: 5400 },
      { rangeM: rangeM * (0.34 + 0.03 * Math.cos(t * 0.7)), deg: -26 + 5 * Math.sin(t * 0.5), depthM: 0.55, sizeCm: 34, amp: 2900 },
      { rangeM: rangeM * 0.52, deg: 7 + 4 * Math.sin(t * 0.8), depthM: 0.35, sizeCm: 18, amp: 1150 },
    ];
    for (const f of fishSpecs) {
      targets.push({ rangeM: f.rangeM, bearingDeg: f.deg, depthM: f.depthM, sizeCm: f.sizeCm });
      blobs.push({ b: degToBeam(f.deg), r: mToBin(f.rangeM), sb: angBlur * (1 + f.sizeCm / 90), sr: 2.2, amp: f.amp * gainScale });
    }
    const lureM = rangeM * (0.72 - ((t * 0.08) % 0.55));
    blobs.push({ b: degToBeam(2), r: mToBin(lureM), sb: angBlur * 0.85, sr: 1.4, amp: 2600 * gainScale });
  } else if (mode === 'forward') {
    // Forward vertical slice: beam +60 deg = flat water surface rightward, -30 deg = straight down beneath transducer.
    const bedDepth = Math.min(rangeM * 0.62, waterDepthM);
    const toForwardPolar = (fwdX: number, depthZ: number) => {
      const rM = Math.hypot(fwdX, depthZ);
      const rawDeg = (Math.atan2(fwdX, depthZ) * 180) / Math.PI; // 90=surface, 0=straight down
      return { rM, bearingDeg: rawDeg - 30 };
    };
    const fFish = [
      { x: rangeM * (0.52 + 0.05 * Math.sin(t * 0.5)), z: bedDepth * 0.48, sizeCm: 78, amp: 14000 },
      { x: rangeM * (0.68 + 0.04 * Math.cos(t * 0.6)), z: bedDepth * 0.22, sizeCm: 52, amp: 6800 },
      { x: rangeM * (0.34 + 0.03 * Math.sin(t * 0.45)), z: bedDepth * 0.82, sizeCm: 44, amp: 4600 },
      { x: rangeM * 0.42, z: bedDepth * 0.32, sizeCm: 20, amp: 1100 },
    ];
    for (const f of fFish) {
      const p = toForwardPolar(f.x, f.z);
      if (p.rM < rangeM * 0.96 && Math.abs(p.bearingDeg) < 58) {
        targets.push({ rangeM: p.rM, bearingDeg: p.bearingDeg, depthM: f.z, sizeCm: f.sizeCm });
        blobs.push({ b: degToBeam(p.bearingDeg), r: mToBin(p.rM), sb: angBlur * 1.4, sr: 2.3, amp: f.amp * gainScale });
      }
    }
    // Cast & sinking retrieve lure arcing toward the transducer
    const phase = (t * 0.14) % 1.0;
    const lureX = rangeM * (0.76 - phase * 0.62);
    const lureZ = bedDepth * (0.12 + 0.55 * Math.sin(phase * Math.PI));
    const lp = toForwardPolar(lureX, lureZ);
    if (lp.rM < rangeM * 0.95 && Math.abs(lp.bearingDeg) < 58) {
      blobs.push({ b: degToBeam(lp.bearingDeg), r: mToBin(lp.rM), sb: angBlur * 0.9, sr: 1.5, amp: 3200 * gainScale });
    }
  } else {
    // Down vertical cone: 0 deg = straight down beneath boat/ice hole, flat bottom across lower depths.
    const bedDepth = Math.min(rangeM * 0.72, waterDepthM);
    const jigZ = bedDepth * (0.48 + 0.14 * Math.sin(t * 2.1));
    blobs.push({ b: degToBeam(0), r: mToBin(jigZ), sb: angBlur * 0.9, sr: 1.6, amp: 3800 * gainScale });
    targets.push({ rangeM: jigZ, bearingDeg: 0, depthM: jigZ, sizeCm: 36 });

    const dFish = [
      { deg: -14 + 6 * Math.sin(t * 0.5), z: bedDepth * (0.72 - 0.10 * Math.sin(t * 0.7)), sizeCm: 76, amp: 13800 },
      { deg: 18 + 5 * Math.cos(t * 0.45), z: bedDepth * 0.42, sizeCm: 50, amp: 6400 },
      { deg: -28 + 4 * Math.sin(t * 0.6), z: bedDepth * 0.28, sizeCm: 20, amp: 1150 },
    ];
    for (const f of dFish) {
      const rM = f.z / Math.max(0.45, Math.cos((f.deg * Math.PI) / 180));
      if (rM < rangeM * 0.96) {
        targets.push({ rangeM: rM, bearingDeg: f.deg, depthM: f.z, sizeCm: f.sizeCm });
        blobs.push({ b: degToBeam(f.deg), r: mToBin(rM), sb: angBlur * 1.4, sr: 2.2, amp: f.amp * gainScale });
      }
    }
  }

  for (let b = 0; b < beams; b++) {
    const mags = new Uint16Array(bins);
    const bearingDeg = -60 + (b / (beams - 1)) * 120;

    for (let r = 0; r < bins; r++) {
      let v = (46 + ((b * 37 + r * 19 + pingIndex * 11) % 30)) * gainScale;
      if (mode === 'perspective') {
        const treeDist = Math.abs((b - beams * 0.30) * 1.1 - (r - bins * 0.50) * 0.45);
        if (r > bins * 0.36 && r < bins * 0.66) {
          v += 2200 * gainScale * Math.exp(-(treeDist * treeDist) / (angBlur * angBlur * 1.4));
        }
        const shelfR = bins * (0.82 + 0.04 * Math.sin(b * 0.14));
        v += 520 * gainScale * Math.exp(-((r - shelfR) ** 2) / 5.0);
      } else if (mode === 'forward') {
        const rawRad = ((bearingDeg + 30) * Math.PI) / 180;
        const rM = (r / (bins - 1)) * rangeM;
        const fwdX = rM * Math.sin(rawRad);
        const depthZ = rM * Math.cos(rawRad);
        const bedZ = Math.min(rangeM * 0.62, waterDepthM) + 0.35 * Math.sin(fwdX * 0.45);
        if (depthZ > 0.2) {
          v += 4200 * gainScale * Math.exp(-(((depthZ - bedZ) / 0.24) ** 2));
          if (Math.abs(fwdX - rangeM * 0.42) < 0.55 && depthZ > bedZ - 1.5 && depthZ < bedZ) {
            v += 2600 * gainScale;
          }
        }
      } else {
        const rad = (bearingDeg * Math.PI) / 180;
        const rM = (r / (bins - 1)) * rangeM;
        const depthZ = rM * Math.cos(rad);
        const bedZ = Math.min(rangeM * 0.72, waterDepthM) + 0.25 * Math.sin(bearingDeg * 0.12);
        v += 4500 * gainScale * Math.exp(-(((depthZ - bedZ) / 0.24) ** 2));
      }
      mags[r] = Math.min(65535, Math.round(v));
    }
    for (const bl of blobs) {
      addBlob(mags, b, bins, bl.b, bl.r, bl.sb, bl.sr, bl.amp);
    }

    const pl: BeamFramePayload = {
      settingsId: controller.control.lastSettingsId,
      calibrationId: 1,
      activeSlotsMask: mask,
      channelCount: channels,
      beamIndex: b,
      rangeBinStart: 0,
      magnitudes: mags,
    };
    controller.ingestRawFrame(codec.encodeMessage(MessageType.BEAM_FRAME, seq++, tsUs, pl));
  }

  const imuByMode =
    mode === 'down'
      ? { pitchDeg: -85.0, rollDeg: 90.0, headingDeg: (52.0 + t * 1.4) % 360 }
      : mode === 'forward'
        ? { pitchDeg: -4.0, rollDeg: 89.0, headingDeg: (52.0 + t * 1.4) % 360 }
        : { pitchDeg: 0.15 * Math.sin(t * 0.8), rollDeg: 0.1 * Math.cos(t * 0.5), headingDeg: (52.0 + t * 1.4) % 360 };

  const status: StatusPayload = {
    activeSlotsMask: mask,
    channelCount: channels,
    txVpp: controller.control.current.txVpp,
    waterTempCx100: 400,
    hvPosVx10: controller.control.current.txVpp * 5,
    hvNegVx10: controller.control.current.txVpp * 5,
    submersionKhz: 85,
    tripFlags: 0,
    imu: imuByMode,
    housingEnv: { humidityPct: 33.4, internalTempC: 21.8 },
    depth: { waterDepthM, headDepthM: 0.75 },
    targets,
  };
  controller.ingestRawFrame(codec.encodeMessage(MessageType.STATUS, seq++, tsUs, status));
  return seq;
}
