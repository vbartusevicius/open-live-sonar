import {
  type BinaryFrameListener,
  type ISonarTransport,
  type StateChangeListener,
  type TransportState,
} from './interfaces.js';

// Length-prefixed binary FLS1 capture format (u32 LE frame length + raw FLS1 frame) for lossless replay (DAT-1/3).
export class ReplayRecorder {
  private chunks: Uint8Array[] = [];
  private _recording = false;
  private totalBytes = 0;

  get isRecording(): boolean {
    return this._recording;
  }

  get frameCount(): number {
    return this.chunks.length;
  }

  start(): void {
    this.chunks = [];
    this.totalBytes = 0;
    this._recording = true;
  }

  stop(): void {
    this._recording = false;
  }

  record(rawFrame: Uint8Array): void {
    if (!this._recording) return;
    const copy = new Uint8Array(rawFrame.byteLength);
    copy.set(rawFrame);
    this.chunks.push(copy);
    this.totalBytes += 4 + copy.byteLength;
  }

  exportCapture(): Uint8Array {
    const out = new Uint8Array(this.totalBytes);
    const dv = new DataView(out.buffer);
    let offset = 0;
    for (const frame of this.chunks) {
      dv.setUint32(offset, frame.byteLength, true);
      offset += 4;
      out.set(frame, offset);
      offset += frame.byteLength;
    }
    return out;
  }

  static parseCapture(blob: Uint8Array): Uint8Array[] {
    const frames: Uint8Array[] = [];
    const dv = new DataView(blob.buffer, blob.byteOffset, blob.byteLength);
    let offset = 0;
    while (offset + 4 <= blob.byteLength) {
      const len = dv.getUint32(offset, true);
      offset += 4;
      if (offset + len > blob.byteLength) {
        break;
      }
      frames.push(blob.slice(offset, offset + len));
      offset += len;
    }
    return frames;
  }
}

// Deterministic offline ReplayTransport for bit-exact DAT-3 verification and desktop replay.
export class ReplayTransport implements ISonarTransport {
  private readonly frameListeners = new Set<BinaryFrameListener>();
  private readonly stateListeners = new Set<StateChangeListener>();
  private _state: TransportState = 'disconnected';
  private frames: Uint8Array[] = [];

  get state(): TransportState {
    return this._state;
  }

  loadFrames(frames: readonly Uint8Array[]): void {
    this.frames = frames.map((f) => new Uint8Array(f));
  }

  loadCapture(blob: Uint8Array): void {
    this.frames = ReplayRecorder.parseCapture(blob);
  }

  connect(): void {
    this.setState('replaying', `${this.frames.length} FLS1 frames`);
  }

  disconnect(): void {
    this.setState('disconnected');
  }

  sendBinary(_frame: Uint8Array): void {
    // Replay mode is read-only
  }

  replayAll(): number {
    this.setState('replaying');
    for (const frame of this.frames) {
      for (const listener of this.frameListeners) {
        listener(frame);
      }
    }
    return this.frames.length;
  }

  onFrame(listener: BinaryFrameListener): () => void {
    this.frameListeners.add(listener);
    return () => this.frameListeners.delete(listener);
  }

  onStateChange(listener: StateChangeListener): () => void {
    this.stateListeners.add(listener);
    return () => this.stateListeners.delete(listener);
  }

  private setState(next: TransportState, detail?: string): void {
    this._state = next;
    for (const listener of this.stateListeners) {
      listener(next, detail);
    }
  }
}
