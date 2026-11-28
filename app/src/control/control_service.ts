import { Fls1Codec } from '../protocol/codecs.js';
import { type ControlPayload, MessageType, WaveformMode } from '../protocol/types.js';

export const TX_VPP_MIN = 50;
export const TX_VPP_MAX = 200;
export const RANGE_M_MIN = 2.0;
export const RANGE_M_MAX = 60.0;

export interface SonarControlState {
  rangeM: number;
  txVpp: number;
  waveformMode: WaveformMode;
  rawIqEnable: boolean;
}

export interface IControlSink {
  sendBinary(frame: Uint8Array): void;
}

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

export class ControlService {
  private readonly codec: Fls1Codec;
  private readonly sink: IControlSink;
  private sequence = 1;
  private settingsId = 1;
  private state: SonarControlState = {
    rangeM: 20.0,
    txVpp: 100,
    waveformMode: WaveformMode.LFM_CHIRP,
    rawIqEnable: false,
  };

  constructor(sink: IControlSink, codec?: Fls1Codec) {
    this.sink = sink;
    this.codec = codec ?? new Fls1Codec();
  }

  get current(): Readonly<SonarControlState> {
    return { ...this.state };
  }

  get lastSettingsId(): number {
    return this.settingsId;
  }

  apply(patch: Partial<SonarControlState>, rearmHv = false): ControlPayload {
    const nextRange = clamp(patch.rangeM ?? this.state.rangeM, RANGE_M_MIN, RANGE_M_MAX);
    const nextVpp = Math.round(clamp(patch.txVpp ?? this.state.txVpp, TX_VPP_MIN, TX_VPP_MAX));
    this.state = {
      rangeM: Math.round(nextRange * 10) / 10,
      txVpp: nextVpp,
      waveformMode: patch.waveformMode ?? this.state.waveformMode,
      rawIqEnable: patch.rawIqEnable ?? this.state.rawIqEnable,
    };
    this.settingsId += 1;

    const payload: ControlPayload = {
      settingsId: this.settingsId,
      rangeMx10: Math.round(this.state.rangeM * 10),
      txVpp: this.state.txVpp,
      waveformMode: this.state.waveformMode,
      rawIqEnable: this.state.rawIqEnable ? 1 : 0,
      rearmHv: rearmHv ? 1 : 0,
    };

    const tsUs = BigInt(Date.now()) * 1000n;
    const frame = this.codec.encodeMessage(MessageType.CONTROL, this.sequence++, tsUs, payload);
    this.sink.sendBinary(frame);
    return payload;
  }

  rearmHv(): ControlPayload {
    return this.apply({}, true);
  }
}
