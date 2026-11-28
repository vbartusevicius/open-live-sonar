export interface UdpWsBridgeOptions {
  udpHost?: string;
  udpPort?: number;
  wsHost?: string;
  wsPort?: number;
  headHost?: string | null;
  headPort?: number;
}

export class UdpWsBridge {
  udpToWsCount: number;
  wsToUdpCount: number;
  constructor(options?: UdpWsBridgeOptions);
  start(): Promise<{ udpPort: number; wsPort: number }>;
  stop(): Promise<void>;
}
