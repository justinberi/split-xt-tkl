#!/bin/bash
# bar_reroute.sh SIDE SPLIT_TKL_DIR PY CLI
#   Re-route a core-bar master after a local ECO (review 21, eco_usbc_mid.py): the routing / clean-up half of
#   bar_build.sh (ratsnest rounds, GND rescue, clean-up, DRC summary) without re-placing the parts.
set -e
SIDE=$1; D=$(realpath $2); PY=$3; CLI=$4
T=$(dirname $(dirname $(realpath $0)))
W=$D/core-bar-$SIDE; B=core-bar-$SIDE.kicad_pcb
cd $W
q() { grep -v -E "Debug|swig" || true; }
fill() { $PY -c "
import pcbnew
b=pcbnew.LoadBoard('$B'); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save('$B')" >/dev/null 2>&1 || true; }
route() { GR_GRID=0.0625 GR_EDGE=0.3 GR_CLR=${GR_CLR:-0.165} GR_MAXEXP=3000000 $PY $T/incroute.py $B $1 $B 2>&1 | grep -v -E "Debug|swig|note:" | grep -E "FAIL|incremental" || true; }
$CLI sch export netlist --format kicadsexpr -o core-bar.net core-bar-$SIDE.kicad_sch >/dev/null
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
# vias in small SMD pads out to dog-bones (review 26).  Kept in the pad on the right: U103.5 / C108.1 (review 10)
# and R125.1, whose vias are a ground island's only way out.
SKIP=$([ $SIDE = right ] && echo U103.5,C108.1,R125.1) $PY $T/tkl/bar_polish.py $B 4 2>&1 | q | grep "^bar_polish" || true
$CLI pcb drc --format json --severity-all -o drc.json $B >/dev/null 2>&1
$PY $T/merge_vias.py $B drc.json 2>&1 | q
for i in 1 2 3 4; do                                      # simplify can leave a stub of its own, and each drop
  $CLI pcb drc --format json --severity-all -o drc.json $B >/dev/null 2>&1   # can leave the next piece hanging
  o=$($PY $T/drop_dangling.py $B drc.json 2>&1 | grep -v -E "Debug|swig"); echo "$o"
  case "$o" in *"tracks: 0 ; locked ones cut back: 0"*) break;; esac
done
$CLI pcb drc --refill-zones --save-board -o refill.rpt $B >/dev/null 2>&1; rm -f refill.rpt
$CLI pcb drc --schematic-parity --format json --severity-all -o drc.json $B >/dev/null 2>&1
echo "== core-bar-$SIDE"
N=12 python3 $T/drcsum.py drc.json
python3 -c "
import json; d=json.load(open('drc.json')); print('PARITY', len(d.get('schematic_parity', [])))"
rm -f rn.json rplan.json gplan.json core-bar.net
