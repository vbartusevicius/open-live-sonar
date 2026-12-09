import { execFileSync } from 'node:child_process';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import {
  BeamFrameCodec,
  Fls1Codec,
  type IPayloadCodec,
  StatusCodec,
} from '../src/protocol/codecs.js';
import { PingAssembler } from '../src/protocol/ping_assembler.js';
import { StreamTracker } from '../src/protocol/stream_tracker.js';
import {
  type BeamFramePayload,
  type ControlPayload,
  FLS1_MAX_PAYLOAD_BYTES,
  Fls1Error,
  GOLDEN_PROTECT_END_ADDR,
  MessageType,
  type OtaCommandPayload,
  OtaOpcode,
  type StatusPayload,
  WaveformMode,
} from '../src/protocol/types.js';

const REPO_ROOT = path.resolve(__dirname, '../..');

describe('FLS1 protocol codec & StreamTracker (DAT-2)', () => {
  it('roundtrips BEAM_FRAME, STATUS (v1.0 & additive IMU v1.x), CONTROL, and OTA_CMD', () => {
    const codec = new Fls1Codec();

    const beam: BeamFramePayload = {
      settingsId: 7,
      calibrationId: 42,
      activeSlotsMask: 0b1111,
      channelCount: 128,
      beamIndex: 63,
      rangeBinStart: 12,
      magnitudes: new Uint16Array([100, 250, 1024, 65535]),
    };
    const beamRaw = codec.encodeMessage(MessageType.BEAM_FRAME, 101, 123456789n, beam);
    const beamFrame = codec.decodeFrame(beamRaw);
    expect(beamFrame.header.sequence).toBe(101);
    expect(beamFrame.header.timestampUs).toBe(123456789n);
    expect(codec.decodePayload(beamFrame)).toEqual(beam);

    // Base 16-byte STATUS + unknown trailing bytes (minor v1.3 additive rule)
    const statusBase: StatusPayload = {
      activeSlotsMask: 0x03,
      channelCount: 64,
      txVpp: 120,
      waterTempCx100: 400,
      hvPosVx10: 600,
      hvNegVx10: 600,
      submersionKhz: 85,
      tripFlags: 0,
    };
    const rawStatusPl = new StatusCodec().encode(statusBase);
    const extendedPl = new Uint8Array(rawStatusPl.length + 3);
    extendedPl.set(rawStatusPl);
    extendedPl.set([0xaa, 0xbb, 0xcc], rawStatusPl.length);
    const sFrame = codec.decodeFrame(
      codec.encodeFrame(MessageType.STATUS, 102, 2000n, extendedPl, 0x0103),
    );
    expect(sFrame.header.minorVersion).toBe(3);
    expect(codec.decodePayload(sFrame)).toEqual(statusBase);

    // Additive STATUS with IMU + housing env + water/head depth + per-fish depth markers
    const statusImu: StatusPayload = {
      ...statusBase,
      imu: { pitchDeg: -1.25, rollDeg: 0.4, headingDeg: 187.5 },
      housingEnv: { humidityPct: 34.25, internalTempC: 22.4 },
      depth: { waterDepthM: 1.85, headDepthM: 0.75 },
      targets: [
        { rangeM: 9.4, bearingDeg: -12.5, depthM: 0.25, sizeCm: 62 },
        { rangeM: 11.8, bearingDeg: 18.0, depthM: 1.55, sizeCm: 74 },
      ],
    };
    const imuRaw = codec.encodeMessage(MessageType.STATUS, 103, 3000n, statusImu);
    expect(codec.decodePayload(codec.decodeFrame(imuRaw))).toEqual(statusImu);

    const ctrl: ControlPayload = {
      settingsId: 9,
      rangeMx10: 250,
      txVpp: 125,
      waveformMode: WaveformMode.LFM_CHIRP,
      rawIqEnable: 0,
      rearmHv: 1,
      rxPgaCode: 2,
      burstCycles: 24,
      blankingDm: 8,
      cfExponentX10: 10,
      windowMode: 2,
      jitterEnable: 1,
    };
    const ctrlRaw = codec.encodeMessage(MessageType.CONTROL, 104, 4000n, ctrl);
    expect(codec.decodePayload(codec.decodeFrame(ctrlRaw))).toEqual(ctrl);

    const ota: OtaCommandPayload = {
      opcode: OtaOpcode.WRITE_PAGE,
      address: GOLDEN_PROTECT_END_ADDR,
      length: 4,
      expectedCrc32: 0,
      data: new Uint8Array([0xde, 0xad, 0xbe, 0xef]),
    };
    const otaRaw = codec.encodeMessage(MessageType.OTA_CMD, 105, 5000n, ota);
    expect(codec.decodePayload(codec.decodeFrame(otaRaw))).toEqual(ota);
  });

  it('matches Python tools/protocol/fls1.py wire encoding bit-for-bit', () => {
    const pyScript = `
import sys, json
sys.path.insert(0, ${JSON.stringify(REPO_ROOT)})
from tools.protocol.fls1 import Fls1Codec, MessageType, BeamFramePayload, StatusPayload, ControlPayload
c = Fls1Codec()
b = c.encode_message(MessageType.BEAM_FRAME, 77, 987654321, BeamFramePayload(3, 9, 0x0f, 128, 14, 0, (12, 345, 6789)))
s = c.encode_message(MessageType.STATUS, 78, 987654321, StatusPayload(0x0f, 128, 140, 400, 700, 700, 85, 0))
k = c.encode_message(MessageType.CONTROL, 79, 987654321, ControlPayload(5, 200, 140, 1, 0, 0))
print(json.dumps({"beam": b.hex(), "status": s.hex(), "control": k.hex()}))
`;
    const out = execFileSync('python3', ['-c', pyScript], { encoding: 'utf8' });
    const hexes = JSON.parse(out) as { beam: string; status: string; control: string };
    const codec = new Fls1Codec();

    const beamBytes = Uint8Array.from(Buffer.from(hexes.beam, 'hex'));
    const beamDecoded = codec.decodePayload(codec.decodeFrame(beamBytes)) as BeamFramePayload;
    expect(beamDecoded.channelCount).toBe(128);
    expect(beamDecoded.beamIndex).toBe(14);
    expect(Array.from(beamDecoded.magnitudes)).toEqual([12, 345, 6789]);
    // Re-encoding in TypeScript must produce identical bytes + CRC32
    const reencoded = codec.encodeMessage(MessageType.BEAM_FRAME, 77, 987654321n, beamDecoded);
    expect(Buffer.from(reencoded).toString('hex')).toBe(hexes.beam);

    const statusBytes = Uint8Array.from(Buffer.from(hexes.status, 'hex'));
    const statusDecoded = codec.decodePayload(codec.decodeFrame(statusBytes)) as StatusPayload;
    expect(statusDecoded.waterTempCx100).toBe(400);
    expect(statusDecoded.txVpp).toBe(140);

    const ctrlBytes = Uint8Array.from(Buffer.from(hexes.control, 'hex'));
    const ctrlDecoded = codec.decodePayload(codec.decodeFrame(ctrlBytes)) as ControlPayload;
    expect(ctrlDecoded.waveformMode).toBe(WaveformMode.LFM_CHIRP);
    expect(ctrlDecoded.rangeMx10).toBe(200);
  });

  it('rejects malformed magic, major version, unknown type, truncated, oversized, and bad CRC32', () => {
    const codec = new Fls1Codec();
    const valid = codec.encodeFrame(MessageType.ACK, 1, 10n, new Uint8Array([1, 2]));

    const badMagic = new Uint8Array(valid);
    badMagic.set([0x42, 0x41, 0x44, 0x21], 0);
    expect(() => codec.decodeFrame(badMagic)).toThrow(Fls1Error);

    const badMajor = codec.encodeFrame(MessageType.ACK, 1, 10n, new Uint8Array([1]), 0x0200);
    expect(() => codec.decodeFrame(badMajor)).toThrow(/major version/);

    const badType = new Uint8Array(valid);
    badType[6] = 0xff;
    badType[7] = 0x00;
    expect(() => codec.decodeFrame(badType)).toThrow(/unknown message type/);

    expect(() => codec.decodeFrame(valid.slice(0, valid.length - 2))).toThrow(Fls1Error);
    expect(() =>
      codec.encodeFrame(MessageType.IQ_BLOCK, 1, 10n, new Uint8Array(FLS1_MAX_PAYLOAD_BYTES + 1)),
    ).toThrow(/exceeds/);

    const badCrc = new Uint8Array(valid);
    badCrc[badCrc.length - 1] ^= 0xff;
    expect(() => codec.decodeFrame(badCrc)).toThrow(/CRC32/);
  });

  it('tracks loss, duplicates, reordering, corruption, and 32-bit sequence wraparound', () => {
    const codec = new Fls1Codec();
    const tracker = new StreamTracker(codec);

    const p1 = codec.encodeFrame(MessageType.ACK, 10, 100n, new Uint8Array([1]));
    const p2 = codec.encodeFrame(MessageType.ACK, 13, 200n, new Uint8Array([2])); // 2 lost
    const p3 = codec.encodeFrame(MessageType.ACK, 13, 200n, new Uint8Array([2])); // duplicate
    const p4 = codec.encodeFrame(MessageType.ACK, 11, 150n, new Uint8Array([3])); // reordered
    const p5 = new Uint8Array([0, 1, 2, 3, 4]); // malformed

    expect(tracker.ingest(p1)).not.toBeNull();
    expect(tracker.ingest(p2)).not.toBeNull();
    expect(tracker.ingest(p3)).toBeNull();
    expect(tracker.ingest(p4)).toBeNull();
    expect(tracker.ingest(p5)).toBeNull();
    expect(tracker.health).toEqual({
      received: 2,
      lost: 2,
      reordered: 1,
      duplicates: 1,
      malformed: 1,
    });

    // Wraparound across 0xFFFFFFFF -> 0
    tracker.reset();
    expect(tracker.ingest(codec.encodeFrame(MessageType.ACK, 0xffffffff, 1n, new Uint8Array()))).not.toBeNull();
    expect(tracker.ingest(codec.encodeFrame(MessageType.ACK, 0, 2n, new Uint8Array()))).not.toBeNull();
    expect(tracker.health.lost).toBe(0);
    expect(tracker.health.received).toBe(2);
  });

  it('assembles 32ch -> 128ch pings dynamically and marks dropped slices as explicit gaps', () => {
    const asm = new PingAssembler();
    // Ping 1 (32ch): 4 beams, beam 2 dropped
    for (const b of [0, 1, 3]) {
      asm.ingestSlice(1000n, {
        settingsId: 1,
        calibrationId: 1,
        activeSlotsMask: 0x01,
        channelCount: 32,
        beamIndex: b,
        rangeBinStart: 0,
        magnitudes: new Uint16Array([10, 20, 30]),
      });
    }
    const ping32 = asm.flush();
    expect(ping32).not.toBeNull();
    expect(ping32!.channelCount).toBe(32);
    expect(ping32!.beamCount).toBe(4);
    expect(ping32!.missingBeams).toBe(1);
    expect(Array.from(ping32!.beamValid)).toEqual([1, 1, 0, 1]);
    // Dropped beam 2 must be zeroed (never stale data)
    expect(Array.from(ping32!.magnitudes.slice(6, 9))).toEqual([0, 0, 0]);

    // Ping 2 auto-adapts to 128ch (activeSlotsMask 0x0f, 6 beams)
    for (let b = 0; b < 6; b++) {
      asm.ingestSlice(2000n, {
        settingsId: 2,
        calibrationId: 1,
        activeSlotsMask: 0x0f,
        channelCount: 128,
        beamIndex: b,
        rangeBinStart: 0,
        magnitudes: new Uint16Array([50, 60]),
      });
    }
    const ping128 = asm.flush();
    expect(ping128!.channelCount).toBe(128);
    expect(ping128!.activeSlotsMask).toBe(0x0f);
    expect(ping128!.beamCount).toBe(6);
    expect(ping128!.missingBeams).toBe(0);
  });

  it('supports OCP registration of custom payload codecs', () => {
    const codec = new Fls1Codec();
    const customCalCodec: IPayloadCodec<{ elementCount: number }> = {
      msgType: MessageType.CAL,
      encode: (v) => new Uint8Array([v.elementCount]),
      decode: (raw) => ({ elementCount: raw[0] }),
    };
    codec.register(customCalCodec);
    const raw = codec.encodeMessage(MessageType.CAL, 1, 10n, { elementCount: 128 });
    expect(codec.decodePayload(codec.decodeFrame(raw))).toEqual({ elementCount: 128 });
    expect(new BeamFrameCodec().msgType).toBe(MessageType.BEAM_FRAME);
  });
});
