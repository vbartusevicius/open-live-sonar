import { PALETTE_CATALOG, type PaletteMeta } from '../dsp/types.js';
import { type SonarOrientationMode } from './imu_guidance.js';
import { type UiThemeMode } from './theme.js';

export type ViewModeSelection = 'auto' | SonarOrientationMode;
export type WaterClarityPreset = 'clear' | 'river' | 'murky';

export const WATER_CLARITY_PRESETS: Record<
  WaterClarityPreset,
  { colorGain: number; colorLimit: number; clutterSuppression: number; noiseReject: number; cfExponent: number }
> = {
  clear: { colorGain: 1.05, colorLimit: 0.04, clutterSuppression: 0.08, noiseReject: 1, cfExponent: 0.0 },
  river: { colorGain: 1.15, colorLimit: 0.06, clutterSuppression: 0.20, noiseReject: 2, cfExponent: 0.0 },
  murky: { colorGain: 1.50, colorLimit: 0.14, clutterSuppression: 0.44, noiseReject: 3, cfExponent: 0.5 },
};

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

const ICON_MINUS = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="5" y1="12" x2="19" y2="12"/></svg>`;
const ICON_PLUS = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>`;
const ICON_CLOSE = `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="6" y1="6" x2="18" y2="18"/><line x1="18" y1="6" x2="6" y2="18"/></svg>`;
export const ICON_SUN = `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>`;
export const ICON_MOON = `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>`;

export function formatSizeShort(cm: number): string {
  if (cm <= 15) return 'All';
  if (cm >= 80) return '80+';
  return `≥${cm}`;
}

// Tier 1: Two-Thumb Split bottom clusters (Left = Dist + 2-in-1 Scale | Right = Gain + Pause + Rec + Tune).
export function buildDockHtml(rangeM: number, minSizeCm: number): string {
  return `
    <div class="thumb-cluster">
      <div class="d-grp">
        <button id="dock-rng-dec" class="d-step" aria-label="Decrease distance">${ICON_MINUS}</button>
        <div class="d-val">
          <small>Dist</small>
          <b class="mono" id="dock-rng-val">${rangeM} m</b>
        </div>
        <button id="dock-rng-inc" class="d-step" aria-label="Increase distance">${ICON_PLUS}</button>
      </div>
      <button id="dock-legend" class="d-pill active" aria-label="Toggle depth and size scale">
        <span id="dock-scale-swatch" class="scale-mini-bar"></span>
        <span id="dock-scale-lbl" class="mono">${formatSizeShort(minSizeCm)}</span>
      </button>
    </div>

    <div class="thumb-cluster">
      <div class="d-grp">
        <button id="dock-gain-dec" class="d-step" aria-label="Decrease gain">${ICON_MINUS}</button>
        <div class="d-val">
          <small>Gain</small>
          <b class="mono" id="dock-gain-val">+0 dB</b>
        </div>
        <button id="dock-gain-inc" class="d-step" aria-label="Increase gain">${ICON_PLUS}</button>
      </div>
      <button id="dock-pause" class="d-pill">Pause</button>
      <button id="dock-rec" class="d-pill icon-only" aria-label="Toggle recording"><span class="rec-dot"></span></button>
      <button id="dock-tune" class="d-pill">Tune</button>
    </div>
  `;
}

// Tier 2: D2 Compact Tabbed Live Tuning Drawer (ONLY live-radar controls + Sun/Moon & Setup footer).
export function buildTuneDrawerHtml(
  pal: PaletteMeta,
  trailsIdx: number,
  themeMode: UiThemeMode,
  viewMode: ViewModeSelection,
): string {
  const swatches = PALETTE_CATALOG.map(
    (p) => `
      <button type="button" class="pal-chip ${p.id === pal.id ? 'active' : ''}" data-pal="${p.id}">
        <span class="pal-bar" style="background:linear-gradient(90deg, ${p.stops.join(',')})"></span>
        <span>${p.name}</span>
      </button>`,
  ).join('');
  const isDay = themeMode === 'light';

  return `
    <div class="d2-hd">
      <div class="c-seg" style="flex:1">
        <button type="button" class="tab-btn active" data-tab="image">Sonar Image</button>
        <button type="button" class="tab-btn" data-tab="display">Display</button>
      </div>
      <button id="tune-close" class="panel-close" aria-label="Close tuning drawer">${ICON_CLOSE}</button>
    </div>

    <div class="d2-body">
      <div class="tab-pane active" data-pane="image">
        <div>
          <span class="lbl-k">Water Clarity Preset</span>
          <div class="c-seg" id="seg-clarity" style="margin-top:4px">
            <button type="button" class="seg-btn" data-clarity="clear">Clear</button>
            <button type="button" class="seg-btn active" data-clarity="river">River</button>
            <button type="button" class="seg-btn" data-clarity="murky">Murky</button>
          </div>
        </div>
        <label class="c-slider">
          <span class="c-slider-hd"><span>Riverbed Clutter Cut</span><strong class="mono" id="val-clutter">20%</strong></span>
          <input id="dsp-clutter" type="range" min="0" max="100" step="4" value="20" style="--pct:20%" />
        </label>
        <label class="c-slider">
          <span class="c-slider-hd"><span>Echo Brightness</span><strong class="mono" id="val-cgain">115%</strong></span>
          <input id="dsp-cgain" type="range" min="40" max="200" step="5" value="115" style="--pct:47%" />
        </label>
        <label class="c-slider">
          <span class="c-slider-hd"><span>Background Cut</span><strong class="mono" id="val-climit">6%</strong></span>
          <input id="dsp-climit" type="range" min="0" max="70" step="2" value="6" style="--pct:9%" />
        </label>
        <div>
          <span class="lbl-k">Depth Balance (TVG)</span>
          <div class="c-seg" id="seg-tvg" style="margin-top:4px">
            ${TVG_STEPS.map((s, i) => `<button type="button" class="seg-btn ${i === 2 ? 'active' : ''}" data-tvg="${s.factor}">${s.label}</button>`).join('')}
          </div>
        </div>
        <div>
          <span class="lbl-k">Noise Rejection</span>
          <div class="c-seg" id="seg-nr" style="margin-top:4px">
            ${['Off', 'Low', 'Med', 'High'].map((l, i) => `<button type="button" class="seg-btn ${i === 2 ? 'active' : ''}" data-nr="${i}">${l}</button>`).join('')}
          </div>
        </div>
        <div>
          <span class="lbl-k">Swim Trails</span>
          <div class="c-seg" id="seg-trails" style="margin-top:4px">
            ${TRAILS_STEPS.map((s, i) => `<button type="button" class="seg-btn ${i === trailsIdx ? 'active' : ''}" data-tidx="${i}">${s.label}</button>`).join('')}
          </div>
        </div>
        <div>
          <span class="lbl-k">Moving Fish (MTI)</span>
          <div class="c-seg" id="seg-mti" style="margin-top:4px">
            <button type="button" class="seg-btn active" data-mti="off">Off</button>
            <button type="button" class="seg-btn" data-mti="overlay">Highlight</button>
            <button type="button" class="seg-btn" data-mti="only">Moving Only</button>
          </div>
        </div>
      </div>

      <div class="tab-pane" data-pane="display">
        <div>
          <span class="lbl-k">View Mode (IMU Auto or Manual)</span>
          <div class="c-seg" id="seg-vmode" style="margin-top:4px">
            ${(
              [
                ['auto', 'Auto'],
                ['perspective', 'Persp'],
                ['forward', 'Fwd'],
                ['down', 'Down'],
              ] as const
            )
              .map(
                ([v, lbl]) =>
                  `<button type="button" class="seg-btn ${viewMode === v ? 'active' : ''}" data-vmode="${v}">${lbl}</button>`,
              )
              .join('')}
          </div>
        </div>
        <div>
          <span class="lbl-k">Radar Palette</span>
          <div class="pal-row" style="margin-top:4px">${swatches}</div>
        </div>
        <div>
          <span class="lbl-k">Pole Aim Target (Tilt Guide)</span>
          <div class="c-seg" id="seg-layer" style="margin-top:4px">
            <button type="button" class="seg-btn" data-layer="surface">Surface</button>
            <button type="button" class="seg-btn active" data-layer="mid">Mid</button>
            <button type="button" class="seg-btn" data-layer="bottom">Bottom</button>
          </div>
        </div>
        <div class="sw-row">
          <span>2D Depth Coloring<small>Hue = depth, brightness = size</small></span>
          <button id="sw-depth" type="button" class="sw-btn on" aria-pressed="true"><i></i></button>
        </div>
        <div class="sw-row">
          <span>Polar Range Grid<small>Distance rings &amp; bearing ticks</small></span>
          <button id="sw-grid" type="button" class="sw-btn on" aria-pressed="true"><i></i></button>
        </div>
        <div class="sw-row">
          <span>Sunlight Contrast Punch<small>Extra echo boost for bright glare</small></span>
          <button id="sw-sun" type="button" class="sw-btn" aria-pressed="false"><i></i></button>
        </div>
      </div>
    </div>

    <div class="d2-foot">
      <button id="drawer-theme" type="button" class="c-btn" title="Switch Night Dark / Day White Radar">
        ${isDay ? ICON_MOON : ICON_SUN}<span>${isDay ? 'Night' : 'Day'}</span>
      </button>
      <button id="drawer-sys" type="button" class="c-btn">Setup &amp; System →</button>
    </div>
  `;
}

// Tier 3: Full-Screen Setup & System Console (Non-live config: Safety, Install, TX/FPGA, Recordings, OTA).
export function buildSystemModalHtml(): string {
  return `
    <div class="setup-topbar">
      <h1>Setup &amp; System <span class="mono" style="font-size:11px;color:var(--ink-muted)">Non-Live Config</span></h1>
      <button id="sys-close" type="button" class="c-btn active">← Back to Live Sonar</button>
    </div>
    <div class="setup-body">
      <nav class="setup-rail" aria-label="Setup categories">
        <button type="button" class="setup-nav active" data-sec="safety">Safety &amp; Link</button>
        <button type="button" class="setup-nav" data-sec="install">Head &amp; Mount</button>
        <button type="button" class="setup-nav" data-sec="fpga">Transmitter / FPGA</button>
        <button type="button" class="setup-nav" data-sec="recordings">Recordings</button>
        <button type="button" class="setup-nav" data-sec="firmware">Firmware OTA</button>
      </nav>
      <div class="setup-content">
        <section class="setup-sec active" data-sec-pane="safety">
          <div id="sys-banner" class="status-banner ok">Waiting for head telemetry...</div>
          <div class="setup-grid">
            <div class="setup-card">
              <span class="lbl-k">Pocket Pod Wi-Fi Bridge</span>
              <div class="mfd-row">
                <input id="ws-url" class="mfd-input" type="text" value="ws://127.0.0.1:8080" aria-label="Bridge WebSocket URL" />
                <button id="btn-connect" type="button" class="c-btn active">Connect</button>
                <button id="btn-disconnect" type="button" class="c-btn">Disconnect</button>
              </div>
              <div class="mfd-row">
                <button id="btn-demo-32" type="button" class="c-btn" style="flex:1">Dry Practice 32ch</button>
                <button id="btn-demo-128" type="button" class="c-btn" style="flex:1">Dry Practice 128ch</button>
              </div>
            </div>
            <div class="setup-card">
              <span class="lbl-k">Head Diagnostics &amp; HV Interlocks</span>
              <div id="sys-diag" class="diag-list">Waiting for head telemetry...</div>
              <p id="sys-rearm-note" class="sys-note">Verify the head is submerged and dry inside before re-arming high-voltage transmit.</p>
              <button id="btn-rearm" type="button" class="c-btn danger">Re-arm HV Interlock</button>
            </div>
          </div>
        </section>

        <section class="setup-sec" data-sec-pane="install">
          <div class="setup-grid">
            <div class="setup-card">
              <span class="lbl-k">Stake / Pole Geometry</span>
              <label class="c-slider">
                <span class="c-slider-hd"><span>Head Depth Below Surface</span><strong class="mono" id="val-hdepth">0.8 m</strong></span>
                <input id="view-hdepth" type="range" min="2" max="25" step="1" value="8" style="--pct:26%" />
              </label>
              <label class="c-slider">
                <span class="c-slider-hd"><span>Manual River Depth Override</span><strong class="mono" id="val-wdepth">1.5 m</strong></span>
                <input id="view-wdepth" type="range" min="8" max="80" step="1" value="15" style="--pct:10%" />
              </label>
              <p class="sys-note">Guides the top-left Scan slice &amp; top-right IMU tilt prompt; auto-updates when reported by the head.</p>
            </div>
            <div class="setup-card">
              <span class="lbl-k">Orientation &amp; Water Speed</span>
              <div id="sys-imu-diag" class="diag-list">Waiting for IMU...</div>
            </div>
          </div>
        </section>

        <section class="setup-sec" data-sec-pane="fpga">
          <div class="setup-grid">
            <div class="setup-card">
              <span class="lbl-k">Acoustic Transmitter</span>
              <label class="c-slider">
                <span class="c-slider-hd"><span>Transmit Power</span><strong class="mono" id="val-vpp">100 Vpp</strong></span>
                <input id="ctrl-vpp" type="range" min="50" max="200" step="5" value="100" style="--pct:33%" />
              </label>
              <label class="c-slider">
                <span class="c-slider-hd"><span>Pulse Length</span><strong class="mono" id="val-burst">16 cyc</strong></span>
                <input id="ctrl-burst" type="range" min="8" max="48" step="4" value="16" style="--pct:20%" />
              </label>
              <label class="c-slider">
                <span class="c-slider-hd"><span>Near-Field Blanking</span><strong class="mono" id="val-blank">0.6 m</strong></span>
                <input id="ctrl-blank" type="range" min="0" max="30" step="2" value="6" style="--pct:20%" />
              </label>
              <div class="mfd-row">
                <button id="btn-wf-chirp" type="button" class="c-btn active" style="flex:1">Wideband CHIRP</button>
                <button id="btn-wf-cw" type="button" class="c-btn" style="flex:1">Single-Tone CW</button>
              </div>
            </div>
            <div class="setup-card">
              <span class="lbl-k">Receiver &amp; Beamformer</span>
              <div>
                <span class="lbl-k">Preamp Gain (PGA)</span>
                <div class="c-seg" id="seg-pga" style="margin-top:4px">
                  <button type="button" class="seg-btn active" data-pga="0">1×</button>
                  <button type="button" class="seg-btn" data-pga="1">2×</button>
                  <button type="button" class="seg-btn" data-pga="2">4×</button>
                  <button type="button" class="seg-btn" data-pga="3">8×</button>
                  <button type="button" class="seg-btn" data-pga="4">16×</button>
                </div>
              </div>
              <div>
                <span class="lbl-k">Beam Focus (CF)</span>
                <div class="c-seg" id="seg-cf" style="margin-top:4px">
                  <button type="button" class="seg-btn active" data-cf="0">Off</button>
                  <button type="button" class="seg-btn" data-cf="0.5">0.5</button>
                  <button type="button" class="seg-btn" data-cf="1.0">1.0</button>
                  <button type="button" class="seg-btn" data-cf="1.5">1.5</button>
                </div>
              </div>
              <div>
                <span class="lbl-k">Sidelobe Window</span>
                <div class="c-seg" id="seg-win" style="margin-top:4px">
                  <button type="button" class="seg-btn" data-win="0">Uniform</button>
                  <button type="button" class="seg-btn active" data-win="1">Hann</button>
                  <button type="button" class="seg-btn" data-win="2">Blackman</button>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section class="setup-sec" data-sec-pane="recordings">
          <div class="setup-card">
            <span class="lbl-k">Session Capture &amp; Offline Replay</span>
            <div id="sys-rec-stats" class="sys-note">Idle — 0 pings buffered.</div>
            <div class="mfd-row">
              <button id="btn-rec-sys" type="button" class="c-btn">Start Recording</button>
              <button id="btn-save-rec" type="button" class="c-btn active">Export .fls1 Capture</button>
              <label class="c-btn file-btn">Load Replay<input id="replay-file" type="file" /></label>
            </div>
          </div>
        </section>

        <section class="setup-sec" data-sec-pane="firmware">
          <div class="setup-card">
            <span class="lbl-k">Transducer Head Firmware (OTA)</span>
            <p class="sys-note">Flashes primary bitstream with per-page checksum verification. Golden recovery stays write-protected.</p>
            <div class="mfd-row">
              <label class="c-btn file-btn">Choose Bitstream<input id="ota-file" type="file" accept=".bit,.bin" /></label>
              <button id="btn-ota-flash" type="button" class="c-btn active">Install Update</button>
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
  `;
}
