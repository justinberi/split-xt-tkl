#!/bin/bash
# core_build.sh PORT_PCB WORKDIR CHOC_PRETTY KICAD_FP PY CLI TOOLS
set -e
PORT=$1; W=$2; CP=$3; KFP=$4; PY=$5; CLI=$6; T=$7
mkdir -p $W; cd $W
cp $(dirname $PORT)/core-nrf52.kicad_pro core.kicad_pro; cp $(dirname $PORT)/core-nrf52.kicad_dru core.kicad_dru
# rev B follows the PCBWay-safe 0.3 mm copper-to-edge rule (the port keeps the original 0.15 mm)
python3 -c "
import json; p='core.kicad_pro'; d=json.load(open(p)); d['board']['design_settings']['rules']['min_copper_edge_clearance']=0.3; json.dump(d,open(p,'w'),indent=2)"
$PY $T/core_usbc.py $PORT core.kicad_pcb $CP $KFP 2>&1 | grep -v -E "Debug|swig" || true
$PY $T/core_models.py core.kicad_pcb $W/lib/3d 2>&1 | grep -v -E "Debug|swig" || true
# rip the changed nets and anything of another net under the new connector
$PY - <<PY 2>&1 | grep -v -E "Debug|swig" || true
import pcbnew
b=pcbnew.LoadBoard('core.kicad_pcb'); n=0
# C6/C7 (crystal load caps) are not listed: placed clear of all copper, ripping around them would cut the Reserve fan-out
new=['J2','R11','R12','R13','R14','U5','D58','D59','D60','D61','C1','C2','C3','C4','C5','R15','TP5','FID1','FID2','FID3','U3','U6','C8','C9','R16']
boxes=[]
touched=set()
for r in new:
    fp=b.FindFootprintByReference(r)
    bb=fp.GetBoundingBox(False); bb.Inflate(pcbnew.FromMM(0.35))
    th=any(p.HasHole() and p.GetAttribute()==pcbnew.PAD_ATTRIB_PTH for p in fp.Pads())
    boxes.append((bb, None if th else (pcbnew.B_Cu if fp.IsFlipped() else pcbnew.F_Cu)))
def hits(t, bb, L):
    if not t.GetBoundingBox().Intersects(bb):
        return False
    if L is None or t.GetClass()=='PCB_VIA':
        return True
    return t.GetLayer()==L
esd=[b.FindFootprintByReference(r).GetPosition() for r in ('U5','U6')]
def own(t):       # hand-made GND via + stub under the ESD clamps U5/U6 (core_usbc.py): keep
    return t.GetNetname()=='GND' and any((t.GetBoundingBox().GetCenter()-c).EuclideanNorm() < pcbnew.FromMM(1.0) for c in esd)
for t in list(b.GetTracks()):
    nm=t.GetNetname()
    if own(t):
        continue
    over=any(hits(t, bb, L) for bb, L in boxes)
    if nm in ('VBUS','USB_VBUS','VCC_RGB') or (over and not nm.startswith('LINK')):
        b.Remove(t); n+=1; touched.add(nm)
import json
plan=json.load(open('plan.json'))
for nm in sorted(touched):
    if nm and nm!='GND' and nm not in plan['route']:
        plan['route'].append(nm)
json.dump(plan, open('plan.json','w'), indent=1)
print('rejoin nets:', sorted(touched))
b.Save('core.kicad_pcb'); print('ripped',n)
PY
$PY -c "
import pcbnew
b=pcbnew.LoadBoard('core.kicad_pcb'); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save('core.kicad_pcb')" 2>/dev/null || true
python3 $T/kicad_dangling.py $W/core.kicad_pcb $PY $CLI NRF_VDD,GND,VBUS,USB_VBUS,POWER_PIN,D+,D-
GR_GRID=0.0625 GR_MAXEXP=3000000 $PY $T/incroute.py core.kicad_pcb $W/plan.json core.kicad_pcb 2>&1 | grep -v -E "Debug|swig|note:" | grep -E "FAIL|incremental" || true
$PY -c "
import pcbnew
b=pcbnew.LoadBoard('core.kicad_pcb'); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save('core.kicad_pcb')" 2>/dev/null || true
python3 $T/kicad_dangling.py $W/core.kicad_pcb $PY $CLI LINK_DP,LINK_DN,LINK_VBUS,LINK_CC1,LINK_CC2,USB_VBUS,VBUS 33,17,58,34
for round in 1 2 3 4 5 6; do
  if [ $round = 4 ]; then
    STITCH_MARGIN=0.4 $PY $T/stitch.py core.kicad_pcb 1.5 2>&1 | grep -v -E "Debug|swig" || true
    $PY -c "
import pcbnew
b=pcbnew.LoadBoard('core.kicad_pcb'); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save('core.kicad_pcb')" 2>/dev/null || true
  fi
  $CLI pcb drc --format json --severity-all -o rn.json core.kicad_pcb >/dev/null 2>&1
  python3 $T/ratsnest_plan.py rn.json plan.json rplan.json
  if grep -q '"pairs": \[\]' rplan.json; then [ $round -ge 4 ] && break; continue; fi
  GR_GRID=0.0625 GR_MAXEXP=3000000 $PY $T/incroute.py core.kicad_pcb $W/rplan.json core.kicad_pcb 2>&1 | grep -v -E "Debug|swig|note:" | grep -E "FAIL|incremental" || true
done
$PY -c "
import pcbnew
b=pcbnew.LoadBoard('core.kicad_pcb'); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save('core.kicad_pcb')" 2>/dev/null || true
# GND vias in a clearance error are dropped; GND pads whose fill island got boxed in by later routes are routed
# to the main ground (review 7)
$CLI pcb drc --format json --severity-all -o drc.json core.kicad_pcb >/dev/null 2>&1
$PY $T/drop_bad_vias.py core.kicad_pcb drc.json 2>&1 | grep -v -E "Debug|swig" || true
$PY $T/gnd_orphans.py core.kicad_pcb plan.json gplan.json 2>&1 | grep -v -E "Debug|swig" || true
if ! grep -q '"pairs": \[\]' gplan.json; then
  GR_GRID=0.0625 GR_MAXEXP=3000000 $PY $T/incroute.py core.kicad_pcb $W/gplan.json core.kicad_pcb 2>&1 | grep -v -E "Debug|swig|note:" | grep -E "FAIL|incremental" || true
fi
$PY -c "
import pcbnew
b=pcbnew.LoadBoard('core.kicad_pcb'); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save('core.kicad_pcb')" 2>/dev/null || true
python3 $T/gnd_rescue.py $W/core.kicad_pcb $PY $CLI 2>&1 | grep -v -E "Debug|swig" || true
$CLI pcb drc --format json --severity-all -o drc.json core.kicad_pcb >/dev/null 2>&1
$PY $T/bridge_gaps.py core.kicad_pcb drc.json 0.5 2>&1 | grep -v -E "Debug|swig" || true
# trim the old UART tails beyond the new junctions: split at tees first so only free ends are removed
SAFE=1 python3 $T/kicad_dangling.py $W/core.kicad_pcb $PY $CLI P0.22,P1.00 33,17,58,40
cat >> core.kicad_dru <<'DRU'

# USB-C receptacle (TYPE-C 16PIN 2MD(073), LCSC C2765186): the vendor land pattern puts the outer GND pads
# 0.17 mm from the plastic locating posts (NPTH). Accept the vendor pattern for these two parts only.
(rule "hole_clearance_default"
  (constraint hole_clearance (min 0.2)))
(rule "usbc_vendor_land_pattern"
  (condition "A.Type == 'Pad' && B.Type == 'Pad' && ((A.memberOfFootprint('USB') && B.memberOfFootprint('USB')) || (A.memberOfFootprint('J2') && B.memberOfFootprint('J2')))")
  (constraint hole_clearance (min 0.15)))
DRU
python3 -c "
import json; p='core.kicad_pro'; d=json.load(open(p)); d['board']['design_settings']['rules']['min_hole_clearance']=0.15; json.dump(d,open(p,'w'),indent=2)"
$CLI pcb drc --format json --severity-all -o drc.json core.kicad_pcb >/dev/null 2>&1
$CLI pcb drc --format json --severity-all -o drc.json core.kicad_pcb >/dev/null 2>&1
N=12 python3 $T/drcsum.py drc.json
