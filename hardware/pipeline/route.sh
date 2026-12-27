#!/bin/sh
# Route the pocket-poe board end to end: KiCad export (pcb image) → router on all cores (route image, native
# arm64) → import + KiCad DRC (pcb image). Progress: tail -f build/pcb/mimo-4x64/pocket-poe/pocket-poe-route.log.
#   hardware/pipeline/route.sh 600
set -e
b=pocket-poe; t=${1:-600}; r=${ROUTER:-fastroute}; f=${FANOUT:-false}
d=build/pcb/mimo-4x64/$b
cd "$(dirname "$0")/../.."
docker compose run --rm -T pcb hardware/pipeline/route.py export "$d/$b.kicad_pcb" 2>&1 | tail -1
if [ "$r" = traxide ]; then
  cmd="traxide route $d/$b.dsn -o $d/$b.ses --time-limit $t"
else
  tune_arg=""
  [ -f "$d/$b.tune" ] && tune_arg="--tune=$d/$b.tune"
  cmd="fastroute -de $d/$b.dsn -do $d/$b.ses $tune_arg --max-time=$t --multi-start=4 \
--router.autorouter.max_threads=\$(nproc) --router.autorouter.min_passes=150 \
--router.fanout.enabled=$f --router.min_trace_width_um=100"
fi
docker compose run --rm -T route "$cmd > $d/$b-route.log 2>&1; echo $r exit \$?" 2>&1 | grep -v Container
docker compose run --rm -T pcb hardware/pipeline/route.py import "$d/$b.kicad_pcb" 2>&1 \
  | grep -vE 'Container|Debug:'
