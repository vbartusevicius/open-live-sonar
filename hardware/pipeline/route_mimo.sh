#!/bin/sh
# Route one 4x64 FDM-MIMO board end-to-end: KiCad DSN export -> FastRoute -> import + clean_tracks + DRC.
#   hardware/pipeline/route_mimo.sh mimo-rx-32 120
set -e
b=${1:?board}; t=${2:-120}; f=${FANOUT:-false}
d=build/pcb/mimo-4x64/$b
cd "$(dirname "$0")/../.."
docker compose run --rm -T eda "python3 hardware/pipeline/route.py export $d/$b.kicad_pcb" 2>&1 | tail -2
cmd="fastroute -de $d/$b.dsn -do $d/$b.ses --max-time=$t --multi-start=4 \
--router.autorouter.max_threads=\$(nproc) --router.autorouter.min_passes=100 \
--router.fanout.enabled=$f --router.min_trace_width_um=100"
docker compose run --rm -T eda "$cmd > $d/$b-route.log 2>&1; echo fastroute exit \$?" 2>&1 | grep -v Container
docker compose run --rm -T eda "python3 hardware/pipeline/route.py import $d/$b.kicad_pcb" 2>&1 \
  | grep -vE 'Container|Debug:'
