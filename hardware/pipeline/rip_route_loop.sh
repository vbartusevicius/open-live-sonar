#!/bin/sh
# Iterate: DRC -> rip unlocked violators -> export DSN -> fastroute -> import.
# Usage: rip_route_loop.sh <board.kicad_pcb> <iters> <max-time>
set -e
b=${1:?}; n=${2:-3}; t=${3:-300}
d=$(dirname "$b"); s=$(basename "$b" .kicad_pcb)
cd "$(dirname "$0")/../.."
for i in $(seq 1 "$n"); do
  echo "=== iter $i ==="
  docker compose run --rm -T --entrypoint python3 eda -c "
import subprocess, json, collections
subprocess.run(['kicad-cli','pcb','drc','--format','json','--severity-all','-o','/work/build/logs/rx-loop.json','$b'],capture_output=True)
d=json.load(open('/work/build/logs/rx-loop.json'))
print(dict(collections.Counter((v['type'],v['severity']) for v in d['violations'])),'unc',len(d['unconnected_items']))
" 2>&1 | grep -v Container
  docker compose run --rm -T eda "python3 hardware/pipeline/rip_violations.py $b build/logs/rx-loop.json" 2>&1 | grep ripped
  docker compose run --rm -T eda "python3 hardware/pipeline/route.py export $b" 2>&1 | tail -1
  docker compose run --rm -T eda "fastroute -de $d/$s.dsn -do $d/$s.ses --max-time=$t --multi-start=4 --router.autorouter.max_threads=\$(nproc) --router.autorouter.min_passes=100 --router.fanout.enabled=false --router.min_trace_width_um=100 > $d/$s-loop.log 2>&1; echo fastroute exit \$?" 2>&1 | grep -v Container
  docker compose run --rm -T eda "python3 hardware/pipeline/route.py import $b" 2>&1 | grep -E "unrouted|violations" | tail -2
done
