import { type ProcessedFanFrame } from './types.js';

export type TargetKind = 'fish' | 'debris' | 'bubbles' | 'structure';

export interface TargetClassifierConfig {
  readonly currentMps: number;          // Bulk downstream river current (+X direction, e.g. 0.85 m/s Neris)
  readonly rangeStartM: number;
  readonly rangeMaxM: number;
  readonly minIntensity: number;        // Threshold in 0..255 processed intensity
}

export interface ClassifiedTarget {
  readonly id: number;
  readonly kind: TargetKind;
  readonly label: string;               // Probabilistic hint (TRK-3: never a hard "certain" label)
  readonly confidence: number;          // 0..1
  readonly rangeM: number;
  readonly angleDeg: number;
  readonly speedMps: number;
  readonly estLengthCm: number;
  readonly scintillation: number;
}

interface Detection {
  xM: number;
  zM: number;
  rangeM: number;
  angleDeg: number;
  peakIntensity: number;
  areaPx: number;
  spanM: number;
}

interface InternalTrack {
  id: number;
  xM: number;
  zM: number;
  vxMps: number;
  vzMps: number;
  rangeM: number;
  angleDeg: number;
  lastTsSec: number;
  hits: number;
  misses: number;
  peaks: number[];
  spanM: number;
  areaPx: number;
}

// Multi-frame probabilistic classifier separating Fish vs Drifting Debris vs Air Bubbles vs Rocks (TRK-1/2/3).
export class TargetClassifier {
  private tracks: InternalTrack[] = [];
  private nextId = 1;

  reset(): void {
    this.tracks = [];
    this.nextId = 1;
  }

  update(
    frame: ProcessedFanFrame,
    timestampUs: bigint,
    cfg: TargetClassifierConfig,
  ): ClassifiedTarget[] {
    const tsSec = Number(timestampUs) * 1e-6;
    const detections = this.extractDetections(frame, cfg);
    const usedDet = new Set<number>();

    // Nearest-neighbor track association (max gate 1.35 m between consecutive pings)
    for (const tr of this.tracks) {
      const dt = Math.max(0.04, Math.min(2.0, tsSec - tr.lastTsSec));
      const predX = tr.xM + tr.vxMps * dt;
      const predZ = tr.zM + tr.vzMps * dt;
      let bestIdx = -1;
      let bestDist = 1.35;
      for (let i = 0; i < detections.length; i++) {
        if (usedDet.has(i)) continue;
        const d = Math.hypot(detections[i].xM - predX, detections[i].zM - predZ);
        if (d < bestDist) {
          bestDist = d;
          bestIdx = i;
        }
      }
      if (bestIdx >= 0) {
        const det = detections[bestIdx];
        usedDet.add(bestIdx);
        const instVx = (det.xM - tr.xM) / dt;
        const instVz = (det.zM - tr.zM) / dt;
        const alpha = tr.hits < 3 ? 0.55 : 0.35;
        tr.vxMps = tr.vxMps * (1 - alpha) + instVx * alpha;
        tr.vzMps = tr.vzMps * (1 - alpha) + instVz * alpha;
        tr.xM = det.xM;
        tr.zM = det.zM;
        tr.rangeM = det.rangeM;
        tr.angleDeg = det.angleDeg;
        tr.lastTsSec = tsSec;
        tr.hits += 1;
        tr.misses = 0;
        tr.spanM = tr.spanM * 0.7 + det.spanM * 0.3;
        tr.areaPx = tr.areaPx * 0.7 + det.areaPx * 0.3;
        tr.peaks.push(det.peakIntensity);
        if (tr.peaks.length > 8) tr.peaks.shift();
      } else {
        tr.misses += 1;
      }
    }

    this.tracks = this.tracks.filter((t) => t.misses <= 2);

    for (let i = 0; i < detections.length; i++) {
      if (usedDet.has(i) || this.tracks.length >= 24) continue;
      const d = detections[i];
      this.tracks.push({
        id: this.nextId++,
        xM: d.xM,
        zM: d.zM,
        vxMps: 0,
        vzMps: 0,
        rangeM: d.rangeM,
        angleDeg: d.angleDeg,
        lastTsSec: tsSec,
        hits: 1,
        misses: 0,
        peaks: [d.peakIntensity],
        spanM: d.spanM,
        areaPx: d.areaPx,
      });
    }

    return this.tracks
      .filter((t) => t.hits >= 2 && t.misses === 0)
      .map((t) => this.classifyTrack(t, cfg.currentMps))
      .slice(0, 12);
  }

  private classifyTrack(tr: InternalTrack, currentMps: number): ClassifiedTarget {
    const speed = Math.hypot(tr.vxMps, tr.vzMps);
    const meanPk = tr.peaks.reduce((a, b) => a + b, 0) / Math.max(1, tr.peaks.length);
    const variance =
      tr.peaks.reduce((a, b) => a + (b - meanPk) * (b - meanPk), 0) / Math.max(1, tr.peaks.length);
    const scint = Math.sqrt(variance) / Math.max(1, meanPk);
    // Residual velocity relative to passive downstream river current (+X = currentMps, Z = 0)
    const driftResid = Math.hypot(tr.vxMps - currentMps, tr.vzMps);
    const estLengthCm = Math.round(Math.max(18, Math.min(115, tr.spanM * 95)));

    // 1. Stationary rock / boulder / sunken tree
    if (speed < 0.14 && scint < 0.22) {
      return {
        id: tr.id,
        kind: 'structure',
        label: tr.areaPx > 28 ? 'TREE / ROCK' : 'ROCK',
        confidence: 0.88,
        rangeM: tr.rangeM,
        angleDeg: tr.angleDeg,
        speedMps: speed,
        estLengthCm,
        scintillation: scint,
      };
    }

    // 2. Scintillating / turbulent air-bubble plume drifting with flow
    if (scint >= 0.20 && driftResid < Math.max(0.55, currentMps * 0.7)) {
      return {
        id: tr.id,
        kind: 'bubbles',
        label: 'BUBBLES?',
        confidence: 0.72,
        rangeM: tr.rangeM,
        angleDeg: tr.angleDeg,
        speedMps: speed,
        estLengthCm,
        scintillation: scint,
      };
    }

    // 3. Passive floating debris drifting strictly at river current vector
    if (currentMps >= 0.25 && driftResid < 0.30 && tr.vxMps > 0.2 && meanPk < 225) {
      return {
        id: tr.id,
        kind: 'debris',
        label: 'DEBRIS?',
        confidence: 0.74,
        rangeM: tr.rangeM,
        angleDeg: tr.angleDeg,
        speedMps: speed,
        estLengthCm,
        scintillation: scint,
      };
    }

    // 4. Active swimming / holding fish (deviates from passive drift or strong compact swim-bladder echo)
    return {
      id: tr.id,
      kind: 'fish',
      label: `FISH? ~${estLengthCm}cm`,
      confidence: Math.min(0.89, 0.58 + Math.min(0.3, driftResid * 0.35)),
      rangeM: tr.rangeM,
      angleDeg: tr.angleDeg,
      speedMps: speed,
      estLengthCm,
      scintillation: scint,
    };
  }

  private extractDetections(frame: ProcessedFanFrame, cfg: TargetClassifierConfig): Detection[] {
    const { beamCount, rangeBins, intensity } = frame;
    const visited = new Uint8Array(beamCount * rangeBins);
    const out: Detection[] = [];
    const rSpan = Math.max(1.0, cfg.rangeMaxM - cfg.rangeStartM);

    // Coarse stride scan for local bright peaks, then small flood-fill to group each target
    for (let b = 1; b < beamCount - 1; b++) {
      for (let r = 2; r < rangeBins - 2; r++) {
        const idx = b * rangeBins + r;
        if (visited[idx] || intensity[idx] < cfg.minIntensity) continue;
        const queue = [idx];
        visited[idx] = 1;
        let peak = 0;
        let sumW = 0;
        let sumB = 0;
        let sumR = 0;
        let minB = b;
        let maxB = b;
        let minR = r;
        let maxR = r;
        let area = 0;

        while (queue.length > 0 && area < 180) {
          const cur = queue.pop()!;
          const cb = Math.floor(cur / rangeBins);
          const cr = cur % rangeBins;
          const val = intensity[cur];
          area += 1;
          if (val > peak) peak = val;
          sumW += val;
          sumB += cb * val;
          sumR += cr * val;
          if (cb < minB) minB = cb;
          if (cb > maxB) maxB = cb;
          if (cr < minR) minR = cr;
          if (cr > maxR) maxR = cr;

          for (const [db, dr] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) {
            const nb = cb + db;
            const nr = cr + dr;
            if (nb < 0 || nb >= beamCount || nr < 0 || nr >= rangeBins) continue;
            const nIdx = nb * rangeBins + nr;
            if (!visited[nIdx] && intensity[nIdx] >= cfg.minIntensity * 0.72) {
              visited[nIdx] = 1;
              queue.push(nIdx);
            }
          }
        }

        if (area < 2 || peak < cfg.minIntensity) continue;
        const meanB = sumB / sumW;
        const meanR = sumR / sumW;
        const rangeM = cfg.rangeStartM + (meanR / Math.max(1, rangeBins - 1)) * rSpan;
        const angleDeg = -60 + (meanB / Math.max(1, beamCount - 1)) * 120;
        const rad = (angleDeg * Math.PI) / 180;
        const drM = ((maxR - minR + 1) / Math.max(1, rangeBins - 1)) * rSpan;
        const dAngRad = ((maxB - minB + 1) / Math.max(1, beamCount - 1)) * ((120 * Math.PI) / 180);
        const spanM = Math.hypot(drM, rangeM * dAngRad);
        out.push({
          xM: rangeM * Math.sin(rad),
          zM: rangeM * Math.cos(rad),
          rangeM,
          angleDeg,
          peakIntensity: peak,
          areaPx: area,
          spanM,
        });
      }
    }
    return out.sort((a, b) => b.peakIntensity - a.peakIntensity).slice(0, 16);
  }
}
