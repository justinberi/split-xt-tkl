#!/bin/bash
# build_halves.sh SPLIT_TKL_DIR PROTO_BOARD PY CLI
#   Split-TKL halves: key boards generated from the layout (gen_tkl.py) with the routed core bars, keys sheet from
#   the PCB, then the matrix / LED chain routed and cleaned up (the choc-v2-integrated sequence, build_halves.sh
#   in the history).  projects.py and bar_build.sh (both bars) must have run.
set -e
D=$(realpath $1); PROTO=$(realpath $2); PY=$3; CLI=$4
T=$(dirname $(dirname $(realpath $0)))
q() { grep -v -E "Debug|swig" || true; }
route() { GR_GRID=0.0625 GR_EDGE=0.3 GR_CLR=${GR_CLR:-0.165} GR_MAXEXP=3000000 $PY $T/incroute.py $SIDE.kicad_pcb $1 $SIDE.kicad_pcb 2>&1 | grep -E "FAIL|incremental" || true; }
if [ -z "$NOGEN" ]; then $PY $T/tkl/gen_tkl.py $D $PROTO 2>&1 | q; fi
for SIDE in ${SIDES:-left right}; do
  F=$D/$SIDE; cd $F
  cp $D/gen/$SIDE.kicad_pcb $SIDE.kicad_pcb
  $PY $T/tkl/keys_sch.py $SIDE $SIDE.kicad_pcb $D/gen/manifest.json keys.kicad_sch $D/lib/zx66.kicad_sym 2>&1 | q
  $PY $T/tkl/bom_post.py . $SIDE 2>&1 | grep bom_post || true
  $PY $T/tkl/bom_post.py . keys 2>&1 | grep bom_post || true
  $CLI sch export netlist --format kicadsexpr -o $SIDE.net $SIDE.kicad_sch >/dev/null 2>&1
  $PY $T/tkl/finish_board.py $SIDE.kicad_pcb $SIDE.net $D/lib/zx66.pretty 2>&1 | q
  rm -f $SIDE.net
  for round in 1 2 3; do
    $CLI pcb drc --format json -o pre.json $SIDE.kicad_pcb >/dev/null 2>&1
    python3 $T/connect_unconnected.py pre.json fix.json
    $PY $T/add_nogo.py $SIDE.kicad_pcb fix.json 2>&1 | q
    route fix.json
    $CLI pcb drc --refill-zones --save-board -o refill.rpt $SIDE.kicad_pcb >/dev/null 2>&1; rm -f refill.rpt
  done
  echo '{"route": [], "width": {}}' > base.json; $PY $T/add_nogo.py $SIDE.kicad_pcb base.json >/dev/null 2>&1 || true
  for round in 1 2; do
    $CLI pcb drc --format json -o pre.json $SIDE.kicad_pcb >/dev/null 2>&1
    python3 $T/islands_plan.py pre.json base.json ip.json
    route ip.json
    $CLI pcb drc --refill-zones --save-board -o refill.rpt $SIDE.kicad_pcb >/dev/null 2>&1; rm -f refill.rpt
  done
  rm -f pre.json fix.json ip.json
  echo '{"route": [], "width": {}}' > base.json; $PY $T/add_nogo.py $SIDE.kicad_pcb base.json >/dev/null 2>&1 || true
  $CLI pcb drc --format json --severity-all -o drc.json $SIDE.kicad_pcb >/dev/null 2>&1
  $PY $T/drop_bad_vias.py $SIDE.kicad_pcb drc.json 2>&1 | q
  $PY $T/gnd_orphans.py $SIDE.kicad_pcb base.json gplan.json 2>&1 | q
  if ! grep -q '"pairs": \[\]' gplan.json; then route gplan.json; fi
  $PY $T/drop_island_vias.py $SIDE.kicad_pcb 2>&1 | q
  $PY $T/dedupe_vias.py $SIDE.kicad_pcb 2>&1 | q
  rm -f base.json gplan.json
  $CLI pcb drc --format json --severity-all -o drc.json $SIDE.kicad_pcb >/dev/null 2>&1
  $PY $T/nudge_vias.py $SIDE.kicad_pcb drc.json 2>&1 | q
  $CLI pcb drc --format json --severity-all -o drc.json $SIDE.kicad_pcb >/dev/null 2>&1
  $PY $T/drop_dangling.py $SIDE.kicad_pcb drc.json 2>&1 | q
  $CLI pcb drc --format json --severity-all -o drc.json $SIDE.kicad_pcb >/dev/null 2>&1
  $PY $T/snap_ends.py $SIDE.kicad_pcb drc.json 2>&1 | q
  $PY $T/tkl/simplify_tracks.py $SIDE.kicad_pcb 2>&1 | q; $PY $T/tkl/simplify_tracks.py $SIDE.kicad_pcb 2>&1 | q
  $PY $T/tkl/bar_polish.py $SIDE.kicad_pcb 124 2>&1 | q      # 4: vias out of small SMD pads (review pass 6)
  $CLI pcb drc --refill-zones --save-board -o refill.rpt $SIDE.kicad_pcb >/dev/null 2>&1; rm -f refill.rpt
  $CLI pcb drc --schematic-parity --format json --severity-all -o drc.json $SIDE.kicad_pcb >/dev/null 2>&1
  $CLI sch erc --format json --severity-all -o erc.json $SIDE.kicad_sch >/dev/null 2>&1
  echo "== $SIDE"
  N=8 python3 $T/drcsum.py drc.json
  python3 -c "
import json,collections
d=json.load(open('drc.json')); print('PARITY',len(d.get('schematic_parity',[])))
e=json.load(open('erc.json')); c=collections.Counter()
for s in e['sheets']:
    for v in s['violations']: c[(v['type'],v['severity'])]+=1
print('ERC',dict(c))"
done
