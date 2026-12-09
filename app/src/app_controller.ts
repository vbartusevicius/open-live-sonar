import { ControlService, type SonarControlState } from './control/control_service.js';
import { type OtaProgress, type OtaUploadResult, OtaUploader } from './control/ota_uploader.js';
import {
  type ClassifiedTarget,
  TargetClassifier,
} from './dsp/target_classifier.js';
import {
  DEFAULT_CLUTTER_SETTINGS,
  DEFAULT_TVG_SETTINGS,
  type DisplayProcessingOptions,
  type IDspEngine,
  PaletteId,
  type ProcessedFanFrame,
  type WaterConditions,
} from './dsp/types.js';
import { Fls1Codec } from './protocol/codecs.js';
import { type AssembledPing, PingAssembler } from './protocol/ping_assembler.js';
import { type StreamHealth, StreamTracker } from './protocol/stream_tracker.js';
import {
  type BeamFramePayload,
  type ControlPayload,
  type ImuTelemetry,
  MessageType,
  type StatusPayload,
} from './protocol/types.js';
import { type ISonarTransport, type TransportState } from './transport/interfaces.js';
import { ReplayRecorder } from './transport/replay_recorder.js';
import { type FishPathTrack, FishPathTracker } from './ui/fish_path_tracker.js';
import {
  ImuGuidanceModel,
  type ImuGuidanceSnapshot,
  type TargetWaterLayer,
} from './ui/imu_guidance.js';
import { type IFanRenderer } from './ui/webgl_fan_renderer.js';

export interface AppControllerListener {
  onFrame?(frame: ProcessedFanFrame, ping: AssembledPing): void;
  onStatus?(status: StatusPayload): void;
  onTransportState?(state: TransportState, detail?: string): void;
}

// Application orchestrator wiring Transport -> FLS1 StreamTracker -> PingAssembler -> WASM DSP -> Renderer.
export class AppController {
  readonly codec: Fls1Codec;
  readonly tracker: StreamTracker;
  readonly assembler: PingAssembler;
  readonly recorder: ReplayRecorder;
  readonly control: ControlService;
  readonly imuModel: ImuGuidanceModel;
  readonly classifier: TargetClassifier;
  readonly pathTracker: FishPathTracker;

  private readonly dsp: IDspEngine;
  private readonly transport: ISonarTransport;
  private readonly renderer: IFanRenderer | null;
  private readonly listeners = new Set<AppControllerListener>();
  private unsubFrame: (() => void) | null = null;
  private unsubState: (() => void) | null = null;

  private displayOptions: DisplayProcessingOptions = {
    rangeStartM: 1.0,
    rangeStepM: 0.5,
    water: { temperatureC: 4.0, salinityPsu: 0.0 },
    tvg: { ...DEFAULT_TVG_SETTINGS },
    clutter: { ...DEFAULT_CLUTTER_SETTINGS },
    palette: PaletteId.AmberGold,
  };
  private waterDepthM = 1.5;
  private headDepthM = 0.75;
  private currentMps = 0.85;
  private targetLayer: TargetWaterLayer = 'mid';
  private lastStatus: StatusPayload | null = null;
  private lastImu: ImuTelemetry = { pitchDeg: 0.0, rollDeg: 0.0, headingDeg: 0.0 };
  private lastProcessed: ProcessedFanFrame | null = null;
  private lastPing: AssembledPing | null = null;
  private lastTargets: ClassifiedTarget[] = [];

  constructor(
    dsp: IDspEngine,
    transport: ISonarTransport,
    renderer: IFanRenderer | null = null,
    codec?: Fls1Codec,
  ) {
    this.codec = codec ?? new Fls1Codec();
    this.tracker = new StreamTracker(this.codec);
    this.assembler = new PingAssembler();
    this.recorder = new ReplayRecorder();
    this.control = new ControlService(transport, this.codec);
    this.imuModel = new ImuGuidanceModel();
    this.classifier = new TargetClassifier();
    this.pathTracker = new FishPathTracker();
    this.dsp = dsp;
    this.transport = transport;
    this.renderer = renderer;

    this.unsubFrame = this.transport.onFrame((raw) => this.ingestRawFrame(raw));
    this.unsubState = this.transport.onStateChange((state, detail) => {
      for (const l of this.listeners) l.onTransportState?.(state, detail);
    });
  }

  subscribe(listener: AppControllerListener): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  get status(): StatusPayload | null {
    return this.lastStatus;
  }

  get processedFrame(): ProcessedFanFrame | null {
    return this.lastProcessed;
  }

  get assembledPing(): AssembledPing | null {
    return this.lastPing;
  }

  get streamHealth(): Readonly<StreamHealth> {
    return this.tracker.health;
  }

  get classifiedTargets(): readonly ClassifiedTarget[] {
    return this.lastTargets;
  }

  get fishPaths(): readonly FishPathTrack[] {
    return this.pathTracker.activeTracks;
  }

  get riverCurrentMps(): number {
    return this.currentMps;
  }

  setRiverCurrentMps(mps: number): void {
    this.currentMps = Math.max(0, Math.min(3.0, mps));
  }

  get processingOptions(): Readonly<DisplayProcessingOptions> {
    return this.displayOptions;
  }

  updateDisplayOptions(patch: {
    rangeStartM?: number;
    rangeStepM?: number;
    water?: Partial<WaterConditions>;
    tvg?: Partial<DisplayProcessingOptions['tvg']>;
    clutter?: Partial<DisplayProcessingOptions['clutter']>;
    palette?: PaletteId;
    targetLayer?: TargetWaterLayer;
    waterDepthM?: number;
    headDepthM?: number;
  }): void {
    this.displayOptions = {
      rangeStartM: patch.rangeStartM ?? this.displayOptions.rangeStartM,
      rangeStepM: patch.rangeStepM ?? this.displayOptions.rangeStepM,
      water: { ...this.displayOptions.water, ...patch.water },
      tvg: { ...this.displayOptions.tvg, ...patch.tvg },
      clutter: { ...this.displayOptions.clutter, ...patch.clutter },
      palette: patch.palette ?? this.displayOptions.palette,
    };
    if (patch.targetLayer) this.targetLayer = patch.targetLayer;
    if (patch.waterDepthM !== undefined) this.waterDepthM = patch.waterDepthM;
    if (patch.headDepthM !== undefined) this.headDepthM = patch.headDepthM;
  }

  setImuOverride(imu: ImuTelemetry): void {
    this.lastImu = imu;
  }

  getImuSnapshot(nowMs = Date.now()): ImuGuidanceSnapshot {
    return this.imuModel.evaluate(
      this.lastImu,
      {
        waterDepthM: this.waterDepthM,
        headDepthM: this.headDepthM,
        targetRangeM: Math.min(15.0, this.control.current.rangeM * 0.75),
        targetLayer: this.targetLayer,
      },
      nowMs,
    );
  }

  applyControl(patch: Partial<SonarControlState>): ControlPayload {
    return this.control.apply(patch);
  }

  rearmHv(): ControlPayload {
    return this.control.rearmHv();
  }

  async uploadFirmware(
    uploader: OtaUploader,
    image: Uint8Array,
    onProgress?: (p: OtaProgress) => void,
  ): Promise<OtaUploadResult> {
    return uploader.upload(image, onProgress);
  }

  ingestRawFrame(raw: Uint8Array): ProcessedFanFrame | null {
    this.recorder.record(raw);
    const frame = this.tracker.ingest(raw);
    if (!frame) return null;

    if (frame.header.msgType === MessageType.BEAM_FRAME) {
      const payload = this.codec.decodePayload(frame) as BeamFramePayload;
      const donePing = this.assembler.ingestSlice(frame.header.timestampUs, payload);
      return donePing ? this.processCompletedPing(donePing) : null;
    }

    if (frame.header.msgType === MessageType.STATUS) {
      const status = this.codec.decodePayload(frame) as StatusPayload;
      this.lastStatus = status;
      this.displayOptions = {
        ...this.displayOptions,
        water: {
          ...this.displayOptions.water,
          temperatureC: status.waterTempCx100 / 100,
        },
      };
      if (status.imu) {
        this.lastImu = status.imu;
      }
      if (status.depth) {
        if (status.depth.waterDepthM > 0.3) this.waterDepthM = status.depth.waterDepthM;
        if (status.depth.headDepthM > 0.05) this.headDepthM = status.depth.headDepthM;
      }
      if (status.targets) {
        this.pathTracker.update(status.targets, Number(frame.header.timestampUs) / 1000);
      }
      for (const l of this.listeners) l.onStatus?.(status);
      // STATUS marks end-of-ping boundary in sim/ and FPGA streamer -> flush current ping slices
      const flushed = this.assembler.flush();
      return flushed ? this.processCompletedPing(flushed) : null;
    }

    return null;
  }

  flushPendingPing(): ProcessedFanFrame | null {
    const flushed = this.assembler.flush();
    return flushed ? this.processCompletedPing(flushed) : null;
  }

  resetSession(): void {
    this.tracker.reset();
    this.assembler.reset();
    this.dsp.resetHistory();
    this.classifier.reset();
    this.pathTracker.reset();
    this.lastProcessed = null;
    this.lastPing = null;
    this.lastTargets = [];
  }

  dispose(): void {
    this.unsubFrame?.();
    this.unsubState?.();
    this.renderer?.dispose();
    this.dsp.dispose();
  }

  private processCompletedPing(ping: AssembledPing): ProcessedFanFrame {
    const rangeStepM =
      ping.rangeBins > 1
        ? (this.control.current.rangeM - this.displayOptions.rangeStartM) / (ping.rangeBins - 1)
        : this.displayOptions.rangeStepM;
    // Normalize coherent array-sum floor by channel count (32ch is -12 dB vs 128ch) so 32/64/128ch auto-adapt
    const chRefDb = 20 * Math.log10(Math.max(32, ping.channelCount) / 128);
    const processed = this.dsp.processPing(ping, {
      ...this.displayOptions,
      tvg: {
        ...this.displayOptions.tvg,
        noiseFloorDb: this.displayOptions.tvg.noiseFloorDb + chRefDb,
      },
      rangeStepM: rangeStepM > 0 ? rangeStepM : this.displayOptions.rangeStepM,
    });
    this.lastPing = ping;
    this.lastProcessed = processed;
    this.lastTargets = this.classifier.update(processed, ping.timestampUs, {
      currentMps: this.currentMps,
      rangeStartM: this.displayOptions.rangeStartM,
      rangeMaxM: this.control.current.rangeM,
      minIntensity: 115,
    });
    this.renderer?.uploadFrame(processed);
    for (const l of this.listeners) l.onFrame?.(processed, ping);
    return processed;
  }
}
