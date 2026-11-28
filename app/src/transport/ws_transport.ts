import { type IOtaExchangeTransport } from '../control/ota_uploader.js';
import {
  type BinaryFrameListener,
  type ISonarTransport,
  type StateChangeListener,
  type TransportState,
} from './interfaces.js';

export interface WebSocketLike {
  binaryType: string;
  readonly readyState: number;
  send(data: Uint8Array): void;
  close(): void;
  onopen: (() => void) | null;
  onclose: (() => void) | null;
  onerror: (() => void) | null;
  onmessage: ((ev: { data: ArrayBuffer | Uint8Array }) => void) | null;
}

export type WebSocketFactory = (url: string) => WebSocketLike;

const WS_OPEN = 1;

// WebSocket binary FLS1 transport with auto-reconnect and request/response exchange for OTA_CMD.
export class WebSocketSonarTransport implements ISonarTransport, IOtaExchangeTransport {
  private readonly wsFactory: WebSocketFactory;
  private readonly frameListeners = new Set<BinaryFrameListener>();
  private readonly stateListeners = new Set<StateChangeListener>();
  private readonly reconnectDelayMs: number;
  private ws: WebSocketLike | null = null;
  private url = 'ws://127.0.0.1:8080';
  private _state: TransportState = 'disconnected';
  private shouldReconnect = false;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;

  constructor(wsFactory?: WebSocketFactory, reconnectDelayMs = 1500) {
    this.wsFactory =
      wsFactory ?? ((targetUrl) => new WebSocket(targetUrl) as unknown as WebSocketLike);
    this.reconnectDelayMs = reconnectDelayMs;
  }

  get state(): TransportState {
    return this._state;
  }

  connect(url?: string): void {
    if (url) this.url = url;
    this.shouldReconnect = true;
    this.clearReconnect();
    this.openSocket();
  }

  disconnect(): void {
    this.shouldReconnect = false;
    this.clearReconnect();
    if (this.ws) {
      this.ws.onclose = null;
      this.ws.close();
      this.ws = null;
    }
    this.setState('disconnected');
  }

  sendBinary(frame: Uint8Array): void {
    if (this.ws && this.ws.readyState === WS_OPEN) {
      this.ws.send(frame);
    }
  }

  async exchange(packet: Uint8Array, timeoutMs: number): Promise<Uint8Array | null> {
    if (!this.ws || this.ws.readyState !== WS_OPEN) {
      return null;
    }
    return new Promise<Uint8Array | null>((resolve) => {
      let settled = false;
      const timer = setTimeout(() => {
        if (settled) return;
        settled = true;
        unsub();
        resolve(null);
      }, timeoutMs);

      const unsub = this.onFrame((raw) => {
        // Match ACK (0x0006) or ERROR (0x0007) frames without blocking live telemetry
        if (raw.byteLength >= 8) {
          const msgType = raw[6] | (raw[7] << 8);
          if (msgType === 0x0006 || msgType === 0x0007) {
            if (settled) return;
            settled = true;
            clearTimeout(timer);
            unsub();
            resolve(raw);
          }
        }
      });

      this.sendBinary(packet);
    });
  }

  onFrame(listener: BinaryFrameListener): () => void {
    this.frameListeners.add(listener);
    return () => this.frameListeners.delete(listener);
  }

  onStateChange(listener: StateChangeListener): () => void {
    this.stateListeners.add(listener);
    return () => this.stateListeners.delete(listener);
  }

  private openSocket(): void {
    if (this.ws) {
      this.ws.onclose = null;
      this.ws.close();
    }
    this.setState('connecting', this.url);
    const sock = this.wsFactory(this.url);
    sock.binaryType = 'arraybuffer';
    this.ws = sock;

    sock.onopen = () => this.setState('connected', this.url);
    sock.onerror = () => this.setState('disconnected', `Error connecting to ${this.url}`);
    sock.onclose = () => {
      this.setState('disconnected', this.url);
      if (this.shouldReconnect) {
        this.reconnectTimer = setTimeout(() => this.openSocket(), this.reconnectDelayMs);
      }
    };
    sock.onmessage = (ev) => {
      const bytes = ev.data instanceof Uint8Array ? ev.data : new Uint8Array(ev.data);
      for (const listener of this.frameListeners) {
        listener(bytes);
      }
    };
  }

  private clearReconnect(): void {
    if (this.reconnectTimer !== null) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
  }

  private setState(next: TransportState, detail?: string): void {
    this._state = next;
    for (const listener of this.stateListeners) {
      listener(next, detail);
    }
  }
}
