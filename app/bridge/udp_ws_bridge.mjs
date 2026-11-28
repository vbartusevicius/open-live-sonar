#!/usr/bin/env node
/**
 * Bidirectional UDP <-> WebSocket binary FLS1 bridge.
 * Connects `sim/run_sim.py --udp 127.0.0.1:5120` (or the Stake head) to the browser/Capacitor app.
 */

import dgram from 'node:dgram';
import { fileURLToPath } from 'node:url';
import { WebSocket, WebSocketServer } from 'ws';

export class UdpWsBridge {
  constructor(options = {}) {
    this.udpHost = options.udpHost ?? '0.0.0.0';
    this.udpPort = options.udpPort ?? 5120;
    this.wsHost = options.wsHost ?? '0.0.0.0';
    this.wsPort = options.wsPort ?? 8080;
    this.headHost = options.headHost ?? null;
    this.headPort = options.headPort ?? 5120;
    this.udpSocket = null;
    this.wss = null;
    this.udpToWsCount = 0;
    this.wsToUdpCount = 0;
  }

  async start() {
    this.udpSocket = dgram.createSocket('udp4');
    this.wss = new WebSocketServer({ host: this.wsHost, port: this.wsPort });

    this.udpSocket.on('message', (msg, rinfo) => {
      if (!this.headHost) {
        this.headHost = rinfo.address;
        this.headPort = rinfo.port;
      }
      this.udpToWsCount += 1;
      for (const client of this.wss.clients) {
        if (client.readyState === WebSocket.OPEN) {
          client.send(msg, { binary: true });
        }
      }
    });

    this.wss.on('connection', (ws) => {
      ws.on('message', (data, isBinary) => {
        if (!isBinary || !this.headHost) return;
        const buf = Buffer.isBuffer(data) ? data : Buffer.from(data);
        this.wsToUdpCount += 1;
        this.udpSocket.send(buf, this.headPort, this.headHost);
      });
    });

    await Promise.all([
      new Promise((resolve, reject) => {
        this.udpSocket.once('error', reject);
        this.udpSocket.bind(this.udpPort, this.udpHost, () => {
          this.udpPort = this.udpSocket.address().port;
          resolve();
        });
      }),
      new Promise((resolve, reject) => {
        this.wss.once('error', reject);
        this.wss.once('listening', () => {
          const addr = this.wss.address();
          if (typeof addr === 'object' && addr) this.wsPort = addr.port;
          resolve();
        });
      }),
    ]);

    return { udpPort: this.udpPort, wsPort: this.wsPort };
  }

  async stop() {
    if (this.wss) {
      for (const client of this.wss.clients) {
        client.terminate();
      }
      await new Promise((resolve) => this.wss.close(() => resolve()));
      this.wss = null;
    }
    if (this.udpSocket) {
      await new Promise((resolve) => this.udpSocket.close(() => resolve()));
      this.udpSocket = null;
    }
  }
}

const isMain = process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1];
if (isMain) {
  const udpPort = Number(process.env.FLS_UDP_PORT ?? 5120);
  const wsPort = Number(process.env.FLS_WS_PORT ?? 8080);
  const headHost = process.env.FLS_HEAD_HOST ?? null;
  const headPort = Number(process.env.FLS_HEAD_PORT ?? 5120);
  const bridge = new UdpWsBridge({ udpPort, wsPort, headHost, headPort });
  bridge.start().then(({ udpPort: u, wsPort: w }) => {
    console.log(`FLS1 UDP:${u} <-> WebSocket:${w} bridge listening`);
  });
}
