#!/bin/bash
# Review 22: JLC Gerbers + drill for the three case-plate panels (bare boards: no BOM / CPL).
# Run from the repo root:  tools/tkl/plates/fab.sh KICAD_CLI
# Writes Hardware/kicad/split-tkl/case-plates/<layer>/fab/<layer>-panel-gerbers.zip (gerber/ is left unzipped, ignored).
set -e
CLI=${1:?kicad-cli}; D=Hardware/kicad/split-tkl/case-plates
for l in top-plate spacer bottom-plate; do
  f=$D/$l/$l-panel.kicad_pcb; g=$D/$l/fab/gerber; rm -rf $g; mkdir -p $g
  L=F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts
  # KiCad 10.0.8 keeps the countersinks on the pads but not in the Excellon file: ship the fab drawing (F.Fab circles,
  # the Cmts.User note) with the top plate, and say so in the order remark
  [ $l = top-plate ] && L=$L,F.Fab,Cmts.User
  $CLI pcb export gerbers --output $g/ --layers $L --subtract-soldermask $f >/dev/null
  $CLI pcb export drill --output $g/ --format excellon --excellon-separate-th --generate-map --map-format gerberx2 $f >/dev/null
  rm -f $D/$l/fab/$l-panel-gerbers.zip; (cd $g && zip -q -X ../$l-panel-gerbers.zip *)
  echo "$l: $(ls $g | wc -l) files"
done
