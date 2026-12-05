#!/bin/bash
# bar_build.sh SIDE SPLIT_TKL_DIR REVIEW12_BAR_PCB PY CLI
#   Place (bar_pcb.py) and route one split-TKL core bar: split-tkl/core-bar-SIDE/core-bar-SIDE.kicad_pcb.
#   The same routing / clean-up sequence as the review-12 bar (corebar_build.sh in the history).
set -e
SIDE=$1; D=$(realpath $2); SRC=$(realpath $3); PY=$4; CLI=$5
T=$(dirname $(dirname $(realpath $0)))
W=$D/core-bar-$SIDE; B=core-bar-$SIDE.kicad_pcb
cd $W
q() { grep -v -E "Debug|swig" || true; }
fill() { $PY -c "
import pcbnew
b=pcbnew.LoadBoard('$B'); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save('$B')" >/dev/null 2>&1 || true; }
route() { GR_GRID=0.0625 GR_EDGE=0.3 GR_CLR=${GR_CLR:-0.165} GR_MAXEXP=3000000 $PY $T/incroute.py $B $1 $B 2>&1 | grep -v -E "Debug|swig|note:" | grep -E "FAIL|incremental" || true; }
$CLI sch export netlist --format kicadsexpr -o core-bar.net core-bar-$SIDE.kicad_sch >/dev/null
$PY $T/tkl/bar_pcb.py $SIDE core-bar.net $B $SRC $D/lib/zx66core.pretty 2>&1 | q
fill
route gnd_first.json
route plan.json
fill
for round in 1 2 3 4 5 6; do
  if [ $round = 3 ]; then
    STITCH_MARGIN=0.4 $PY $T/stitch.py $B 2.0 2>&1 | q
    fill
  fi
  $CLI pcb drc --format json --severity-all -o rn.json $B >/dev/null 2>&1
  python3 $T/ratsnest_plan.py rn.json plan.json rplan.json
  if grep -q '"pairs": \[\]' rplan.json; then [ $round -ge 3 ] && break; continue; fi
  route rplan.json
  fill
done
$CLI pcb drc --format json --severity-all -o drc.json $B >/dev/null 2>&1
$PY $T/drop_bad_vias.py $B drc.json 2>&1 | q
$PY $T/gnd_orphans.py $B plan.json gplan.json 2>&1 | q
if ! grep -q '"pairs": \[\]' gplan.json; then route gplan.json; fi
fill
python3 $T/gnd_rescue.py $W/$B $PY $CLI 2>&1 | q
$CLI pcb drc --format json --severity-all -o drc.json $B >/dev/null 2>&1
$PY $T/bridge_gaps.py $B drc.json 0.5 2>&1 | q
$CLI pcb drc --format json --severity-all -o drc.json $B >/dev/null 2>&1
$PY $T/nudge_vias.py $B drc.json 2>&1 | q
$PY $T/drop_island_vias.py $B 2>&1 | q
$CLI pcb drc --format json --severity-all -o drc.json $B >/dev/null 2>&1
$PY $T/drop_dangling.py $B drc.json 2>&1 | q
$PY $T/tkl/simplify_tracks.py $B 2>&1 | q; $PY $T/tkl/simplify_tracks.py $B 2>&1 | q
$CLI pcb drc --refill-zones --save-board -o refill.rpt $B >/dev/null 2>&1; rm -f refill.rpt
$CLI pcb drc --schematic-parity --format json --severity-all -o drc.json $B >/dev/null 2>&1
echo "== core-bar-$SIDE"
N=12 python3 $T/drcsum.py drc.json
python3 -c "
import json; d=json.load(open('drc.json')); print('PARITY', len(d.get('schematic_parity', [])))"
rm -f rn.json rplan.json gplan.json core-bar.net
