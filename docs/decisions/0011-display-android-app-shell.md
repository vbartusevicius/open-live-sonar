# 0011. Display: one web codebase, shipped as an Android app shell

- Status: Accepted (consolidated with 0007)
- Date: 2026-11-15
- Gate: G0 (protocol), G2 (live tank image)

## Context

Serving a browser-only PWA directly from a local AP (`192.168.x.x` plain HTTP) runs into browser limits: service workers
(PWA install) and WebGPU need a secure context, and an HTTPS-hosted page may not open `ws://` to a local IP (mixed
content / private-network access rules). Phones also drop or deprioritise Wi-Fi networks without internet. All
commercial sonars lock displays to proprietary MFDs (`competitive-analysis.md` G-1); the owner prefers an Android phone
or tablet over a documented open binary protocol (`docs/protocol.md`, with a Python reader in `tools/`).

## Decision

- One TypeScript UI codebase (WebGL2 rendering, `dsp/` core compiled to WebAssembly).
- Shipped first as an **Android app via Capacitor** (Android phone or tablet, sideloaded APK built in CI). It binds
  to the puck's Wi-Fi without internet, writes recordings to app storage and keeps the screen on.
- The same build runs in a desktop browser against the simulator or a recording (development, replay).
- iOS is P2 (needs an Apple developer account for persistent installs).
- The binary protocol and its Python reader stay as in 0007 (`docs/protocol.md`), so third-party clients remain
  possible.
