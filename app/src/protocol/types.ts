// FLS1 v1.0 wire protocol value objects & constants (matches tools/protocol/fls1.py).

export const FLS1_MAGIC = new Uint8Array([0x46, 0x4c, 0x53, 0x31]); // "FLS1"
export const FLS1_VERSION_MAJOR = 1;
export const FLS1_VERSION_MINOR = 0;
export const FLS1_PROTOCOL_VERSION = (FLS1_VERSION_MAJOR << 8) | FLS1_VERSION_MINOR;
export const FLS1_HEADER_SIZE = 24;
export const FLS1_TRAILER_SIZE = 4;
export const FLS1_MAX_PAYLOAD_BYTES = 1400;

export const GOLDEN_PROTECT_END_ADDR = 0x00200000;
export const W25Q64_PAGE_SIZE = 256;
export const W25Q64_BLOCK_SIZE = 65536;
export const W25Q64_SIZE_BYTES = 8 * 1024 * 1024;

export enum MessageType {
  BEAM_FRAME = 0x0001,
  IQ_BLOCK = 0x0002,
  STATUS = 0x0003,
  CAL = 0x0004,
  CONTROL = 0x0005,
  ACK = 0x0006,
  ERROR = 0x0007,
  OTA_CMD = 0x0008,
}

export enum OtaOpcode {
  BEGIN = 1,
  ERASE_BLOCK = 2,
  WRITE_PAGE = 3,
  VERIFY = 4,
  REBOOT = 5,
}

export enum WaveformMode {
  CW = 0,
  LFM_CHIRP = 1,
}

export enum ApodizationWindow {
  UNIFORM = 0,
  HANN = 1,
  BLACKMAN = 2,
}

export enum TripFlagBit {
  HV_OVP = 1 << 0,
  DRY_SUBMERSION = 1 << 1,
  OVER_TEMP = 1 << 2,
  LEAK_HUMIDITY = 1 << 3,
  CAVITATION = 1 << 4,
}

export class Fls1Error extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'Fls1Error';
  }
}

export interface Fls1Header {
  readonly version: number;
  readonly majorVersion: number;
  readonly minorVersion: number;
  readonly msgType: MessageType;
  readonly sequence: number;
  readonly timestampUs: bigint;
  readonly payloadLen: number;
}

export interface Fls1Frame {
  readonly header: Fls1Header;
  readonly payload: Uint8Array;
}

export interface BeamFramePayload {
  readonly settingsId: number;
  readonly calibrationId: number;
  readonly activeSlotsMask: number;
  readonly channelCount: number;
  readonly beamIndex: number;
  readonly rangeBinStart: number;
  readonly magnitudes: Uint16Array;
}

export interface ImuTelemetry {
  readonly pitchDeg: number;
  readonly rollDeg: number;
  readonly headingDeg: number;
}

export interface HousingEnvTelemetry {
  readonly humidityPct: number;   // U54 HDC2080 internal relative humidity (%)
  readonly internalTempC: number; // U54 HDC2080 internal carrier PCB temp (C)
}

export interface DepthTelemetry {
  readonly waterDepthM: number;
  readonly headDepthM: number;
}

export interface TargetDepthTelemetry {
  readonly rangeM: number;
  readonly bearingDeg: number;
  readonly depthM: number;
  readonly sizeCm: number;
}

export interface StatusPayload {
  readonly activeSlotsMask: number;
  readonly channelCount: number;
  readonly txVpp: number;
  readonly waterTempCx100: number;
  readonly hvPosVx10: number;
  readonly hvNegVx10: number;
  readonly submersionKhz: number;
  readonly tripFlags: number;
  readonly imu?: ImuTelemetry;
  readonly housingEnv?: HousingEnvTelemetry;
  readonly depth?: DepthTelemetry;
  readonly targets?: readonly TargetDepthTelemetry[];
}

export interface ControlPayload {
  readonly settingsId: number;
  readonly rangeMx10: number;
  readonly txVpp: number;
  readonly waveformMode: WaveformMode;
  readonly rawIqEnable: number;
  readonly rearmHv: number;
  // Additive v1.1 pre-DSP Carrier/FPGA hardware controls
  readonly rxPgaCode?: number;       // 0..7 -> ADS131M08 PGA 1x..128x
  readonly burstCycles?: number;     // 4..64 TX carrier cycles
  readonly blankingDm?: number;      // near-field blanking in decimeters
  readonly cfExponentX10?: number;   // 0..20 -> CF^(val/10)
  readonly windowMode?: ApodizationWindow;
  readonly jitterEnable?: number;    // 0/1 LFSR ping jitter
}

export interface OtaCommandPayload {
  readonly opcode: OtaOpcode;
  readonly address: number;
  readonly length: number;
  readonly expectedCrc32: number;
  readonly data: Uint8Array;
}

export type DecodedPayload =
  | BeamFramePayload
  | StatusPayload
  | ControlPayload
  | OtaCommandPayload;
