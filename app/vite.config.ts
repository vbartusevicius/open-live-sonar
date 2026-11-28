import path from 'node:path';
import fs from 'node:fs';
import { defineConfig } from 'vite';

const wasmDir = path.resolve(__dirname, '../build/dsp-wasm');

function serveDspWasmPlugin() {
  return {
    name: 'fls-dsp-wasm-assets',
    configureServer(server: { middlewares: { use: (path: string, fn: (req: unknown, res: { setHeader: (k: string, v: string) => void; end: (b: Buffer) => void }, next: () => void) => void) => void } }) {
      server.middlewares.use('/wasm', (req, res, next) => {
        const url = (req as { url?: string }).url ?? '';
        const clean = url.replace(/^\/+/, '').split('?')[0];
        const filePath = path.join(wasmDir, clean);
        if (fs.existsSync(filePath) && fs.statSync(filePath).isFile()) {
          const mime = clean.endsWith('.wasm') ? 'application/wasm' : 'application/javascript';
          res.setHeader('Content-Type', mime);
          res.end(fs.readFileSync(filePath));
          return;
        }
        next();
      });
    },
    closeBundle() {
      const outWasm = path.resolve(__dirname, '../build/app/dist/wasm');
      if (!fs.existsSync(wasmDir)) return;
      fs.mkdirSync(outWasm, { recursive: true });
      for (const name of ['fls_dsp.mjs', 'fls_dsp.wasm']) {
        const src = path.join(wasmDir, name);
        if (fs.existsSync(src)) {
          fs.copyFileSync(src, path.join(outWasm, name));
        }
      }
    },
  };
}

export default defineConfig({
  root: __dirname,
  base: './',
  plugins: [serveDspWasmPlugin()],
  build: {
    outDir: path.resolve(__dirname, '../build/app/dist'),
    emptyOutDir: true,
    target: 'es2022',
    sourcemap: true,
  },
  server: {
    host: '0.0.0.0',
    port: 5173,
    fs: {
      allow: [__dirname, wasmDir],
    },
  },
  test: {
    environment: 'node',
    include: ['tests/**/*.test.ts'],
    testTimeout: 30000,
  },
});
