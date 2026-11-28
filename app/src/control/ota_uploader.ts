import { Fls1Codec } from '../protocol/codecs.js';
import { crc32 } from '../protocol/crc32.js';
import {
  Fls1Error,
  GOLDEN_PROTECT_END_ADDR,
  MessageType,
  type OtaCommandPayload,
  OtaOpcode,
  W25Q64_BLOCK_SIZE,
  W25Q64_PAGE_SIZE,
  W25Q64_SIZE_BYTES,
} from '../protocol/types.js';

export interface IOtaExchangeTransport {
  exchange(packet: Uint8Array, timeoutMs: number): Promise<Uint8Array | null>;
}

export interface OtaUploadConfig {
  readonly baseAddr?: number;
  readonly maxRetries?: number;
  readonly timeoutMs?: number;
  readonly rebootAfter?: boolean;
}

export interface OtaProgress {
  readonly stage: 'begin' | 'erase' | 'write' | 'verify' | 'reboot' | 'done';
  readonly completedUnits: number;
  readonly totalUnits: number;
  readonly percent: number;
}

export interface OtaUploadResult {
  readonly bytesWritten: number;
  readonly blocksErased: number;
  readonly pagesWritten: number;
  readonly retries: number;
  readonly crc32: number;
  readonly rebooted: boolean;
}

// Over-Wi-Fi FLS1 OTA_CMD uploader matching tools/ota_flash.py (SW-1, W25Q64 Golden slot protected >= 0x200000).
export class OtaUploader {
  private readonly transport: IOtaExchangeTransport;
  private readonly codec: Fls1Codec;
  private readonly baseAddr: number;
  private readonly maxRetries: number;
  private readonly timeoutMs: number;
  private readonly rebootAfter: boolean;
  private sequence = 1;
  private retries = 0;

  constructor(transport: IOtaExchangeTransport, config?: OtaUploadConfig, codec?: Fls1Codec) {
    const baseAddr = config?.baseAddr ?? GOLDEN_PROTECT_END_ADDR;
    if (baseAddr < GOLDEN_PROTECT_END_ADDR) {
      throw new Fls1Error(
        `baseAddr 0x${baseAddr.toString(16)} violates Golden slot guard (>= 0x${GOLDEN_PROTECT_END_ADDR.toString(16)})`,
      );
    }
    if (baseAddr % W25Q64_BLOCK_SIZE !== 0) {
      throw new Fls1Error('baseAddr must be 64 KB block-aligned');
    }
    this.transport = transport;
    this.codec = codec ?? new Fls1Codec();
    this.baseAddr = baseAddr;
    this.maxRetries = config?.maxRetries ?? 5;
    this.timeoutMs = config?.timeoutMs ?? 500;
    this.rebootAfter = config?.rebootAfter ?? true;
  }

  async upload(
    image: Uint8Array,
    onProgress?: (p: OtaProgress) => void,
  ): Promise<OtaUploadResult> {
    if (image.byteLength === 0) {
      throw new Fls1Error('bitstream image is empty');
    }
    if (this.baseAddr + image.byteLength > W25Q64_SIZE_BYTES) {
      throw new Fls1Error('bitstream exceeds W25Q64 8 MB flash capacity');
    }

    this.retries = 0;
    const imageCrc = crc32(image);
    const blocks = Math.ceil(image.byteLength / W25Q64_BLOCK_SIZE);
    const pages = Math.ceil(image.byteLength / W25Q64_PAGE_SIZE);
    const totalUnits = 1 + blocks + pages + 1 + (this.rebootAfter ? 1 : 0);
    let doneUnits = 0;

    const emit = (stage: OtaProgress['stage']) => {
      onProgress?.({
        stage,
        completedUnits: doneUnits,
        totalUnits,
        percent: Math.round((doneUnits / totalUnits) * 100),
      });
    };

    emit('begin');
    await this.sendCmd({
      opcode: OtaOpcode.BEGIN,
      address: this.baseAddr,
      length: image.byteLength,
      expectedCrc32: imageCrc,
      data: new Uint8Array(0),
    });
    doneUnits += 1;

    for (let blk = 0; blk < blocks; blk++) {
      emit('erase');
      await this.sendCmd({
        opcode: OtaOpcode.ERASE_BLOCK,
        address: this.baseAddr + blk * W25Q64_BLOCK_SIZE,
        length: W25Q64_BLOCK_SIZE,
        expectedCrc32: 0,
        data: new Uint8Array(0),
      });
      doneUnits += 1;
    }

    for (let page = 0; page < pages; page++) {
      emit('write');
      const off = page * W25Q64_PAGE_SIZE;
      const chunk = image.subarray(off, Math.min(off + W25Q64_PAGE_SIZE, image.byteLength));
      await this.sendCmd({
        opcode: OtaOpcode.WRITE_PAGE,
        address: this.baseAddr + off,
        length: chunk.byteLength,
        expectedCrc32: 0,
        data: chunk,
      });
      doneUnits += 1;
    }

    emit('verify');
    await this.sendCmd({
      opcode: OtaOpcode.VERIFY,
      address: this.baseAddr,
      length: image.byteLength,
      expectedCrc32: imageCrc,
      data: new Uint8Array(0),
    });
    doneUnits += 1;

    if (this.rebootAfter) {
      emit('reboot');
      await this.sendCmd({
        opcode: OtaOpcode.REBOOT,
        address: this.baseAddr,
        length: 0,
        expectedCrc32: imageCrc,
        data: new Uint8Array(0),
      });
      doneUnits += 1;
    }

    emit('done');
    return {
      bytesWritten: image.byteLength,
      blocksErased: blocks,
      pagesWritten: pages,
      retries: this.retries,
      crc32: imageCrc,
      rebooted: this.rebootAfter,
    };
  }

  private async sendCmd(cmd: OtaCommandPayload): Promise<void> {
    const seq = this.sequence++;
    const tsUs = BigInt(Date.now()) * 1000n;
    const pkt = this.codec.encodeMessage(MessageType.OTA_CMD, seq, tsUs, cmd);

    for (let attempt = 0; attempt < this.maxRetries; attempt++) {
      const raw = await this.transport.exchange(pkt, this.timeoutMs);
      if (raw !== null) {
        try {
          const resp = this.codec.decodeFrame(raw);
          if (resp.header.sequence === seq) {
            if (resp.header.msgType === MessageType.ACK) {
              return;
            }
            if (resp.header.msgType === MessageType.ERROR) {
              throw new Fls1Error(
                `Head rejected ${OtaOpcode[cmd.opcode]} at 0x${cmd.address.toString(16)}`,
              );
            }
          }
        } catch (err) {
          if (err instanceof Fls1Error && err.message.startsWith('Head rejected')) {
            throw err;
          }
          // Corrupted reply -> retry
        }
      }
      if (attempt + 1 < this.maxRetries) {
        this.retries += 1;
      }
    }
    throw new Fls1Error(
      `No ACK for ${OtaOpcode[cmd.opcode]} seq=${seq} after ${this.maxRetries} attempts`,
    );
  }
}
