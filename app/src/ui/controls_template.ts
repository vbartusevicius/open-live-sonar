import { PALETTE_CATALOG, type PaletteMeta } from '../dsp/types.js';

export const TRAILS_STEPS = [
  { label: 'Off', decay: 0.0 },
  { label: 'Short', decay: 0.42 },
  { label: 'Med', decay: 0.68 },
  { label: 'Long', decay: 0.86 },
] as const;

export const TVG_STEPS = [
  { label: 'Off', factor: 0.0 },
  { label: 'Low', factor: 12.0 },
  { label: 'Med', factor: 20.0 },
  { label: 'High', factor: 30.0 },
] as const;

const ICON_SLIDERS = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="4" y1="6" x2="20" y2="6"/><circle cx="9" cy="6" r="2.5" fill="currentColor"/><line x1="4" y1="12" x2="20" y2="12"/><circle cx="15" cy="12" r="2.5" fill="currentColor"/><line x1="4" y1="18" x2="20" y2="18"/><circle cx="11" cy="18" r="2.5" fill="currentColor"/></svg>`;
const ICON_GEAR = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.85 1 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>`;
const ICON_CLOSE = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/></svg>`;

// Tier 1: Minimal native bottom control bar (neutral monochrome surfaces, crisp SVG icons)
export function buildDockHtml(rangeM: number, pal: PaletteMeta): string {
  return `
    <div class="dock-group">
      <button id="dock-rng-dec" class="dock-btn" aria-label="Decrease range">−</button>
      <span class="dock-readout" id="dock-rng-val">${rangeM} m</span>
      <button id="dock-rng-inc" class="dock-btn" aria-label="Increase range">+</button>
    </div>
    <div class="dock-group">
      <button id="dock-gain-dec" class="dock-btn" aria-label="Decrease gain">−</button>
      <span class="dock-readout" id="dock-gain-val">0 dB</span>
      <button id="dock-gain-inc" class="dock-btn" aria-label="Increase gain">+</button>
    </div>
    <button id="dock-palette" class="dock-pill"><span class="swatch-dot" id="dock-pal-dot" style="background:${pal.stops[3]}"></span><span id="dock-pal-lbl">${pal.shortName}</span></button>
    <button id="dock-boost" class="dock-pill">Boost</button>
    <button id="dock-pause" class="dock-pill">Pause</button>
    <button id="dock-rec" class="dock-pill"><span class="rec-dot"></span><span id="dock-rec-lbl">Rec</span></button>
    <div class="dock-sep"></div>
    <button id="dock-tune" class="dock-pill">${ICON_SLIDERS}<span>Tune</span></button>
    <button id="dock-sys" class="dock-pill" aria-label="System settings">${ICON_GEAR}</button>
  `;
}

// Tier 2: Non-modal flat dark-surface Live Tuning sheet (DSP / Color / Carrier)
export function buildTuneDrawerHtml(pal: PaletteMeta, trailsIdx: number): string {
  const swatches = PALETTE_CATALOG.map(
    (p) => `
      <button class="palette-card ${p.id === pal.id ? 'active' : ''}" data-pal="${p.id}">
        <span class="palette-bar" style="background:linear-gradient(90deg, ${p.stops.join(',')})"></span>
        <span>${p.name}</span>
      </button>`,
  ).join('');

  return `
    <div class="drawer-header">
      <div class="tab-bar">
        <button class="tab-btn active" data-tab="dsp">DSP</button>
        <button class="tab-btn" data-tab="color">Color</button>
        <button class="tab-btn" data-tab="carrier">Carrier</button>
      </div>
      <button id="tune-close" class="icon-btn" aria-label="Close">${ICON_CLOSE}</button>
    </div>

    <div class="drawer-body">
      <div class="tab-pane active" data-pane="dsp">
        <label class="mfd-slider"><span>Gain <strong id="val-gain">0 dB</strong></span>
          <input id="dsp-gain" type="range" min="-18" max="24" step="1" value="0" />
        </label>
        <label class="mfd-slider"><span>Color gain <strong id="val-cgain">115%</strong></span>
          <input id="dsp-cgain" type="range" min="40" max="200" step="5" value="115" />
        </label>
        <label class="mfd-slider"><span>Color limit <strong id="val-climit">6%</strong></span>
          <input id="dsp-climit" type="range" min="0" max="70" step="2" value="6" />
        </label>
        <div class="mfd-field"><span>TVG</span>
          <div class="seg-row" id="seg-tvg">
            ${TVG_STEPS.map((s, i) => `<button class="seg-btn ${i === 2 ? 'active' : ''}" data-tvg="${s.factor}">${s.label}</button>`).join('')}
          </div>
        </div>
        <div class="mfd-field"><span>Noise reject</span>
          <div class="seg-row" id="seg-nr">
            ${['Off', 'Low', 'Med', 'High'].map((l, i) => `<button class="seg-btn ${i === 2 ? 'active' : ''}" data-nr="${i}">${l}</button>`).join('')}
          </div>
        </div>
        <label class="mfd-slider"><span>Bottom clutter <strong id="val-clutter">12%</strong></span>
          <input id="dsp-clutter" type="range" min="0" max="100" step="4" value="12" />
        </label>
        <div class="mfd-field"><span>Trails</span>
          <div class="seg-row" id="seg-trails">
            ${TRAILS_STEPS.map((s, i) => `<button class="seg-btn ${i === trailsIdx ? 'active' : ''}" data-tidx="${i}">${s.label}</button>`).join('')}
          </div>
        </div>
        <div class="mfd-field"><span>Motion highlight (MTI)</span>
          <div class="seg-row" id="seg-mti">
            <button class="seg-btn active" data-mti="off">Off</button>
            <button class="seg-btn" data-mti="overlay">Overlay</button>
            <button class="seg-btn" data-mti="only">Only</button>
          </div>
        </div>
      </div>

      <div class="tab-pane" data-pane="color">
        <div class="mfd-field"><span>Palette</span>
          <div class="palette-grid">${swatches}</div>
        </div>
        <div class="mfd-field"><span>Tilt target layer</span>
          <div class="seg-row" id="seg-layer">
            <button class="seg-btn" data-layer="surface">Surface</button>
            <button class="seg-btn active" data-layer="mid">Mid</button>
            <button class="seg-btn" data-layer="bottom">Bottom</button>
          </div>
        </div>
        <label class="mfd-slider"><span>Transducer depth <strong id="val-hdepth">0.8 m</strong></span>
          <input id="view-hdepth" type="range" min="2" max="25" step="1" value="8" />
        </label>
        <label class="mfd-slider"><span>Water depth <strong id="val-wdepth">1.5 m</strong></span>
          <input id="view-wdepth" type="range" min="8" max="80" step="1" value="15" />
        </label>
        <div class="mfd-row">
          <button id="btn-grid" class="mfd-btn active">Grid: On</button>
          <button id="btn-boost" class="mfd-btn">Target boost: Off</button>
        </div>
      </div>

      <div class="tab-pane" data-pane="carrier">
        <label class="mfd-slider"><span>TX drive <strong id="val-vpp">100 Vpp</strong></span>
          <input id="ctrl-vpp" type="range" min="50" max="200" step="5" value="100" />
        </label>
        <div class="mfd-field"><span>ADC hardware PGA</span>
          <div class="seg-row" id="seg-pga">
            <button class="seg-btn active" data-pga="0">1×</button>
            <button class="seg-btn" data-pga="1">2×</button>
            <button class="seg-btn" data-pga="2">4×</button>
            <button class="seg-btn" data-pga="3">8×</button>
            <button class="seg-btn" data-pga="4">16×</button>
          </div>
        </div>
        <div class="mfd-field"><span>Coherence filter (CF)</span>
          <div class="seg-row" id="seg-cf">
            <button class="seg-btn active" data-cf="0">Off</button>
            <button class="seg-btn" data-cf="0.5">0.5</button>
            <button class="seg-btn" data-cf="1.0">1.0</button>
            <button class="seg-btn" data-cf="1.5">1.5</button>
          </div>
        </div>
        <div class="mfd-field"><span>Apodization window</span>
          <div class="seg-row" id="seg-win">
            <button class="seg-btn" data-win="0">Uniform</button>
            <button class="seg-btn active" data-win="1">Hann</button>
            <button class="seg-btn" data-win="2">Blackman</button>
          </div>
        </div>
        <label class="mfd-slider"><span>TX pulse width <strong id="val-burst">16 cyc</strong></span>
          <input id="ctrl-burst" type="range" min="8" max="48" step="4" value="16" />
        </label>
        <label class="mfd-slider"><span>Near-field blanking <strong id="val-blank">0.6 m</strong></span>
          <input id="ctrl-blank" type="range" min="0" max="30" step="2" value="6" />
        </label>
        <div class="mfd-row">
          <button id="btn-wf-chirp" class="mfd-btn active">CHIRP</button>
          <button id="btn-wf-cw" class="mfd-btn">CW</button>
        </div>
      </div>
    </div>
  `;
}

// Tier 3: Native Android / Material 3 flat System view with plain X close button
export function buildSystemModalHtml(): string {
  return `
    <div class="sys-card">
      <div class="sys-topbar">
        <h1>Settings</h1>
        <button id="sys-close" class="icon-btn" aria-label="Close settings">${ICON_CLOSE}</button>
      </div>
      <div class="sys-layout">
        <nav class="sys-rail" aria-label="Settings categories">
          <button class="sys-nav active" data-sec="link">Connection</button>
          <button class="sys-nav" data-sec="recordings">Recordings</button>
          <button class="sys-nav" data-sec="firmware">Firmware</button>
        </nav>
        <div class="sys-content">
          <section class="sys-sec active" data-sec-pane="link">
            <div class="sys-group">
              <h3>Pocket Pod Wi-Fi / Bridge</h3>
              <div class="mfd-row">
                <input id="ws-url" class="mfd-input" type="text" value="ws://127.0.0.1:8080" aria-label="WebSocket URL" />
                <button id="btn-connect" class="mfd-btn active">Connect</button>
                <button id="btn-disconnect" class="mfd-btn">Disconnect</button>
              </div>
              <div class="mfd-row">
                <button id="btn-demo-32" class="mfd-btn">Demo 32ch</button>
                <button id="btn-demo-128" class="mfd-btn">Demo 128ch</button>
              </div>
            </div>
            <div class="sys-group">
              <h3>Head diagnostics</h3>
              <div id="sys-diag" class="diag-list">Waiting for telemetry...</div>
              <div class="mfd-row">
                <button id="btn-rearm" class="mfd-btn danger">Re-arm HV interlock</button>
              </div>
            </div>
          </section>

          <section class="sys-sec" data-sec-pane="recordings">
            <div class="sys-group">
              <h3>Session capture (.fls1)</h3>
              <div id="sys-rec-stats" class="sys-note">Idle — 0 frames buffered.</div>
              <div class="mfd-row">
                <button id="btn-rec-sys" class="mfd-btn">Start recording</button>
                <button id="btn-save-rec" class="mfd-btn active">Save .fls1</button>
                <label class="mfd-btn file-btn">Load replay<input id="replay-file" type="file" /></label>
              </div>
            </div>
          </section>

          <section class="sys-sec" data-sec-pane="firmware">
            <div class="sys-group">
              <h3>Head FPGA update (OTA)</h3>
              <p class="sys-note">Writes primary flash slot (<code>0x200000</code>) with per-page ACK retries and CRC32 check. Golden fallback (<code>0x000000–0x1FFFFF</code>) stays write-protected.</p>
              <div class="mfd-row">
                <label class="mfd-btn file-btn">Choose .bit<input id="ota-file" type="file" accept=".bit,.bin" /></label>
                <button id="btn-ota-flash" class="mfd-btn active">Flash update</button>
              </div>
              <div class="ota-bar-wrap"><div id="ota-bar" class="ota-bar"></div></div>
              <div id="ota-status" class="sys-note">Ready. Keep PoE power connected while flashing.</div>
            </div>
          </section>
        </div>
      </div>
    </div>
  `;
}
