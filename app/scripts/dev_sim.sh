#!/usr/bin/env bash
set -euo pipefail

# One-command dev emulator: C++20 sim/ -> FLS1 UDP -> WebSocket bridge -> WebGL2/WASM App preview.
# Usage: bash app/scripts/dev_sim.sh [32|128] [neris-fish|gate-g0]
CHANNELS="${1:-128}"
SCENARIO="${2:-neris-fish}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

docker compose -f "$ROOT/docker-compose.yml" run --rm -T \
  -p 5173:5173 -p 8080:8080 app "
  set -euo pipefail
  cmake -S dsp -B build/dsp-app -DCMAKE_BUILD_TYPE=Release > /dev/null
  cmake --build build/dsp-app -j > /dev/null
  emcmake cmake -S dsp -B build/dsp-wasm -DCMAKE_BUILD_TYPE=Release > /dev/null
  cmake --build build/dsp-wasm -j > /dev/null
  cd app
  [ -d node_modules ] || npm ci --no-audit --no-fund > /dev/null
  FLS_UDP_PORT=5120 FLS_WS_PORT=8080 node bridge/udp_ws_bridge.mjs &
  npx vite --host 0.0.0.0 --port 5173 &
  sleep 2
  echo 'Live preview ready: http://127.0.0.1:5173/?ws=ws://127.0.0.1:8080'
  FLS_DSP_SIM_BIN=/work/build/dsp-app/fls_dsp_sim python3 /work/sim/run_sim.py \
    --channels ${CHANNELS} --mode fresnel --scenario ${SCENARIO} --loop --fps 6 --udp 127.0.0.1:5120
"
