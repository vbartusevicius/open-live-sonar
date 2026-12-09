import { PALETTE_CATALOG, type PaletteMeta } from '../dsp/types.js';
import { SIZE_TIERS_CM, type UiThemeMode } from './theme.js';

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

const ICON_MINUS = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="5" y1="12" x2="19" y2="12"/></svg>`;
const ICON_PLUS = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>`;
const ICON_SCALE = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="16" rx="2"/><line x1="3" y1="10" x2="21" y2="10"/><line x1="3" y1="15" x2="21" y2="15"/><line x1="10" y1="4" x2="10" y2="20"/></svg>`;
const ICON_SLIDERS = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="4" y1="6" x2="20" y2="6"/><circle cx="9" cy="6" r="2.2" fill="currentColor"/><line x1="4" y1="12" x2="20" y2="12"/><circle cx="15" cy="12" r="2.2" fill="currentColor"/><line x1="4" y1="18" x2="20" y2="18"/><circle cx="11" cy="18" r="2.2" fill="currentColor"/></svg>`;
const ICON_GEAR = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.85 1 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>`;
const ICON_CLOSE = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/></svg>`;

// Tier 1: Slim phone-landscape quick dock — only constant fishing controls (Palette & Day/Night moved to Menu).
export function buildDockHtml(rangeM: number): string {
  return `
    <div class="dock-group">
      <button id="dock-rng-dec" class="dock-btn" aria-label="Decrease distance">${ICON_MINUS}</button>
      <div class="dock-readout-wrap">
        <span class="dock-k">Dist</span>
        <span class="dock-readout" id="dock-rng-val">${rangeM} m</span>
      </div>
      <button id="dock-rng-inc" class="dock-btn" aria-label="Increase distance">${ICON_PLUS}</button>
    </div>
    <div class="dock-group">
      <button id="dock-gain-dec" class="dock-btn" aria-label="Decrease gain">${ICON_MINUS}</button>
      <div class="dock-readout-wrap">
        <span class="dock-k">Gain</span>
        <span class="dock-readout" id="dock-gain-val">+0 dB</span>
      </div>
      <button id="dock-gain-inc" class="dock-btn" aria-label="Increase gain">${ICON_PLUS}</button>
    </div>
    <button id="dock-boost" class="dock-pill">Boost</button>
    <button id="dock-depth-shade" class="dock-pill active">Depth</button>
    <button id="dock-legend" class="dock-pill" aria-label="Toggle 2D depth and size scale">${ICON_SCALE}<span>Scale</span></button>
    <button id="dock-rec" class="dock-pill"><span class="rec-dot"></span><span id="dock-rec-lbl">Rec</span></button>
    <div class="dock-sep"></div>
    <button id="dock-tune" class="dock-pill">${ICON_SLIDERS}<span>Menu</span></button>
    <button id="dock-sys" class="dock-pill icon-only" aria-label="System and safety">${ICON_GEAR}</button>
  `;
}

// Tier 2: Slide-over NordicBlue Settings Drawer (2-column compact grid on phone landscape to minimize scroll).
export function buildTuneDrawerHtml(
  pal: PaletteMeta,
  trailsIdx: number,
  themeMode: UiThemeMode,
  minSizeCm: number,
): string {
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
        <button class="tab-btn" data-tab="color">Display</button>
        <button class="tab-btn" data-tab="carrier">Transmitter</button>
      </div>
      <button id="tune-close" class="icon-btn" aria-label="Close menu">${ICON_CLOSE}</button>
    </div>

    <div class="drawer-body">
      <div class="tab-pane active" data-pane="dsp">
        <label class="mfd-slider"><span>Receiver gain <strong id="val-gain">+0 dB</strong></span>
          <input id="dsp-gain" type="range" min="-18" max="24" step="1" value="0" />
        </label>
        <label class="mfd-slider"><span>Echo brightness <strong id="val-cgain">115%</strong></span>
          <input id="dsp-cgain" type="range" min="40" max="200" step="5" value="115" />
        </label>
        <label class="mfd-slider"><span>Background cut <strong id="val-climit">6%</strong></span>
          <input id="dsp-climit" type="range" min="0" max="70" step="2" value="6" />
        </label>
        <label class="mfd-slider"><span>Riverbed clutter cut <strong id="val-clutter">12%</strong></span>
          <input id="dsp-clutter" type="range" min="0" max="100" step="4" value="12" />
        </label>
        <div class="mfd-field"><span>Range compensation (TVG)</span>
          <div class="seg-row" id="seg-tvg">
            ${TVG_STEPS.map((s, i) => `<button class="seg-btn ${i === 2 ? 'active' : ''}" data-tvg="${s.factor}">${s.label}</button>`).join('')}
          </div>
        </div>
        <div class="mfd-field"><span>Noise rejection</span>
          <div class="seg-row" id="seg-nr">
            ${['Off', 'Low', 'Med', 'High'].map((l, i) => `<button class="seg-btn ${i === 2 ? 'active' : ''}" data-nr="${i}">${l}</button>`).join('')}
          </div>
        </div>
        <div class="mfd-field"><span>Target trails</span>
          <div class="seg-row" id="seg-trails">
            ${TRAILS_STEPS.map((s, i) => `<button class="seg-btn ${i === trailsIdx ? 'active' : ''}" data-tidx="${i}">${s.label}</button>`).join('')}
          </div>
        </div>
        <div class="mfd-field"><span>Moving target highlight (MTI)</span>
          <div class="seg-row" id="seg-mti">
            <button class="seg-btn active" data-mti="off">Off</button>
            <button class="seg-btn" data-mti="overlay">Overlay</button>
            <button class="seg-btn" data-mti="only">Only</button>
          </div>
        </div>
      </div>

      <div class="tab-pane" data-pane="color">
        <div class="mfd-field span-full"><span>Appearance (Night / Day White Radar)</span>
          <div class="seg-row" id="seg-theme">
            <button class="seg-btn ${themeMode === 'dark' ? 'active' : ''}" data-theme="dark">Night (Dark)</button>
            <button class="seg-btn ${themeMode === 'light' ? 'active' : ''}" data-theme="light">Day (White)</button>
          </div>
        </div>
        <div class="mfd-field span-full"><span>Radar palette</span>
          <div class="palette-grid">${swatches}</div>
        </div>
        <div class="mfd-field span-full"><span>Color fish size (smaller in gray)</span>
          <div class="seg-row" id="seg-minsize">
            ${SIZE_TIERS_CM.map((cm) => `<button class="seg-btn ${cm === minSizeCm ? 'active' : ''}" data-mincm="${cm}">${cm === 15 ? 'All' : cm === 80 ? '80+' : `≥${cm}`}</button>`).join('')}
          </div>
        </div>
        <div class="mfd-field"><span>Pole tilt target (IMU)</span>
          <div class="seg-row" id="seg-layer">
            <button class="seg-btn" data-layer="surface">Surface</button>
            <button class="seg-btn active" data-layer="mid">Mid</button>
            <button class="seg-btn" data-layer="bottom">Bottom</button>
          </div>
        </div>
        <div class="mfd-row" style="align-self:end">
          <button id="btn-grid" class="mfd-btn active">Grid: On</button>
          <button id="btn-sun-contrast" class="mfd-btn">Sun Punch</button>
        </div>
        <label class="mfd-slider"><span>Head depth <strong id="val-hdepth">0.8 m</strong></span>
          <input id="view-hdepth" type="range" min="2" max="25" step="1" value="8" />
        </label>
        <label class="mfd-slider"><span>Manual river depth <strong id="val-wdepth">1.5 m</strong></span>
          <input id="view-wdepth" type="range" min="8" max="80" step="1" value="15" />
        </label>
        <p class="sys-note span-full">Head &amp; river depth guide the top-right IMU Level/Tilt prompt; depth auto-updates when reported by the head.</p>
      </div>

      <div class="tab-pane" data-pane="carrier">
        <label class="mfd-slider"><span>Transmit power <strong id="val-vpp">100 Vpp</strong></span>
          <input id="ctrl-vpp" type="range" min="50" max="200" step="5" value="100" />
        </label>
        <label class="mfd-slider"><span>Pulse length <strong id="val-burst">16 cyc</strong></span>
          <input id="ctrl-burst" type="range" min="8" max="48" step="4" value="16" />
        </label>
        <label class="mfd-slider"><span>Near-field blanking <strong id="val-blank">0.6 m</strong></span>
          <input id="ctrl-blank" type="range" min="0" max="30" step="2" value="6" />
        </label>
        <div class="mfd-field"><span>Receiver preamp gain</span>
          <div class="seg-row" id="seg-pga">
            <button class="seg-btn active" data-pga="0">1×</button>
            <button class="seg-btn" data-pga="1">2×</button>
            <button class="seg-btn" data-pga="2">4×</button>
            <button class="seg-btn" data-pga="3">8×</button>
            <button class="seg-btn" data-pga="4">16×</button>
          </div>
        </div>
        <div class="mfd-field"><span>Beam focus filter</span>
          <div class="seg-row" id="seg-cf">
            <button class="seg-btn active" data-cf="0">Off</button>
            <button class="seg-btn" data-cf="0.5">0.5</button>
            <button class="seg-btn" data-cf="1.0">1.0</button>
            <button class="seg-btn" data-cf="1.5">1.5</button>
          </div>
        </div>
        <div class="mfd-field"><span>Sidelobe tapering</span>
          <div class="seg-row" id="seg-win">
            <button class="seg-btn" data-win="0">Uniform</button>
            <button class="seg-btn active" data-win="1">Hann</button>
            <button class="seg-btn" data-win="2">Blackman</button>
          </div>
        </div>
        <div class="mfd-row span-full">
          <button id="btn-wf-chirp" class="mfd-btn active">Wideband CHIRP</button>
          <button id="btn-wf-cw" class="mfd-btn">Single-Tone CW</button>
        </div>
      </div>
    </div>

    <div class="drawer-footer-cta">
      <button id="dock-pause" class="mfd-btn">Pause Scan</button>
      <button id="drawer-sys" class="mfd-btn">System &amp; Safety</button>
    </div>
  `;
}

// Tier 3: Full-screen NordicBlue System & Safety view with quiet technical provenance footer.
export function buildSystemModalHtml(): string {
  return `
    <div class="sys-card">
      <div class="sys-topbar">
        <h1>System &amp; Safety</h1>
        <button id="sys-close" class="icon-btn" aria-label="Close settings">${ICON_CLOSE}</button>
      </div>
      <div class="sys-layout">
        <nav class="sys-rail" aria-label="System categories">
          <button class="sys-nav active" data-sec="link">Connection &amp; Safety</button>
          <button class="sys-nav" data-sec="recordings">Recordings</button>
          <button class="sys-nav" data-sec="firmware">Firmware Update</button>
        </nav>
        <div class="sys-content">
          <section class="sys-sec active" data-sec-pane="link">
            <div class="sys-group">
              <h3>Pocket Pod Wi-Fi Bridge</h3>
              <div class="mfd-row">
                <input id="ws-url" class="mfd-input" type="text" value="ws://127.0.0.1:8080" aria-label="Bridge WebSocket URL" />
                <button id="btn-connect" class="mfd-btn active">Connect</button>
                <button id="btn-disconnect" class="mfd-btn">Disconnect</button>
              </div>
              <div class="mfd-row">
                <button id="btn-demo-32" class="mfd-btn">Demo 32ch</button>
                <button id="btn-demo-128" class="mfd-btn">Demo 128ch</button>
              </div>
            </div>
            <div class="sys-group">
              <h3>Head Diagnostics &amp; HV Interlocks</h3>
              <div id="sys-diag" class="diag-list">Waiting for head telemetry...</div>
              <p id="sys-rearm-note" class="sys-note">Verify the head is submerged and dry inside before re-arming high-voltage transmit.</p>
              <div class="mfd-row">
                <button id="btn-rearm" class="mfd-btn danger">Re-arm HV interlock</button>
              </div>
            </div>
          </section>

          <section class="sys-sec" data-sec-pane="recordings">
            <div class="sys-group">
              <h3>Session Capture &amp; Replay</h3>
              <div id="sys-rec-stats" class="sys-note">Idle — 0 pings buffered.</div>
              <div class="mfd-row">
                <button id="btn-rec-sys" class="mfd-btn">Start recording</button>
                <button id="btn-save-rec" class="mfd-btn active">Export capture</button>
                <label class="mfd-btn file-btn">Load replay<input id="replay-file" type="file" /></label>
              </div>
            </div>
          </section>

          <section class="sys-sec" data-sec-pane="firmware">
            <div class="sys-group">
              <h3>Transducer Head Firmware (OTA)</h3>
              <p class="sys-note">Flashes the primary bitstream with per-page checksum verification. The factory recovery image stays write-protected.</p>
              <div class="mfd-row">
                <label class="mfd-btn file-btn">Choose bitstream<input id="ota-file" type="file" accept=".bit,.bin" /></label>
                <button id="btn-ota-flash" class="mfd-btn active">Install update</button>
              </div>
              <div class="ota-bar-wrap"><div id="ota-bar" class="ota-bar"></div></div>
              <div id="ota-status" class="sys-note">Ready. Keep PoE power connected during update.</div>
            </div>
          </section>

          <footer class="prov-footer">
            Protocol FLS1 v1.1 · Capture .fls1 · Primary flash 0x200000 (Golden 0x000000–0x1FFFFF write-protected)
          </footer>
        </div>
      </div>
    </div>
  `;
}
