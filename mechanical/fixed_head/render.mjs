// Labelled pictures of the head: node mechanical/fixed_head/render.mjs OUT_DIR [picture ...]   (needs playwright and three; THREE_DIR = folder of the three package)
import { createRequire } from 'module'; import http from 'http'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const here = path.dirname(fileURLToPath(import.meta.url)), root = path.resolve(here, '../..'), three = process.env.THREE_DIR, out = process.argv[2], only = process.argv.slice(3);
const { chromium } = createRequire(import.meta.url)('playwright'); const type = { '.js': 'text/javascript', '.html': 'text/html', '.glb': 'model/gltf-binary' };
const page0 = `<!doctype html><meta charset=utf8><style>body{margin:0;font-family:Inter,Helvetica,Arial,sans-serif}#w{position:relative}canvas{display:block}svg{position:absolute;inset:0}</style><div id=w></div>
<script type=importmap>{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script><script type=module>import {start} from '/mechanical/fixed_head/views.js'; window.view = await start();</script>`;
const srv = http.createServer((q, s) => {
  const u = decodeURIComponent(q.url.split('?')[0]); if (u === '/') { s.setHeader('content-type', 'text/html'); return s.end(page0); }
  const f = u.startsWith('/three/') ? path.join(three, u.slice(7)) : path.join(root, u); if (!fs.existsSync(f)) { s.statusCode = 404; return s.end(); }
  s.setHeader('content-type', type[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(s);
}).listen(0, '127.0.0.1', async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ deviceScaleFactor: Number(process.env.SCALE || 2), viewport: { width: 1500, height: 1000 } });
  p.on('console', m => /error/i.test(m.type()) && console.log(m.text())); p.on('pageerror', e => console.log(String(e))); await p.goto(`http://127.0.0.1:${srv.address().port}/`); await p.waitForFunction(() => window.view, null, { timeout: 110000 });
  const names = await p.evaluate(() => window.view.names); fs.mkdirSync(out, { recursive: true });
  for (const n of names) { if (only.length && !only.includes(n)) continue; const s = await p.evaluate(x => window.view.show(x), n); await p.setViewportSize({ width: s[0], height: s[1] }); await p.screenshot({ path: path.join(out, n + '.png') }); console.log(n); }
  await b.close(); srv.close();
});
