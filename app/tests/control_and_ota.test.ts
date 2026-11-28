import { describe, expect, it } from 'vitest';
import { ControlService } from '../src/control/control_service.js';
import { type IOtaExchangeTransport, OtaUploader } from '../src/control/ota_uploader.js';
import { Fls1Codec } from '../src/protocol/codecs.js';
import {
  type ControlPayload,
  Fls1Error,
  GOLDEN_PROTECT_END_ADDR,
  MessageType,
  type OtaCommandPayload,
  OtaOpcode,
  WaveformMode,
} from '../src/protocol/types.js';

describe('CONTROL service & over-Wi-Fi OTA_CMD uploader (SW-1)', () => {
  it('clamps range/TX Vpp, encodes CW/CHIRP and re-arm HV CONTROL frames', () => {
    const codec = new Fls1Codec();
    const sent: Uint8Array[] = [];
    const ctrl = new ControlService({ sendBinary: (b) => sent.push(b) }, codec);

    // Out-of-bounds values must clamp to safe hardware envelope (50..200 Vpp, 2..60 m)
    const p1 = ctrl.apply({ rangeM: 120, txVpp: 260, waveformMode: WaveformMode.LFM_CHIRP });
    expect(p1.rangeMx10).toBe(600);
    expect(p1.txVpp).toBe(200);
    expect(p1.waveformMode).toBe(WaveformMode.LFM_CHIRP);
    expect(p1.rearmHv).toBe(0);

    const p2 = ctrl.apply({ rangeM: 0.5, txVpp: 10, waveformMode: WaveformMode.CW });
    expect(p2.rangeMx10).toBe(20);
    expect(p2.txVpp).toBe(50);
    expect(p2.waveformMode).toBe(WaveformMode.CW);

    const p3 = ctrl.rearmHv();
    expect(p3.rearmHv).toBe(1);
    expect(sent.length).toBe(3);

    const decoded3 = codec.decodePayload(codec.decodeFrame(sent[2])) as ControlPayload;
    expect(decoded3).toEqual(p3);
  });

  it('enforces Golden slot >= 0x200000 guard and flashes W25Q64 primary slot with Wi-Fi packet drops', async () => {
    const codec = new Fls1Codec();
    const dummyTransport: IOtaExchangeTransport = { exchange: async () => null };

    // Golden slot protection (ADR-0021 / SW-1)
    expect(() => new OtaUploader(dummyTransport, { baseAddr: 0x000000 }, codec)).toThrow(/Golden/);
    expect(() => new OtaUploader(dummyTransport, { baseAddr: 0x200100 }, codec)).toThrow(/64 KB/);

    const flash = new Uint8Array(128 * 1024).fill(0xff);
    let dropsLeft = 2;
    let rebooted = false;
    const seenOps: OtaOpcode[] = [];

    const mockHead: IOtaExchangeTransport = {
      async exchange(packet: Uint8Array): Promise<Uint8Array | null> {
        if (dropsLeft > 0) {
          dropsLeft -= 1;
          return null; // Simulate dropped Wi-Fi/UDP packet
        }
        const frame = codec.decodeFrame(packet);
        const cmd = codec.decodePayload(frame) as OtaCommandPayload;
        seenOps.push(cmd.opcode);
        if (cmd.opcode === OtaOpcode.WRITE_PAGE) {
          const off = cmd.address - GOLDEN_PROTECT_END_ADDR;
          flash.set(cmd.data, off);
        } else if (cmd.opcode === OtaOpcode.REBOOT) {
          rebooted = true;
        }
        return codec.encodeFrame(MessageType.ACK, frame.header.sequence, 0n, new Uint8Array(0));
      },
    };

    const image = new Uint8Array(600);
    for (let i = 0; i < image.length; i++) image[i] = (i * 37) & 0xff;

    const stages: string[] = [];
    const uploader = new OtaUploader(mockHead, { timeoutMs: 10 }, codec);
    const res = await uploader.upload(image, (p) => stages.push(p.stage));

    expect(res.bytesWritten).toBe(600);
    expect(res.blocksErased).toBe(1);
    expect(res.pagesWritten).toBe(3);
    expect(res.retries).toBe(2);
    expect(res.rebooted).toBe(true);
    expect(rebooted).toBe(true);
    expect(Array.from(flash.slice(0, 600))).toEqual(Array.from(image));
    expect(seenOps[0]).toBe(OtaOpcode.BEGIN);
    expect(seenOps[seenOps.length - 1]).toBe(OtaOpcode.REBOOT);
    expect(stages[stages.length - 1]).toBe('done');
  });

  it('aborts cleanly if the head returns ERROR during OTA', async () => {
    const codec = new Fls1Codec();
    const rejectingHead: IOtaExchangeTransport = {
      async exchange(packet: Uint8Array) {
        const f = codec.decodeFrame(packet);
        return codec.encodeFrame(MessageType.ERROR, f.header.sequence, 0n, new Uint8Array([0x01]));
      },
    };
    const uploader = new OtaUploader(rejectingHead, { timeoutMs: 10 }, codec);
    await expect(uploader.upload(new Uint8Array([1, 2, 3, 4]))).rejects.toThrow(Fls1Error);
  });
});
