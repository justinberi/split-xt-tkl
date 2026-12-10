#!/bin/bash
# refresh_half.sh SPLIT_TKL_DIR SIDE PY CLI      (OLD=the bar master the half's bar came from: its copper goes too)
#   Review 21: put the current core-bar master into a half (swap_bar.py), rename nets to the schematic's, move J101
#   out to the flush edge again (eco_usb_flush.py, review 23: the outline's slot is the half's own, swap_bar leaves it),
#   regenerate keys.kicad_sch from the board, refill, then DRC + parity and bar_match.
set -e
D=$(realpath $1); SIDE=$2; PY=$3; CLI=$4; T=$(dirname $(dirname $(realpath $0)))
cd $D/$SIDE; W=$(mktemp -d)
q() { grep -v -E "Debug|swig|assert" || true; }
$PY $T/swap_bar.py ../core-bar-$SIDE/core-bar-$SIDE.kicad_pcb $SIDE.kicad_pcb ${OLD:+--old $OLD} 2>&1 | q | tail -2
$CLI sch export netlist --format kicadsexpr -o $W/n.net $SIDE.kicad_sch >/dev/null
$PY $T/renamenets.py $SIDE.kicad_pcb $W/n.net 2>&1 | q | tail -1
$PY $T/tkl/eco_usb_flush.py $SIDE.kicad_pcb 2>&1 | q | tail -1
$PY $T/tkl/keys_sch.py $SIDE $SIDE.kicad_pcb $D/gen/manifest.json keys.kicad_sch $D/lib/zx66.kicad_sym 2>&1 | q | tail -1
$PY $T/tkl/bom_post.py . keys 2>&1 | grep bom_post || true
$CLI pcb drc --refill-zones --save-board --schematic-parity --format json --severity-all -o $W/drc.json $SIDE.kicad_pcb >/dev/null 2>&1
python3 - $W/drc.json <<'PY'
import json, sys, collections
d = json.load(open(sys.argv[1])); c = collections.Counter((v['type'], v['severity'][0]) for v in d['violations'])
for v in d['violations']:
    if v['severity'] == 'error':
        print('  ERR', v['type'], [(i['description'][:50], i['pos']) for i in v['items']])
for u in d.get('unconnected_items', []):
    print('  UNC', [(i['description'][:50], i['pos']) for i in u['items']])
for p in d.get('schematic_parity', [])[:8]:
    print('  PAR', p['description'][:110])
print('DRC', dict(c), 'unconnected', len(d.get('unconnected_items', [])), 'parity', len(d.get('schematic_parity', [])))
PY
$PY $T/tkl/bar_match.py $D $SIDE 2>&1 | q | tail -1
rm -rf $W
