#!/bin/bash
# reroute_half.sh SPLIT_TKL_DIR SIDE PY CLI
#   After refresh_half.sh puts a changed bar master into a half (review 26: the ESP32-S3 bars): the half's own
#   copper that now runs into the bar goes (clear_bar_conflicts.py); the broken nets are rejoined (ratsnest_plan.py
#   pairs, add_nogo.py's and bar_nogo.py's no-go areas, incroute.py); then the loose ends are trimmed
#   (drop_dangling_safe.py: before routing it ate whole runs), ground pads boxed in are rescued (gnd_orphans.py,
#   gnd_rescue.py), duplicate vias go, refill, DRC + parity and bar_match.  Run it twice: a last join can leave a gap.
#   KiCad's python runs without the 3 GB cap (incroute).  The review-26 sequence: s3_halves.sh.
set -e
D=$(realpath $1); SIDE=$2; PY=$3; CLI=$4; T=$(dirname $(dirname $(realpath $0)))
cd $D/$SIDE; B=$SIDE.kicad_pcb; W=$(mktemp -d)
q() { grep -v -E "Debug|swig" || true; }
route() { GR_GRID=0.0625 GR_EDGE=0.3 GR_CLR=${GR_CLR:-0.165} GR_MAXEXP=3000000 $PY $T/incroute.py $B $1 $B 2>&1 | grep -E "FAIL|incremental" || true; }
drc() { $CLI pcb drc --format json --severity-all -o $W/drc.json $B >/dev/null 2>&1; }
$CLI pcb drc --refill-zones --save-board -o $W/r.rpt $B >/dev/null 2>&1   # stale fills would name good copper
for round in 1 2 3; do
  drc; $PY $T/tkl/clear_bar_conflicts.py $D $SIDE $W/drc.json 2>&1 | q
  $CLI pcb drc --refill-zones --save-board -o $W/r.rpt $B >/dev/null 2>&1
  echo '{"route": [], "width": {}}' > $W/base.json; $PY $T/add_nogo.py $B $W/base.json 2>&1 | q
  $PY $T/tkl/bar_nogo.py $D $SIDE $W/base.json 2>&1 | q | tail -1
  drc; python3 $T/ratsnest_plan.py $W/drc.json $W/base.json $W/fix.json
  grep -q '"pairs": \[\]' $W/fix.json && [ $round -ge 2 ] && break
  route $W/fix.json
  $CLI pcb drc --refill-zones --save-board -o $W/r.rpt $B >/dev/null 2>&1
done
for i in 1 2 3 4 5 6 7 8 9 10 11 12; do                   # the loose ends, once every net is whole again (trimming
  drc; o=$($PY $T/tkl/drop_dangling_safe.py $B $W/drc.json 2>&1 | q); echo "  $o"   # before routing ate whole runs)
  case "$o" in *"removed 0") break;; esac
done
$CLI pcb drc --refill-zones --save-board -o $W/r.rpt $B >/dev/null 2>&1
for round in 1 2; do                                      # ground pads the new runs box in (gnd_orphans.py pairs,
  echo '{"route": [], "width": {}}' > $W/base.json; $PY $T/add_nogo.py $B $W/base.json 2>&1 | q   # then gnd_rescue.py)
  $PY $T/gnd_orphans.py $B $W/base.json $W/g.json 2>&1 | q | tail -3
  grep -q '"pairs": \[\]' $W/g.json && break
  route $W/g.json
  $CLI pcb drc --refill-zones --save-board -o $W/r.rpt $B >/dev/null 2>&1
done
python3 $T/gnd_rescue.py $D/$SIDE/$B $PY $CLI 2>&1 | q | tail -2
$PY $T/dedupe_vias.py $B 2>&1 | q
drc; $PY $T/drop_dangling.py $B $W/drc.json 2>&1 | q
$CLI pcb drc --refill-zones --save-board --schematic-parity --format json --severity-all -o $W/drc.json $B >/dev/null 2>&1
echo "== $SIDE"
N=12 python3 $T/drcsum.py $W/drc.json
python3 -c "
import json; d=json.load(open('$W/drc.json')); print('PARITY', len(d.get('schematic_parity', [])))"
$PY $T/tkl/bar_match.py $D $SIDE 2>&1 | q | tail -4
rm -rf $W
