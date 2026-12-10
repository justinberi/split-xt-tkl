"""Split TKL review 26, after eco_s3_board.py: prune the master's own copper (the locked fan-out from the interface
vias included) left hanging where an E73 pad was, back from the loose end to the first junction, via or pad.  Only
items that were on the board before the ECO and only nets the ECO reroutes are looked at, so the lanes the ECO added
(which end loose on purpose, for the router) stay; interface vias (y 41.2, their other side is the half) stay.
KiCad python: python3.11 eco_s3_prune.py BOARD.kicad_pcb BOARD.kicad_pcb.s3prune.json"""
import sys, json
import pcbnew
from pcbnew import FromMM, ToMM

PCB = sys.argv[1]
d = json.load(open(sys.argv[2]))
orig, route = set(d['orig']), set(d['route'])
b = pcbnew.LoadBoard(PCB)
padsof = {}
for g in b.GetFootprints():
    for p in g.Pads():
        padsof.setdefault(p.GetNetname(), []).append(p)
# everything is read off the untouched board first and the prune worked out on that copy: removing items between
# passes leaves pcbnew's python proxies of the rest unusable
items = {}
for t in b.GetTracks():
    u = t.m_Uuid.AsString()
    via = t.GetClass() == 'PCB_VIA'
    items[u] = dict(obj=t, via=via, net=t.GetNetname(), layer=None if via else t.GetLayer(),
                    s=t.GetPosition() if via else t.GetStart(), e=t.GetPosition() if via else t.GetEnd(),
                    w=t.GetWidth(pcbnew.F_Cu) if via else t.GetWidth())
bynet = {}
for u, it in items.items():
    bynet.setdefault(it['net'], []).append(u)
padhit = {}
def onpad(net, layer, q):
    k = (net, layer, q.x, q.y)
    if k not in padhit:
        padhit[k] = any((layer is None or p.IsOnLayer(layer)) and p.HitTest(q) for p in padsof.get(net, []))
    return padhit[k]
gone = set()
def held(e, u):
    t = items[u]
    for o in bynet[t['net']]:
        if o == u or o in gone:
            continue
        it = items[o]
        if it['via']:
            if (it['s'] - e).EuclideanNorm() <= it['w'] // 2:
                return True
        elif it['layer'] == t['layer']:
            ends = (it['s'], it['e'])
            if any((q - e).EuclideanNorm() < FromMM(0.01) for q in ends):
                return True
            if not any((q - r).EuclideanNorm() < FromMM(0.01) for q in ends for r in (t['s'], t['e'])) \
                    and pcbnew.SEG(*ends).Distance(e) <= it['w'] // 2:
                return True
    return onpad(t['net'], t['layer'], e)
while True:
    loose = []
    for u, t in items.items():
        if u in gone or u not in orig or t['net'] not in route:
            continue
        if not t['via']:
            if not (held(t['s'], u) and held(t['e'], u)):
                loose.append(u)
        elif abs(ToMM(t['s'].y) - 41.2) >= 0.05:          # interface vias: their other side is the half
            runs = [o for o in bynet[t['net']] if o not in gone and not items[o]['via'] and
                    min((items[o]['s'] - t['s']).EuclideanNorm(), (items[o]['e'] - t['s']).EuclideanNorm()) <= FromMM(0.1)]
            if len(runs) <= 1 and not onpad(t['net'], None, t['s']):
                loose.append(u)
    if not loose:
        break
    gone |= set(loose)
for u in gone:
    b.Remove(items[u]['obj'])
pruned = len(gone)
b.BuildConnectivity()
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
print('pruned hanging master copper:', pruned)
