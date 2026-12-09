import { crc32 } from './crc32.js';
import {
  ApodizationWindow,
  type BeamFramePayload,
  type ControlPayload,
  type DecodedPayload,
  FLS1_HEADER_SIZE,
  FLS1_MAGIC,
  FLS1_MAX_PAYLOAD_BYTES,
  FLS1_PROTOCOL_VERSION,
  FLS1_TRAILER_SIZE,
  FLS1_VERSION_MAJOR,
  Fls1Error,
  type Fls1Frame,
  type Fls1Header,
  MessageType,
  type OtaCommandPayload,
  OtaOpcode,
  type StatusPayload,
  W25Q64_PAGE_SIZE,
  WaveformMode,
} from './types.js';

export interface IPayloadCodec<T = unknown> {
  readonly msgType: MessageType;
  encode(payload: T): Uint8Array;
  decode(raw: Uint8Array): T;
}

const VALID_MSG_TYPES = new Set<number>(
  Object.values(MessageType).filter((v): v is number => typeof v === 'number'),
);

const VALID_OTA_OPCODES = new Set<number>(
  Object.values(OtaOpcode).filter((v): v is number => typeof v === 'number'),
);

export class BeamFrameCodec implements IPayloadCodec<BeamFramePayload> {
  static readonly META_SIZE = 14;
  readonly msgType = MessageType.BEAM_FRAME;

  encode(p: BeamFramePayload): Uint8Array {
    const out = new Uint8Array(BeamFrameCodec.META_SIZE + p.magnitudes.length * 2);
    const dv = new DataView(out.buffer, out.byteOffset, out.byteLength);
    dv.setUint32(0, p.settingsId >>> 0, true);
    dv.setUint32(4, p.calibrationId >>> 0, true);
    dv.setUint8(8, p.activeSlotsMask & 0xff);
    dv.setUint8(9, p.channelCount & 0xff);
    dv.setUint16(10, p.beamIndex & 0xffff, true);
    dv.setUint16(12, p.rangeBinStart & 0xffff, true);
    for (let i = 0; i < p.magnitudes.length; i++) {
      dv.setUint16(14 + i * 2, p.magnitudes[i] & 0xffff, true);
    }
    return out;
  }

  decode(raw: Uint8Array): BeamFramePayload {
    if (raw.byteLength < BeamFrameCodec.META_SIZE) {
      throw new Fls1Error('BEAM_FRAME payload truncated');
    }
    const dv = new DataView(raw.buffer, raw.byteOffset, raw.byteLength);
    const count = Math.floor((raw.byteLength - BeamFrameCodec.META_SIZE) / 2);
    const magnitudes = new Uint16Array(count);
    for (let i = 0; i < count; i++) {
      magnitudes[i] = dv.getUint16(14 + i * 2, true);
    }
    return {
      settingsId: dv.getUint32(0, true),
      calibrationId: dv.getUint32(4, true),
      activeSlotsMask: dv.getUint8(8),
      channelCount: dv.getUint8(9),
      beamIndex: dv.getUint16(10, true),
      rangeBinStart: dv.getUint16(12, true),
      magnitudes,
    };
  }
}

export class StatusCodec implements IPayloadCodec<StatusPayload> {
  static readonly BASE_SIZE = 16;
  static readonly IMU_EXT_SIZE = 22;
  static readonly ENV_EXT_SIZE = 26;
  static readonly DEPTH_EXT_SIZE = 30;
  static readonly TARGET_REC_SIZE = 7;
  readonly msgType = MessageType.STATUS;

  encode(p: StatusPayload): Uint8Array {
    const tList = p.targets?.slice(0, 16) ?? [];
    const size = tList.length > 0
      ? StatusCodec.DEPTH_EXT_SIZE + 1 + tList.length * StatusCodec.TARGET_REC_SIZE
      : p.depth
        ? StatusCodec.DEPTH_EXT_SIZE
        : p.housingEnv
          ? StatusCodec.ENV_EXT_SIZE
          : p.imu
            ? StatusCodec.IMU_EXT_SIZE
            : StatusCodec.BASE_SIZE;
    const out = new Uint8Array(size);
    const dv = new DataView(out.buffer, out.byteOffset, out.byteLength);
    dv.setUint8(0, p.activeSlotsMask & 0xff);
    dv.setUint8(1, p.channelCount & 0xff);
    dv.setUint16(2, p.txVpp & 0xffff, true);
    dv.setInt16(4, p.waterTempCx100, true);
    dv.setUint16(6, p.hvPosVx10 & 0xffff, true);
    dv.setUint16(8, p.hvNegVx10 & 0xffff, true);
    dv.setUint16(10, p.submersionKhz & 0xffff, true);
    dv.setUint32(12, p.tripFlags >>> 0, true);
    if (size >= StatusCodec.IMU_EXT_SIZE) {
      const imu = p.imu ?? { pitchDeg: 0, rollDeg: 0, headingDeg: 0 };
      dv.setInt16(16, Math.round(imu.pitchDeg * 100), true);
      dv.setInt16(18, Math.round(imu.rollDeg * 100), true);
      dv.setUint16(20, Math.round((((imu.headingDeg % 360) + 360) % 360) * 100), true);
    }
    if (size >= StatusCodec.ENV_EXT_SIZE) {
      const env = p.housingEnv ?? { humidityPct: 0, internalTempC: 0 };
      dv.setUint16(22, Math.round(Math.max(0, Math.min(100, env.humidityPct)) * 100), true);
      dv.setInt16(24, Math.round(env.internalTempC * 100), true);
    }
    if (size >= StatusCodec.DEPTH_EXT_SIZE) {
      const d = p.depth ?? { waterDepthM: 1.5, headDepthM: 0.75 };
      dv.setUint16(26, Math.round(Math.max(0, Math.min(655, d.waterDepthM)) * 100), true);
      dv.setUint16(28, Math.round(Math.max(0, Math.min(655, d.headDepthM)) * 100), true);
    }
    if (tList.length > 0) {
      dv.setUint8(30, tList.length);
      tList.forEach((tgt, i) => {
        const off = 31 + i * StatusCodec.TARGET_REC_SIZE;
        dv.setUint16(off, Math.round(Math.max(0, Math.min(655, tgt.rangeM)) * 100), true);
        dv.setInt16(off + 2, Math.round(Math.max(-90, Math.min(90, tgt.bearingDeg)) * 100), true);
        dv.setUint16(off + 4, Math.round(Math.max(0, Math.min(655, tgt.depthM)) * 100), true);
        dv.setUint8(off + 6, Math.max(0, Math.min(255, Math.round(tgt.sizeCm))));
      });
    }
    return out;
  }

  decode(raw: Uint8Array): StatusPayload {
    if (raw.byteLength < StatusCodec.BASE_SIZE) throw new Fls1Error('STATUS payload truncated');
    const dv = new DataView(raw.buffer, raw.byteOffset, raw.byteLength);
    let out: StatusPayload = {
      activeSlotsMask: dv.getUint8(0),
      channelCount: dv.getUint8(1),
      txVpp: dv.getUint16(2, true),
      waterTempCx100: dv.getInt16(4, true),
      hvPosVx10: dv.getUint16(6, true),
      hvNegVx10: dv.getUint16(8, true),
      submersionKhz: dv.getUint16(10, true),
      tripFlags: dv.getUint32(12, true),
    };
    if (raw.byteLength >= StatusCodec.IMU_EXT_SIZE) {
      out = { ...out, imu: { pitchDeg: dv.getInt16(16, true) / 100, rollDeg: dv.getInt16(18, true) / 100, headingDeg: dv.getUint16(20, true) / 100 } };
    }
    if (raw.byteLength >= StatusCodec.ENV_EXT_SIZE) {
      out = { ...out, housingEnv: { humidityPct: dv.getUint16(22, true) / 100, internalTempC: dv.getInt16(24, true) / 100 } };
    }
    if (raw.byteLength >= StatusCodec.DEPTH_EXT_SIZE) {
      out = { ...out, depth: { waterDepthM: dv.getUint16(26, true) / 100, headDepthM: dv.getUint16(28, true) / 100 } };
    }
    if (raw.byteLength >= StatusCodec.DEPTH_EXT_SIZE + 1) {
      const n = Math.min(dv.getUint8(30), Math.floor((raw.byteLength - 31) / StatusCodec.TARGET_REC_SIZE));
      if (n > 0) {
        const targets = Array.from({ length: n }, (_, i) => {
          const off = 31 + i * StatusCodec.TARGET_REC_SIZE;
          return {
            rangeM: dv.getUint16(off, true) / 100,
            bearingDeg: dv.getInt16(off + 2, true) / 100,
            depthM: dv.getUint16(off + 4, true) / 100,
            sizeCm: dv.getUint8(off + 6),
          };
        });
        out = { ...out, targets };
      }
    }
    return out;
  }
}

export class ControlCodec implements IPayloadCodec<ControlPayload> {
  static readonly SIZE = 11;
  static readonly EXT_SIZE = 17;
  readonly msgType = MessageType.CONTROL;

  encode(p: ControlPayload): Uint8Array {
    const out = new Uint8Array(ControlCodec.EXT_SIZE);
    const dv = new DataView(out.buffer, out.byteOffset, out.byteLength);
    dv.setUint32(0, p.settingsId >>> 0, true);
    dv.setUint16(4, p.rangeMx10 & 0xffff, true);
    dv.setUint16(6, p.txVpp & 0xffff, true);
    dv.setUint8(8, p.waveformMode & 0xff);
    dv.setUint8(9, p.rawIqEnable & 0xff);
    dv.setUint8(10, p.rearmHv & 0xff);
    dv.setUint8(11, (p.rxPgaCode ?? 0) & 0x07);
    dv.setUint8(12, Math.max(4, Math.min(64, p.burstCycles ?? 16)));
    dv.setUint8(13, Math.max(0, Math.min(50, p.blankingDm ?? 6)));
    dv.setUint8(14, Math.max(0, Math.min(20, p.cfExponentX10 ?? 0)));
    dv.setUint8(15, (p.windowMode ?? ApodizationWindow.HANN) & 0x03);
    dv.setUint8(16, (p.jitterEnable ?? 1) & 0x01);
    return out;
  }

  decode(raw: Uint8Array): ControlPayload {
    if (raw.byteLength < ControlCodec.SIZE) {
      throw new Fls1Error('CONTROL payload truncated');
    }
    const dv = new DataView(raw.buffer, raw.byteOffset, raw.byteLength);
    const mode = dv.getUint8(8) === 1 ? WaveformMode.LFM_CHIRP : WaveformMode.CW;
    const base: ControlPayload = {
      settingsId: dv.getUint32(0, true),
      rangeMx10: dv.getUint16(4, true),
      txVpp: dv.getUint16(6, true),
      waveformMode: mode,
      rawIqEnable: dv.getUint8(9),
      rearmHv: dv.getUint8(10),
    };
    if (raw.byteLength >= ControlCodec.EXT_SIZE) {
      return {
        ...base,
        rxPgaCode: dv.getUint8(11) & 0x07,
        burstCycles: dv.getUint8(12),
        blankingDm: dv.getUint8(13),
        cfExponentX10: dv.getUint8(14),
        windowMode: (dv.getUint8(15) & 0x03) as ApodizationWindow,
        jitterEnable: dv.getUint8(16) & 0x01,
      };
    }
    return base;
  }
}

export class OtaCommandCodec implements IPayloadCodec<OtaCommandPayload> {
  static readonly META_SIZE = 13;
  readonly msgType = MessageType.OTA_CMD;

  encode(p: OtaCommandPayload): Uint8Array {
    if (p.data.byteLength > W25Q64_PAGE_SIZE) {
      throw new Fls1Error('OTA page data exceeds 256-byte W25Q64 page size');
    }
    const out = new Uint8Array(OtaCommandCodec.META_SIZE + p.data.byteLength);
    const dv = new DataView(out.buffer, out.byteOffset, out.byteLength);
    dv.setUint8(0, p.opcode & 0xff);
    dv.setUint32(1, p.address >>> 0, true);
    dv.setUint32(5, p.length >>> 0, true);
    dv.setUint32(9, p.expectedCrc32 >>> 0, true);
    out.set(p.data, OtaCommandCodec.META_SIZE);
    return out;
  }

  decode(raw: Uint8Array): OtaCommandPayload {
    if (raw.byteLength < OtaCommandCodec.META_SIZE) {
      throw new Fls1Error('OTA_CMD payload truncated');
    }
    const dv = new DataView(raw.buffer, raw.byteOffset, raw.byteLength);
    const op = dv.getUint8(0);
    if (!VALID_OTA_OPCODES.has(op)) {
      throw new Fls1Error(`unknown OTA opcode: ${op}`);
    }
    return {
      opcode: op as OtaOpcode,
      address: dv.getUint32(1, true),
      length: dv.getUint32(5, true),
      expectedCrc32: dv.getUint32(9, true),
      data: raw.slice(OtaCommandCodec.META_SIZE),
    };
  }
}

export class Fls1Codec {
  private readonly registry = new Map<MessageType, IPayloadCodec>();

  constructor(codecs?: readonly IPayloadCodec[]) {
    const defaults: readonly IPayloadCodec[] = [
      new BeamFrameCodec(),
      new StatusCodec(),
      new ControlCodec(),
      new OtaCommandCodec(),
    ];
    for (const c of codecs ?? defaults) {
      this.registry.set(c.msgType, c);
    }
  }

  register(codec: IPayloadCodec): void {
    this.registry.set(codec.msgType, codec);
  }

  encodeFrame(
    msgType: MessageType,
    sequence: number,
    timestampUs: bigint,
    payload: Uint8Array,
    version = FLS1_PROTOCOL_VERSION,
  ): Uint8Array {
    if (payload.byteLength > FLS1_MAX_PAYLOAD_BYTES) {
      throw new Fls1Error(`payload ${payload.byteLength} exceeds ${FLS1_MAX_PAYLOAD_BYTES} bytes`);
    }
    const total = FLS1_HEADER_SIZE + payload.byteLength + FLS1_TRAILER_SIZE;
    const out = new Uint8Array(total);
    out.set(FLS1_MAGIC, 0);
    const dv = new DataView(out.buffer, out.byteOffset, out.byteLength);
    dv.setUint16(4, version & 0xffff, true);
    dv.setUint16(6, msgType & 0xffff, true);
    dv.setUint32(8, sequence >>> 0, true);
    dv.setBigUint64(12, timestampUs, true);
    dv.setUint32(20, payload.byteLength >>> 0, true);
    out.set(payload, FLS1_HEADER_SIZE);
    const checksum = crc32(out, 0, FLS1_HEADER_SIZE + payload.byteLength);
    dv.setUint32(FLS1_HEADER_SIZE + payload.byteLength, checksum, true);
    return out;
  }

  encodeMessage<T>(
    msgType: MessageType,
    sequence: number,
    timestampUs: bigint,
    payload: T,
    version = FLS1_PROTOCOL_VERSION,
  ): Uint8Array {
    const codec = this.registry.get(msgType);
    if (!codec) {
      throw new Fls1Error(`no codec registered for message type 0x${msgType.toString(16)}`);
    }
    return this.encodeFrame(msgType, sequence, timestampUs, codec.encode(payload), version);
  }

  decodeFrame(raw: Uint8Array): Fls1Frame {
    if (raw.byteLength < FLS1_HEADER_SIZE + FLS1_TRAILER_SIZE) {
      throw new Fls1Error('frame shorter than minimum header + CRC32');
    }
    for (let i = 0; i < 4; i++) {
      if (raw[i] !== FLS1_MAGIC[i]) {
        throw new Fls1Error('invalid magic header');
      }
    }
    const dv = new DataView(raw.buffer, raw.byteOffset, raw.byteLength);
    const version = dv.getUint16(4, true);
    const majorVersion = (version >>> 8) & 0xff;
    const minorVersion = version & 0xff;
    if (majorVersion !== FLS1_VERSION_MAJOR) {
      throw new Fls1Error(`unsupported protocol major version: 0x${version.toString(16)}`);
    }
    const rawType = dv.getUint16(6, true);
    if (!VALID_MSG_TYPES.has(rawType)) {
      throw new Fls1Error(`unknown message type: 0x${rawType.toString(16)}`);
    }
    const sequence = dv.getUint32(8, true);
    const timestampUs = dv.getBigUint64(12, true);
    const payloadLen = dv.getUint32(20, true);
    if (payloadLen > FLS1_MAX_PAYLOAD_BYTES) {
      throw new Fls1Error(`oversized payload length: ${payloadLen}`);
    }
    const expectedLen = FLS1_HEADER_SIZE + payloadLen + FLS1_TRAILER_SIZE;
    if (raw.byteLength !== expectedLen) {
      throw new Fls1Error(`length mismatch: got ${raw.byteLength}, expected ${expectedLen}`);
    }
    const rxCrc = dv.getUint32(FLS1_HEADER_SIZE + payloadLen, true);
    const calcCrc = crc32(raw, 0, FLS1_HEADER_SIZE + payloadLen);
    if (rxCrc !== calcCrc) {
      throw new Fls1Error(
        `CRC32 mismatch: got 0x${rxCrc.toString(16)}, expected 0x${calcCrc.toString(16)}`,
      );
    }
    const header: Fls1Header = {
      version,
      majorVersion,
      minorVersion,
      msgType: rawType as MessageType,
      sequence,
      timestampUs,
      payloadLen,
    };
    return {
      header,
      payload: raw.slice(FLS1_HEADER_SIZE, FLS1_HEADER_SIZE + payloadLen),
    };
  }

  decodePayload(frame: Fls1Frame): DecodedPayload {
    const codec = this.registry.get(frame.header.msgType);
    if (!codec) {
      throw new Fls1Error(`no payload decoder for message type 0x${frame.header.msgType.toString(16)}`);
    }
    return codec.decode(frame.payload) as DecodedPayload;
  }
}
