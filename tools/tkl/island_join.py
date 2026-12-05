"""Join GND copper islands (groups of fill polygons, vias, tracks and pads not connected to the main ground) to the
main ground with one short straight track: from each GND via / pad of the island to the nearest points of the main
group's fill on the same layer.  A candidate is kept only if KiCad's unconnected count drops and the DRC error count
does not rise.  python3 island_join.py BOARD PY CLI   (PY = KiCad's python, CLI = kicad-cli)"""
import sys, json, subprocess, os, shutil
pcb, PY, CLI = sys.argv[1:4]

FIND = r'''
import sys, json, math
import pcbnew
from pcbnew import ToMM, FromMM, VECTOR2I
b = pcbnew.LoadBoard(sys.argv[1])
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
LAY = {pcbnew.F_Cu: 'F.Cu', pcbnew.B_Cu: 'B.Cu'}
polys = []
for z in b.Zones():
    if z.GetNetname() != 'GND' or z.GetIsRuleArea():
        continue
    for lay in LAY:
        if z.IsOnLayer(lay):
            fp = z.GetFilledPolysList(lay)
            for i in range(fp.OutlineCount()):
                polys.append((lay, fp.Outline(i)))
par = list(range(len(polys)))
def f(i):
    while par[i] != i:
        par[i] = par[par[i]]; i = par[i]
    return i
def u(a, c):
    par[f(a)] = f(c)
def hits(pt, layers):
    return [k for k, (lay, ol) in enumerate(polys) if lay in layers and ol.PointInside(pt)]
anchors = []        # (layers, position, polygons touched)
for t in b.GetTracks():
    if t.GetNetname() != 'GND':
        continue
    if t.GetClass() == 'PCB_VIA':
        hs = hits(t.GetPosition(), LAY); anchors.append((list(LAY), t.GetPosition(), hs))
    else:
        hs = sorted(set(hits(t.GetStart(), [t.GetLayer()]) + hits(t.GetEnd(), [t.GetLayer()])))
    for k in hs[1:]:
        u(hs[0], k)
for fp_ in b.GetFootprints():
    for p in fp_.Pads():
        if p.GetNetname() != 'GND':
            continue
        ls = [l for l in LAY if p.IsOnLayer(l)]
        hs = hits(p.GetPosition(), ls); anchors.append((ls, p.GetPosition(), hs))
        for k in hs[1:]:
            u(hs[0], k)
area = {}
for k, (lay, ol) in enumerate(polys):
    area[f(k)] = area.get(f(k), 0) + ol.Area()
main = max(area, key=area.get)
out = []
for ls, pos, hs in anchors:
    if not hs or f(hs[0]) == main:
        continue
    for lay in ls:
        mains = [ol for k, (l2, ol) in enumerate(polys) if l2 == lay and f(k) == main]
        cands = []
        for ol in mains:
            for j in range(ol.PointCount()):
                q = ol.CPoint(j)
                d = math.hypot(ToMM(q.x - pos.x), ToMM(q.y - pos.y))
                if d < 5.0:
                    # step 0.35 mm into the fill along the segment, so the track end lands inside the copper
                    s = min(1.0, (d + 0.35) / d) if d > 0 else 1.0
                    e = VECTOR2I(int(pos.x + (q.x - pos.x) * s), int(pos.y + (q.y - pos.y) * s))
                    if ol.PointInside(e):
                        cands.append((d, ToMM(e.x), ToMM(e.y)))
        cands.sort()
        for d, x, y in cands[:12]:
            out.append({'layer': LAY[lay], 'a': [ToMM(pos.x), ToMM(pos.y)], 'b': [x, y], 'd': d})
# stitching-via candidates: points inside an island's fill where the other layer's main fill lies underneath
for k, (lay, ol) in enumerate(polys):
    if f(k) == main:
        continue
    other = [o2 for j, (l2, o2) in enumerate(polys) if l2 != lay and f(j) == main]
    bb = ol.BBox()
    step = FromMM(0.25)
    y = bb.GetTop()
    while y <= bb.GetBottom():
        x = bb.GetLeft()
        while x <= bb.GetRight():
            pt = VECTOR2I(x, y)
            ring = [VECTOR2I(int(x + FromMM(0.45) * math.cos(a)), int(y + FromMM(0.45) * math.sin(a)))
                    for a in [i * math.pi / 4 for i in range(8)]]
            if all(ol.PointInside(q) for q in [pt] + ring) and any(all(o2.PointInside(q) for q in [pt] + ring) for o2 in other):
                out.append({'via': [ToMM(x), ToMM(y)], 'd': 0.0})
            x += step
        y += step
out.sort(key=lambda c: c['d'])
json.dump(out, open(sys.argv[2], 'w'))
print('island_join: %d candidates' % len(out))
'''

ADD = r'''
import sys, json
import pcbnew
from pcbnew import FromMM, VECTOR2I
b = pcbnew.LoadBoard(sys.argv[1]); c = json.loads(sys.argv[2])
if 'via' in c:
    v = pcbnew.PCB_VIA(b); v.SetPosition(VECTOR2I(FromMM(c['via'][0]), FromMM(c['via'][1])))
    v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3)); v.SetNet(b.FindNet('GND')); b.Add(v); b.Save(sys.argv[1]); sys.exit()
t = pcbnew.PCB_TRACK(b)
t.SetStart(VECTOR2I(FromMM(c['a'][0]), FromMM(c['a'][1]))); t.SetEnd(VECTOR2I(FromMM(c['b'][0]), FromMM(c['b'][1])))
t.SetWidth(FromMM(0.3)); t.SetLayer(b.GetLayerID(c['layer'])); t.SetNet(b.FindNet('GND')); b.Add(t)
b.Save(sys.argv[1])
'''


def py(code, *args):
    f = pcb + '.py'
    open(f, 'w').write(code)
    r = subprocess.run([PY, f] + list(args), capture_output=True, text=True)
    os.remove(f)
    return r.stdout


def drc():
    subprocess.run([CLI, 'pcb', 'drc', '--refill-zones', '--format', 'json', '-o', pcb + '.j', pcb], capture_output=True)
    d = json.load(open(pcb + '.j')); os.remove(pcb + '.j')
    return len(d['unconnected_items']), sum(1 for v in d['violations'] if v['severity'] == 'error')


u0, e0 = drc()
for rnd in range(6):
    if u0 == 0:
        break
    print(py(FIND, pcb, pcb + '.c').strip())
    cands = json.load(open(pcb + '.c')); os.remove(pcb + '.c')
    vias = [c for c in cands if 'via' in c]
    cands = [c for c in cands if 'via' not in c][:30] + vias[::max(1, len(vias) // 20)][:20]
    done = False
    for c in cands:
        shutil.copy(pcb, pcb + '.bak')
        py(ADD, pcb, json.dumps(c))
        u1, e1 = drc()
        if u1 < u0 and e1 <= e0:
            print('  joined: %s (unconnected %d -> %d)' % (c, u0, u1))
            u0, e0, done = u1, e1, True
            os.remove(pcb + '.bak')
            break
        shutil.move(pcb + '.bak', pcb)
    if not done:
        break
print('island_join: unconnected %d errors %d' % (u0, e0))
