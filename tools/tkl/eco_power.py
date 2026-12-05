"""ECO on a routed board (core bar or half) for the split-TKL review fixes, without re-routing the whole bar:

* U103 IN + C108 (LED rail switch input): VBAT -> LDO_IN
* R106 (battery divider top): BAT_RAW -> VBAT
* R121 1M -> 10M (C7250); C110 / C111 -> 100nF 50 V (C307331)

Pads change net; old-net copper within clearance of a changed pad and the track branch that ran from each changed pad to the first junction / via / pad of the old net is
removed (it would now short), and the plan's routing then re-joins LDO_IN / VBAT / BAT_RAW with incroute.py.
KiCad python: python3.11 eco_power.py BOARD.kicad_pcb"""
import sys, collections
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
fps = {f.GetReference(): f for f in b.GetFootprints()}
pre = '/core/'
NETS = {(r, old): pre + new for r, old, new in
        [('U103', 'VBAT', 'LDO_IN'), ('C108', 'VBAT', 'LDO_IN'), ('R106', 'BAT_RAW', 'VBAT')]}
FIELDS = {'R121': ('10M', 'C7250', '0603WAF1005T5E'),
          'C110': ('100nF 50V', 'C307331', 'CL05B104KB54PNC'), 'C111': ('100nF 50V', 'C307331', 'CL05B104KB54PNC')}

key = lambda p: (p.x, p.y)
tracks = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
vias = {key(v.GetPosition()) for v in b.GetTracks() if v.GetClass() == 'PCB_VIA'}
allpads = [p for f in b.GetFootprints() for p in f.Pads()]
changed = []
for (ref, old), new in NETS.items():
    for p in fps[ref].Pads():
        if p.GetNetname() == pre + old:
            changed.append((p, pre + old))
            p.SetNet(b.FindNet(new))
            print('%s pad %s: %s -> %s' % (ref, p.GetNumber(), old, new))
for ref, (v, lcsc, mpn) in FIELDS.items():
    f = fps[ref]
    f.SetValue(v)
    for name, val in (('LCSC', lcsc), ('MPN', mpn)):
        for fld in f.GetFields():
            if fld.GetName() == name:
                fld.SetText(val)

ends = collections.defaultdict(list)
for t in tracks:
    ends[(key(t.GetStart()), t.GetLayer())].append(t)
    ends[(key(t.GetEnd()), t.GetLayer())].append(t)


def stop_at(pt, L, net, pad):
    if pt in vias or len(ends[(pt, L)]) != 2:
        return True
    return any(q is not pad and q.GetNetname() == net and q.IsOnLayer(L) and q.HitTest(pcbnew.VECTOR2I(*pt)) for q in allpads)


gone = set()
for pad, old in changed:
    for t in tracks:
        if id(t) in gone or t.GetNetname() != old or not pad.IsOnLayer(t.GetLayer()):
            continue
        for a, c in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())):
            if pad.HitTest(a):
                cur, pt = t, key(c)
                while True:
                    gone.add(id(cur))
                    if stop_at(pt, cur.GetLayer(), old, pad):
                        break
                    nxt = [o for o in ends[(pt, cur.GetLayer())] if id(o) not in gone]
                    if not nxt:
                        break
                    cur = nxt[0]
                    pt = key(cur.GetEnd()) if key(cur.GetStart()) == pt else key(cur.GetStart())
                break
# old-net copper that now sits too close to a changed pad (vias beside the pad, stubs into it)
CLR = pcbnew.FromMM(0.16)
items = tracks + [v for v in b.GetTracks() if v.GetClass() == 'PCB_VIA']
for pad, old in changed:
    for t in items:
        if id(t) in gone or t.GetNetname() != old:
            continue
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            if pad.IsOnLayer(L) and t.IsOnLayer(L) and pad.GetEffectiveShape(L).Collide(t.GetEffectiveShape(L), CLR):
                gone.add(id(t))
                break
for t in items:
    if id(t) in gone:
        b.Remove(t)
b.Save(sys.argv[1])
print('eco_power: %d pads changed, %d track segments removed' % (len(changed), len(gone)))
