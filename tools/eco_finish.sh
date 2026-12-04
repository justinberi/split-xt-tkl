#!/bin/bash
# eco_finish.sh BOARD.kicad_pcb PLAN.json PY CLI
#   Route an incroute plan on an existing board and run the clean-up passes (the same sequence that finished the
#   core bar): zone fill, route, ratsnest rounds, bad-via / orphan / island / dangling clean-up, final DRC with parity.
#   PY = KiCad's bundled python3.11, CLI = kicad-cli.  Run from anywhere; tools are taken from this directory.
set -e
B=$(realpath $1); PLAN=$(realpath $2); PY=$3; CLI=$4; T=$(dirname $(realpath $0))
W=$(mktemp -d); cd $W
fill() { $PY -c "
import pcbnew
b=pcbnew.LoadBoard('$B'); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save('$B')" >/dev/null 2>&1 || true; }
route() { GR_GRID=0.0625 GR_EDGE=0.3 GR_CLR=${GR_CLR:-0.165} GR_MAXEXP=3000000 $PY $T/incroute.py $B $1 $B 2>&1 | grep -v -E "Debug|swig|note:" | grep -E "FAIL|incremental" || true; }
q() { grep -v -E "Debug|swig" || true; }
fill
route $PLAN
fill
for round in 1 2 3 4; do
  $CLI pcb drc --format json --severity-all -o rn.json $B >/dev/null 2>&1
  python3 $T/ratsnest_plan.py rn.json $PLAN rplan.json
  if grep -q '"pairs": \[\]' rplan.json; then break; fi
  route rplan.json
  fill
done
$CLI pcb drc --format json --severity-all -o drc.json $B >/dev/null 2>&1
$PY $T/drop_bad_vias.py $B drc.json 2>&1 | q
$PY $T/gnd_orphans.py $B $PLAN gplan.json 2>&1 | q
if ! grep -q '"pairs": \[\]' gplan.json; then route gplan.json; fi
fill
python3 $T/gnd_rescue.py $B $PY $CLI 2>&1 | q
$CLI pcb drc --format json --severity-all -o drc.json $B >/dev/null 2>&1
$PY $T/bridge_gaps.py $B drc.json 0.5 2>&1 | q
$CLI pcb drc --format json --severity-all -o drc.json $B >/dev/null 2>&1
$PY $T/nudge_vias.py $B drc.json 2>&1 | q
$PY $T/drop_island_vias.py $B 2>&1 | q
$CLI pcb drc --format json --severity-all -o drc.json $B >/dev/null 2>&1
$PY $T/drop_dangling.py $B drc.json 2>&1 | q
# dangling vias of the nets in DANGLING_NETS (comma-separated; the bar's interface vias dangle by design)
if [ -n "$DANGLING_NETS" ]; then cp $(dirname $B)/*.kicad_pro . 2>/dev/null; python3 $T/kicad_dangling.py $B $PY $CLI "$DANGLING_NETS" 2>&1 | q; fi
$CLI pcb drc --refill-zones --save-board -o refill.rpt $B >/dev/null 2>&1
$CLI pcb drc --schematic-parity --format json --severity-all -o drc.json $B >/dev/null 2>&1
N=12 python3 $T/drcsum.py drc.json
python3 -c "
import json; d=json.load(open('drc.json')); print('PARITY', len(d.get('schematic_parity', [])))"
cd /; rm -rf $W
