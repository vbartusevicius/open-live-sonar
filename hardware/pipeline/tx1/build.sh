#!/bin/sh
# Schematic, rule checks, routing and production files of the tx1 board, inside the eda image. Argument: routing seconds.
set -e
cd "$(dirname "$0")"; top=$(cd ../../.. && pwd); o=$top/build/tx1; mkdir -p "$o/tx1.pretty"
python3 schematic.py "$o"
kicad-cli sch erc --severity-all --exit-code-violations -o "$o/erc.rpt" "$o/tx1.kicad_sch" || true   # first run: ring core footprint not there yet
kicad-cli sch export netlist -o "$o/tx1.net" "$o/tx1.kicad_sch"
python3 board.py place "$o"
route() { fastroute -de "$o/tx1.dsn" -do "$o/tx1.ses" --max-time="$1" --multi-start=4 --router.autorouter.min_passes=60 \
  --router.fanout.enabled=false --router.min_trace_width_um=200 $2 > "$o/route.log" 2>&1; }
t=${1:-90}
if [ "$t" != 0 ]; then                                   # 0: use the tx1.ses that is already there
  route "$t" ""
  for i in 1 2 3; do                                     # each round starts from the last one and closes the connections that are left
    grep -q "could not be routed\|[1-9][0-9]* unrouted" "$o/route.log" || break
    cp "$o/tx1.ses" "$o/last.ses"; route 90 "--initial-session=$o/last.ses"
  done
fi
python3 board.py finish "$o"
kicad-cli sch erc --severity-all --exit-code-violations -o "$o/erc.rpt" "$o/tx1.kicad_sch"
kicad-cli pcb drc --severity-error --schematic-parity --exit-code-violations -o "$o/drc.rpt" "$o/tx1.kicad_pcb"
mkdir -p "$o/gerbers"
kicad-cli pcb export gerbers -o "$o/gerbers/" -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts "$o/tx1.kicad_pcb"
kicad-cli pcb export drill -o "$o/gerbers/" "$o/tx1.kicad_pcb"
kicad-cli sch export bom -o "$o/parts.csv" --fields 'Value,Footprint,${QUANTITY},LCSC,Reference' --group-by Value,Footprint "$o/tx1.kicad_sch"
kicad-cli sch export pdf -o "$o/circuit.pdf" "$o/tx1.kicad_sch"
python3 board.py plan "$o"
kicad-cli pcb render -o "$o/board.png" --side top -w 900 -h 2400 --quality basic "$o/tx1.kicad_pcb"
