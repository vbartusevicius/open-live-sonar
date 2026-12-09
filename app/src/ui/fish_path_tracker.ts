import { type TargetDepthTelemetry } from '../protocol/types.js';

export interface FishPathPoint {
  readonly rangeM: number;
  readonly bearingDeg: number;
  readonly depthM: number;
  readonly sizeCm: number;
  readonly tsMs: number;
}

export interface FishPathTrack {
  readonly id: number;
  readonly points: readonly FishPathPoint[];
  readonly latest: FishPathPoint;
  readonly verticalTrendMps: number; // Negative = rising toward surface, positive = diving toward bed
}

interface MutableTrack {
  id: number;
  xM: number;
  zM: number;
  points: FishPathPoint[];
  misses: number;
}

const MAX_HISTORY = 28;
const MAX_GATE_M = 1.6;

function polarToXz(rangeM: number, bearingDeg: number): [number, number] {
  const rad = (bearingDeg * Math.PI) / 180;
  return [rangeM * Math.sin(rad), rangeM * Math.cos(rad)];
}

// Multi-frame nearest-neighbor fish path tracker preserving per-point depth for depth-colored swim trails (TRK-2).
export class FishPathTracker {
  private tracks: MutableTrack[] = [];
  private nextId = 1;

  reset(): void {
    this.tracks = [];
    this.nextId = 1;
  }

  get activeTracks(): readonly FishPathTrack[] {
    return this.tracks
      .filter((t) => t.points.length >= 1)
      .map((t) => {
        const latest = t.points[t.points.length - 1];
        const prev = t.points[Math.max(0, t.points.length - 4)];
        const dtSec = Math.max(0.05, (latest.tsMs - prev.tsMs) / 1000);
        const verticalTrendMps = (latest.depthM - prev.depthM) / dtSec;
        return {
          id: t.id,
          points: t.points,
          latest,
          verticalTrendMps,
        };
      });
  }

  update(targets: readonly TargetDepthTelemetry[], tsMs: number): readonly FishPathTrack[] {
    const used = new Set<number>();

    for (const tr of this.tracks) {
      let bestIdx = -1;
      let bestDist = MAX_GATE_M;
      for (let i = 0; i < targets.length; i++) {
        if (used.has(i)) continue;
        const [x, z] = polarToXz(targets[i].rangeM, targets[i].bearingDeg);
        const dist = Math.hypot(x - tr.xM, z - tr.zM);
        if (dist < bestDist) {
          bestDist = dist;
          bestIdx = i;
        }
      }
      if (bestIdx >= 0) {
        used.add(bestIdx);
        const tgt = targets[bestIdx];
        const [x, z] = polarToXz(tgt.rangeM, tgt.bearingDeg);
        tr.xM = x;
        tr.zM = z;
        tr.misses = 0;
        tr.points.push({
          rangeM: tgt.rangeM,
          bearingDeg: tgt.bearingDeg,
          depthM: tgt.depthM,
          sizeCm: tgt.sizeCm,
          tsMs,
        });
        if (tr.points.length > MAX_HISTORY) tr.points.shift();
      } else {
        tr.misses += 1;
      }
    }

    this.tracks = this.tracks.filter((t) => t.misses <= 3);

    for (let i = 0; i < targets.length; i++) {
      if (used.has(i) || this.tracks.length >= 16) continue;
      const tgt = targets[i];
      const [x, z] = polarToXz(tgt.rangeM, tgt.bearingDeg);
      this.tracks.push({
        id: this.nextId++,
        xM: x,
        zM: z,
        misses: 0,
        points: [
          {
            rangeM: tgt.rangeM,
            bearingDeg: tgt.bearingDeg,
            depthM: tgt.depthM,
            sizeCm: tgt.sizeCm,
            tsMs,
          },
        ],
      });
    }

    return this.activeTracks;
  }
}
