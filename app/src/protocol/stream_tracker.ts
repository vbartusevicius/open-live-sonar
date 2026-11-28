import { Fls1Codec } from './codecs.js';
import { Fls1Error, type Fls1Frame } from './types.js';

export interface StreamHealth {
  received: number;
  lost: number;
  reordered: number;
  duplicates: number;
  malformed: number;
}

// Loss-tolerant FLS1 sequence tracker matching tools/protocol/fls1.py StreamTracker.
export class StreamTracker {
  private readonly codec: Fls1Codec;
  private lastSeq: number | null = null;
  private readonly stats: StreamHealth = {
    received: 0,
    lost: 0,
    reordered: 0,
    duplicates: 0,
    malformed: 0,
  };

  constructor(codec?: Fls1Codec) {
    this.codec = codec ?? new Fls1Codec();
  }

  get health(): Readonly<StreamHealth> {
    return { ...this.stats };
  }

  reset(): void {
    this.lastSeq = null;
    this.stats.received = 0;
    this.stats.lost = 0;
    this.stats.reordered = 0;
    this.stats.duplicates = 0;
    this.stats.malformed = 0;
  }

  ingest(raw: Uint8Array): Fls1Frame | null {
    let frame: Fls1Frame;
    try {
      frame = this.codec.decodeFrame(raw);
    } catch (err) {
      if (err instanceof Fls1Error) {
        this.stats.malformed += 1;
        return null;
      }
      throw err;
    }

    const seq = frame.header.sequence >>> 0;
    if (this.lastSeq === null) {
      this.lastSeq = seq;
      this.stats.received += 1;
      return frame;
    }

    const delta = (seq - this.lastSeq) >>> 0;
    if (delta === 0) {
      this.stats.duplicates += 1;
      return null;
    }
    if (delta >= 0x80000000) {
      this.stats.reordered += 1;
      return null;
    }
    if (delta > 1) {
      this.stats.lost += delta - 1;
    }
    this.lastSeq = seq;
    this.stats.received += 1;
    return frame;
  }
}
