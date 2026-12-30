#!/bin/sh
# Route the pocket-poe board end to end: KiCad export → router on all cores → import +
# KiCad DRC, all in the eda image. Progress: tail -f build/pcb/mimo-4x64/pocket-poe/pocket-poe-route.log.
#   hardware/pipeline/route.sh 600
set -e
b=pocket-poe; t=${1:-600}; f=${FANOUT:-false}
d=build/pcb/mimo-4x64/$b
cd "$(dirname "$0")/../.."
docker compose run --rm -T eda "python3 hardware/pipeline/route.py export $d/$b.kicad_pcb" 2>&1 | tail -1
tune_arg=""
[ -f "$d/$b.tune" ] && tune_arg="--tune=$d/$b.tune"
cmd="fastroute -de $d/$b.dsn -do $d/$b.ses $tune_arg --max-time=$t --multi-start=4 \
--router.autorouter.max_threads=\$(nproc) --router.autorouter.min_passes=150 \
--router.fanout.enabled=$f --router.min_trace_width_um=100"
docker compose run --rm -T eda "$cmd > $d/$b-route.log 2>&1; echo fastroute exit \$?" 2>&1 | grep -v Container
docker compose run --rm -T eda "python3 hardware/pipeline/route.py import $d/$b.kicad_pcb" 2>&1 \
  | grep -vE 'Container|Debug:'
