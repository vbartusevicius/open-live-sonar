export type TransportState = 'disconnected' | 'connecting' | 'connected' | 'replaying';

export type BinaryFrameListener = (raw: Uint8Array) => void;
export type StateChangeListener = (state: TransportState, detail?: string) => void;

export interface ISonarTransport {
  readonly state: TransportState;
  connect(url?: string): void;
  disconnect(): void;
  sendBinary(frame: Uint8Array): void;
  onFrame(listener: BinaryFrameListener): () => void;
  onStateChange(listener: StateChangeListener): () => void;
}
