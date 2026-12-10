#!/bin/bash
# s3_halves.sh SPLIT_TKL_DIR SIDE... : review 26 on the halves: refresh from the S3 bar masters (OLD = the pre-S3 masters),
# eco_s3_halves.py (old ROW4 run from the pre-S3 half), reroute_half.sh.  Pre-S3 boards from git 57c6fac.
set -e
D=$(realpath $1); shift
R=/home/justin/Documents/keyboards/split-xt-tkl; PY=$R/.work/squashfs-root/bin/python3.11; CLI=$R/.work/squashfs-root/bin/kicad-cli
P=$(mktemp -d)
for s in "$@"; do
  git -C $R show 57c6fac:Hardware/kicad/split-tkl/core-bar-$s/core-bar-$s.kicad_pcb > $P/bar-$s.kicad_pcb
  git -C $R show 57c6fac:Hardware/kicad/split-tkl/$s/$s.kicad_pcb > $P/half-$s.kicad_pcb
  echo "==== $s refresh"
  OLD=$P/bar-$s.kicad_pcb bash $R/tools/tkl/refresh_half.sh $D $s $PY $CLI 2>&1 | grep -v "UNC\|ERR\|PAR"
  echo "==== $s eco"
  $PY $R/tools/tkl/eco_s3_halves.py $D $s $P/half-$s.kicad_pcb 2>&1 | grep -v -E "Debug|swig"
  echo "==== $s reroute"
  RN_FIRST=ROW4 bash $R/tools/tkl/reroute_half.sh $D $s $PY $CLI 2>&1
  [ $s = right ] && $PY $R/tools/tkl/eco_s3_halves.py $D $s --join 2>&1 | grep -v -E "Debug|swig"
  echo "==== $s reroute 2"                                # (the first pass's last joins can leave a gap: one more)
  bash $R/tools/tkl/reroute_half.sh $D $s $PY $CLI 2>&1
done
rm -rf $P
