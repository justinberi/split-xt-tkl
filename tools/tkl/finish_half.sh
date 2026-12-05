#!/bin/bash
# finish_half.sh SPLIT_TKL_DIR SIDE PY CLI VENV_PY
#   The pass-6 finishing of a routed half (after build_halves.sh and any hand fixes), as run in review 7:
#   dangling copper, LED-supply widening (rgb_drop -> widen_region SEGS=), GND strip stitching / removal,
#   acute joints, cap references, then the checks.  VENV_PY: a python with numpy + scipy (rgb_solve.py).
#   Ends with DRC + parity; fix any error it reports by hand (fix_acute can leave a near-miss).
set -e
D=$(realpath $1); SIDE=$2; PY=$3; CLI=$4; VPY=$5
T=$(dirname $(realpath $0)); B=$D/$SIDE/$SIDE.kicad_pcb; W=$(mktemp -d)
q() { grep -v -E "Debug|swig|assert" || true; }
drc() { $CLI pcb drc --refill-zones --save-board --schematic-parity --format json --severity-all -o $W/drc.json $B >/dev/null 2>&1; }
drc; $PY $T/drop_dangling_safe.py $B $W/drc.json 2>&1 | q | tail -1
$PY $T/rgb_drop.py $B 15 $W/rgb.json 2>&1 | q | tail -1
TH=0.3 $VPY $T/rgb_solve.py $W/rgb.json | tail -2
SEGS=$W/rgb.json.hot $PY $T/widen_region.py $B VCC_RGB -20 -20 400 300 0.6 0.5 0.45 0.4 0.32 2>&1 | q | tail -1
drc; $PY $T/stitch_strips.py $B 6 1.0 400 2>&1 | q | tail -1
drc; $PY $T/kill_strips.py $B 10 1 40 2>&1 | q | tail -1
drc; $PY $T/drop_dangling_safe.py $B $W/drc.json 2>&1 | q | tail -1
$PY $T/fix_acute.py $B 2>&1 | q | tail -1; $PY $T/fix_acute.py $B 2>&1 | q | tail -1
$PY $T/fix_sliver_joints.py $B 2>&1 | q | tail -1
drc; $PY $T/trim_stubs.py $B $W/drc.json 2>&1 | q | tail -1
$PY $T/hide_cap_refs.py $B 2>&1 | q | tail -1
$PY $T/fix_bar_silk.py $B 2>&1 | q | tail -1
drc
python3 - $W/drc.json <<'PY'
import json, sys, collections
d = json.load(open(sys.argv[1])); c = collections.Counter((v['type'], v['severity']) for v in d['violations'])
for v in d['violations']:
    if v['severity'] == 'error':
        print('  ERR', v['type'], [(i['description'][:60], i['pos']) for i in v['items']])
print('DRC', dict(c), 'unconnected', len(d.get('unconnected_items', [])), 'parity', len(d.get('schematic_parity', [])))
PY
$PY $T/rgb_drop.py $B 15 $W/rgb2.json 2>&1 | q | tail -0; $VPY $T/rgb_solve.py $W/rgb2.json | grep worst
$PY $T/slivers.py $B 2>&1 | q | tail -1
$PY $T/gnd_groups.py $B 2>&1 | q | tail -1
$PY $T/acute.py $B 2>&1 | q | tail -1
$PY $T/bar_match.py $D $SIDE 2>&1 | q | tail -1
$PY $T/split_clear.py $B $SIDE $D/gen/manifest.json 2>&1 | q | tail -1
rm -rf $W
