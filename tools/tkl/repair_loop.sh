#!/bin/bash
# repair_loop.sh BOARD.kicad_pcb BASE_PLAN.json PY CLI [ROUNDS]
#   Repeat repair_plan.py + eco_finish.sh until KiCad reports no unconnected items and no DRC errors, keeping the best
#   board seen (fewest unconnected + errors) in BOARD.best; the rip-up radius grows each round.
B=$(realpath $1); BASE=$(realpath $2); PY=$3; CLI=$4; N=${5:-5}
T=$(dirname $(dirname $(realpath $0)))
cd $(dirname $B)
score() { $CLI pcb drc --schematic-parity --format json --severity-error -o rl.json $B >/dev/null 2>&1
  python3 -c "
import json; d=json.load(open('rl.json')); print(len(d.get('unconnected_items',[])) + len(d.get('violations',[])))"; }
best=$(score); cp $B $B.best; echo "start: $best"
for i in $(seq 1 $N); do
  [ "$best" = 0 ] && break
  R=$(python3 -c "print(1.5 + $i)")
  $PY $T/tkl/repair_plan.py $B rl.json $BASE repair.json $R 2>&1 | grep -v -E "Debug|swig"
  $T/eco_finish.sh $B repair.json $PY $CLI > /dev/null 2>&1
  s=$(score); echo "round $i (radius $R): $s"
  if [ "$s" -lt "$best" ]; then best=$s; cp $B $B.best; else cp $B.best $B; fi
done
cp $B.best $B; rm -f $B.best rl.json repair.json
python3 $T/tkl/island_join.py $B $PY $CLI | tail -1
echo "final: $best"
