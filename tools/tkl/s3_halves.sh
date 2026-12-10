#!/bin/bash
# s3_halves.sh SPLIT_TKL_DIR SIDE... : review 26 on the halves, from the pre-S3 halves (git 57c6fac, put in place
# here: the run always starts from them): refresh from the S3 bar masters (refresh_half.sh, OLD = the pre-S3
# masters), eco_s3_halves.py (the old ROW4 run from the pre-S3 half), reroute_half.sh; on the right the explicit ROW4
# join; reroute_half.sh again (a last join can leave a gap); the key area's vias in small pads out to dog-bones
# (bar_polish.py step 4, the bar's footprints left alone: NOT_IN) and a last reroute_half.sh for its clean-up and checks.
set -e
D=$(realpath $1); shift
R=$(dirname $(dirname $(dirname $(realpath $0)))); PY=$R/.work/squashfs-root/bin/python3.11; CLI=$R/.work/squashfs-root/bin/kicad-cli
P=$(mktemp -d)
for s in "$@"; do
  git -C $R show 57c6fac:Hardware/kicad/split-tkl/core-bar-$s/core-bar-$s.kicad_pcb > $P/bar-$s.kicad_pcb
  git -C $R show 57c6fac:Hardware/kicad/split-tkl/$s/$s.kicad_pcb > $P/half-$s.kicad_pcb
  cp $P/half-$s.kicad_pcb $D/$s/$s.kicad_pcb
  git -C $R show 57c6fac:Hardware/kicad/split-tkl/$s/keys.kicad_sch > $D/$s/keys.kicad_sch
  echo "==== $s refresh"
  OLD=$P/bar-$s.kicad_pcb bash $R/tools/tkl/refresh_half.sh $D $s $PY $CLI 2>&1 | grep -v "UNC\|ERR\|PAR"
  echo "==== $s eco"
  $PY $R/tools/tkl/eco_s3_halves.py $D $s $P/half-$s.kicad_pcb 2>&1 | grep -v -E "Debug|swig"
  echo "==== $s reroute"
  RN_FIRST=ROW4 bash $R/tools/tkl/reroute_half.sh $D $s $PY $CLI 2>&1
  [ $s = right ] && $PY $R/tools/tkl/eco_s3_halves.py $D $s --join 2>&1 | grep -v -E "Debug|swig"
  echo "==== $s reroute 2"
  bash $R/tools/tkl/reroute_half.sh $D $s $PY $CLI 2>&1
  echo "==== $s dog-bones"
  NOT_IN=$D/core-bar-$s/core-bar-$s.kicad_pcb $PY $R/tools/tkl/bar_polish.py $D/$s/$s.kicad_pcb 4 2>&1 | grep -E "^bar_polish|kept" || true
  bash $R/tools/tkl/reroute_half.sh $D $s $PY $CLI 2>&1
done
rm -rf $P
