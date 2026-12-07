#!/bin/bash
# Review 22: DRC every case-plate board, then STEP-export the halves (and the 1.2 mm spacer from a copy of the spacer
# boards: the same Gerbers ordered at 1.2 mm) for the SolidCraft assembly.  Run from the repo root:
#   tools/tkl/plates/check.sh KICAD_CLI
CLI=${1:?kicad-cli}; D=Hardware/kicad/split-tkl/case-plates; O=.work/plates/drc; S=Hardware/kicad/step; mkdir -p $O
for f in $D/*/*.kicad_pcb; do
  n=$(basename $f .kicad_pcb)
  $CLI pcb drc --severity-all --format json -o $O/$n.json $f >/dev/null 2>&1
  python3 -c "
import json,collections;v=json.load(open('$O/$n.json'))['violations']
print('$n', 'errors', sum(1 for x in v if x['severity']=='error'), dict(collections.Counter((x['severity'],x['type']) for x in v)))"
done
for l in top-plate spacer bottom-plate; do for s in left right; do
  $CLI pcb export step --subst-models --force -o $S/split-tkl-$l-$s.step $D/$l/$l-$s.kicad_pcb >/dev/null 2>&1; echo "step $l-$s rc $?"
done; done
T=.work/plates/t12; mkdir -p $T
for s in left right; do
  sed 's/^\t\t(thickness 1)$/\t\t(thickness 1.2)/' $D/spacer/spacer-$s.kicad_pcb > $T/spacer12-$s.kicad_pcb
  grep -q "(thickness 1.2)" $T/spacer12-$s.kicad_pcb || { echo "no thickness line in spacer-$s"; exit 1; }
  $CLI pcb export step --subst-models --force -o $S/split-tkl-spacer12-$s.step $T/spacer12-$s.kicad_pcb >/dev/null 2>&1; echo "step spacer12-$s rc $?"
done
