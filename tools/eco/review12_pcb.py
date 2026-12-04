"""Review 12, layout ECO on the routed core bar (keeps all other routing).

KiCad python:  python3.11 review12_pcb.py CORE-BAR.kicad_pcb ZX66CORE_PRETTY PLAN_OUT.json

* SW101 -> PCM12 (right-angle) on the top edge at the bar's right end, lever over the edge
* LED103 (charge) / LED101 (status) -> LTST-S270 side-view LEDs on the top edge beside the switch, R105 / R110 below
* J103 -> BAT- / BAT+ plated pads where the old through-hole switch was (solderable from the top)
* U103 IN / C108 now on LDO_IN: their VBUS stubs are removed
Removed for re-routing: every track of the battery, VBAT and status-LED nets, the VBUS stubs above, and any unlocked
copper inside the new parts' areas.  Writes an incroute plan (PLAN_OUT) for those nets.
"""
import sys, json, math
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

BX, BY = 20.0, 20.0
pcb, pretty, plan_out = sys.argv[1:4]
b = pcbnew.LoadBoard(pcb)


def V(x, y):
    return VECTOR2I(FromMM(BX + x), FromMM(BY + y))


NEW = {   # ref: (footprint, value, (x, y), orientation after the flip to the back)
    'SW101': ('SW_SPDT_PCM12_GND', 'PCM12SMTR', (86.3, 2.2), 0),
    'LED101': ('LED_LiteOn_LTST-S270', 'LTST-S270KRKT', (79.0, 1.0), 180),
    'LED103': ('LED_LiteOn_LTST-S270', 'LTST-S270KRKT', (75.2, 1.0), 180),
    'J103': ('BAT_Pads_2P_P3.0mm_D1.0mm', 'BAT', (88.5, 12.5), 0),
}
MOVE = {'R110': ((79.0, 3.3), 0), 'R105': ((75.2, 3.3), 0)}
FIELDS = {
    'SW101': dict(LCSC='C221841', MPN='PCM12SMTR', Manufacturer='C&K', Datasheet='https://www.ckswitches.com/media/1424/pcm.pdf'),
    'LED101': dict(LCSC='C125114', MPN='LTST-S270KRKT', Manufacturer='Lite-On',
                   Datasheet='https://optoelectronics.liteon.com/upload/download/DS22-2000-210/LTST-S270KRKT.pdf'),
    'J103': dict(LCSC='', MPN='', Manufacturer='', Datasheet=''),
}
FIELDS['LED103'] = FIELDS['LED101']

# look everything up first (swig loses the type of footprints listed after a b.Add)
fps = {f.GetReference(): f for f in b.GetFootprints()}
old = {r: fps[r] for r in NEW}
mov = {r: fps[r] for r in MOVE}
info = {}
for r, f in old.items():
    nets = {}
    for p in f.Pads():
        if p.GetNumber():
            nets.setdefault(p.GetNumber(), p.GetNet())
    info[r] = (nets, f.GetPath(), f.GetSheetname(), f.GetSheetfile())
io = pcbnew.PCB_IO_KICAD_SEXPR()
new = {}
for r, (fpname, val, (x, y), rot) in NEW.items():
    nets, path, sname, sfile = info[r]
    n = io.FootprintLoad(pretty, fpname)
    n.SetFPIDAsString('zx66core:' + fpname)
    n.SetReference(r); n.SetValue(val)
    for k, v in FIELDS[r].items():
        n.SetField(k, v)
        fld = n.GetField(k)
        if fld:
            fld.SetVisible(False)
    n.SetPath(path); n.SetSheetname(sname); n.SetSheetfile(sfile)
    if r == 'J103':
        n.SetAttributes(n.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    b.Remove(old[r])
    b.Add(n)
    n.SetPosition(V(x, y))
    n.Flip(n.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    n.SetOrientationDegrees(rot)
    n.SetPosition(V(x, y))
    for p in n.Pads():
        if p.GetNumber() in nets:
            p.SetNet(nets[p.GetNumber()])
    new[r] = n
for r, ((x, y), rot) in MOVE.items():
    mov[r].SetOrientationDegrees(rot)
    mov[r].SetPosition(V(x, y))
for r in ('LED101', 'LED103'):                        # reference text below the resistor under each LED
    new[r].Reference().SetPosition(V(NEW[r][2][0] + {'LED101': 1.3, 'LED103': -1.3}[r], 5.0))
ldo = b.FindNet('/core/LDO_IN')
for r, pn in (('U103', '5'), ('C108', '1')):          # schematic: VBUS -> LDO_IN
    for q in fps[r].Pads():
        if q.GetNumber() == pn:
            q.SetNet(ldo)

# the switch lever must point at the top edge: signal pads further from the edge than the mounting tabs
sw = new['SW101']
ys = {p.GetNumber(): ToMM(p.GetPosition().y) - BY for p in sw.Pads() if p.GetNumber()}
sig = [ToMM(p.GetPosition().y) - BY for p in sw.Pads() if p.GetNumber() in ('1', '2', '3')]
tab = [ToMM(p.GetPosition().y) - BY for p in sw.Pads() if p.GetNumber() in ('4', '5')]
assert min(sig) > max(tab) - 2.3 and sum(sig) / 3 > sum(tab) / 4, ('SW101 lever not towards the edge', sig, tab)
print('SW101 pads y: signal %.2f, tabs %.2f..%.2f' % (sum(sig) / 3, min(tab), max(tab)))
# side-view LEDs: the lens (the 0.2 mm Fab line) must be on the edge side (smaller y) of the LED centre
# (on the back, orientation 0 mirrors the footprint's y axis)
for r in ('LED101', 'LED103'):
    f = new[r]
    ly = [ToMM(g.GetStart().y) for g in f.GraphicalItems() if g.GetClass() == 'PCB_SHAPE' and g.GetWidth() == FromMM(0.2)]
    assert ly and ly[0] < ToMM(f.GetPosition().y), (r, 'lens not towards the top edge')

# copper to clear: the new and moved parts' areas (+ margin)
areas = []
for f in list(new.values()) + list(mov.values()):
    bb = f.GetBoundingBox(False)
    bb.Inflate(FromMM(0.4))
    areas.append(bb)
RIP_ALL = {'Net-(J103-Pad2)', '/core/VBAT', '/core/LED_R', 'Net-(LED101--)', 'Net-(LED103--)', 'Net-(U102-CHRG)'}


def key(p):
    return (round(ToMM(p.x), 3), round(ToMM(p.y), 3))


# VBUS copper around U103 pin 5 / C108 pin 1 (now LDO_IN): remove the VBUS tracks in a box around the two parts;
# the router reconnects VBUS and LDO_IN
VBOX = (54.5, 62.2, 14.8, 18.7)


def in_vbox(t):
    for q in (t.GetStart(), t.GetEnd()):
        x, y = ToMM(q.x) - BX, ToMM(q.y) - BY
        if VBOX[0] <= x <= VBOX[1] and VBOX[2] <= y <= VBOX[3]:
            return True
    return False


stub = {t.m_Uuid.AsString() for t in b.GetTracks() if t.GetNetname() == '/core/VBUS' and in_vbox(t)}
removed = 0
route = set(RIP_ALL) | {'/core/LDO_IN', '/core/VBUS'}
for t in list(b.GetTracks()):
    n = t.GetNetname()
    hit = any(a.Intersects(t.GetBoundingBox()) for a in areas)
    st = t.m_Uuid.AsString() in stub
    if st or n in RIP_ALL or (hit and not t.IsLocked()):
        if hit and n not in RIP_ALL and not st and n:
            route.add(n)
        b.Remove(t); removed += 1
    elif hit:
        print('WARNING: locked %s of %s inside a new part area' % (t.GetClass(), n))
b.Save(pcb)
print('ECO: SW101 / LED101 / LED103 / J103 replaced, R105 / R110 moved, %d tracks/vias removed (%d VBUS stub segments)' % (removed, len(stub)))
route = sorted(route - {'GND'})     # GND: the pours, then gnd_orphans / gnd_rescue in eco_finish.sh
width = {'Net-(J103-Pad2)': 0.4, '/core/VBAT': 0.4, '/core/LDO_IN': 0.4, '/core/VBUS': 0.4}
json.dump({'rip': [], 'route': route, 'connect': {}, 'width': width, 'nogo': []}, open(plan_out, 'w'), indent=1)
print('plan:', route)
