#!/bin/bash
# Review 22: JLC Gerbers + drill for the three case-plate panels (bare boards: no BOM / CPL).
# Run from the repo root:  tools/tkl/plates/fab.sh KICAD_CLI
# Writes Hardware/kicad/split-tkl/case-plates/<layer>/fab/<layer>-panel-gerbers.zip (gerber/ is left unzipped, ignored).
set -e
CLI=${1:?kicad-cli}; D=Hardware/kicad/split-tkl/case-plates
for l in top-plate spacer bottom-plate; do
  f=$D/$l/$l-panel.kicad_pcb; g=$D/$l/fab/gerber; rm -rf $g; mkdir -p $g
  L=F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts
  $CLI pcb export gerbers --output $g/ --layers $L --subtract-soldermask $f >/dev/null
  # no drill map in the zip: JLC can misread extra Gerber layers
  $CLI pcb export drill --output $g/ --format excellon --excellon-separate-th $f >/dev/null
  # KiCad 10.0.8 keeps the countersinks on the pads but not in the Excellon file: a separate PDF drawing (outline, the
  # F.Fab countersink circles and the Cmts.User note) to upload with JLC's countersink option, outside the zip
  [ $l = top-plate ] && $CLI pcb export pdf --output $D/$l/fab/$l-countersink-drawing.pdf --layers Edge.Cuts,F.Fab,Cmts.User --mode-single --scale 0 $f >/dev/null
  rm -f $D/$l/fab/$l-panel-gerbers.zip; (cd $g && zip -q -X ../$l-panel-gerbers.zip *)
  echo "$l: $(ls $g | wc -l) files"
done
