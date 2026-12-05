"""Worst-case VCC_RGB drop: resistance network of the net's tracks (1 oz, 35 um), vias 1 mOhm, the zone ignored.
Source = LED102 VDD region on the bar (U103 output). Each key LED draws I_LED; solve node voltages (Gauss-Seidel).
python3.11 rgb_drop.py BOARD I_LED_mA OUT.json   then   rgb_solve.py OUT.json  (numpy + scipy, e.g. a uv venv;
env TH=0.3 writes OUT.json.hot: key-side segments narrower than 0.45 mm carrying >= TH A, for widen_region SEGS=)"""
import sys, pcbnew, collections, math
from pcbnew import ToMM
b = pcbnew.LoadBoard(sys.argv[1]); I = float(sys.argv[2]) / 1000
RHO, T = 1.72e-8, 35e-6
def k(p): return (round(ToMM(p.x), 2), round(ToMM(p.y), 2))
G = collections.defaultdict(dict)
def add(a, c, r):
    if a == c: return
    g = 1 / max(r, 1e-6); G[a][c] = G[a].get(c, 0) + g; G[c][a] = G[c].get(a, 0) + g
tr = [t for t in b.GetTracks() if t.GetNetname() == 'VCC_RGB']
segs = [(k(t.GetStart()), k(t.GetEnd()), ToMM(t.GetWidth()), t.GetLayer()) for t in tr if t.GetClass() == 'PCB_TRACK']
ends = set(e for a, c, w, l in segs for e in (a, c))
nodes = set(ends)
for a, c, w, l in segs:
    dx, dy = c[0] - a[0], c[1] - a[1]; LL = dx * dx + dy * dy
    on = [a, c]
    if LL > 0:
        for e in ends:
            t = ((e[0] - a[0]) * dx + (e[1] - a[1]) * dy) / LL
            if 0 < t < 1:
                fx, fy = a[0] + t * dx, a[1] + t * dy
                if math.hypot(fx - e[0], fy - e[1]) <= w / 2:
                    on.append(e)
    on.sort(key=lambda e: (e[0] - a[0]) * dx + (e[1] - a[1]) * dy)
    for p1, p2 in zip(on, on[1:]):
        r = RHO * math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / 1000 / (w / 1000 * T)
        add(p1, p2, r)
pads = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == 'VCC_RGB']
# tie nodes inside a pad / via together
for p in pads:
    inside = [n for n in nodes if p.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(n[0]), pcbnew.FromMM(n[1])), pcbnew.FromMM(0.15))]
    pk = ('pad', p.GetParentFootprint().GetReference(), p.GetNumber())
    for n in inside: add(pk, n, 1e-4)
for v in tr:
    if v.GetClass() == 'PCB_VIA':
        c = v.GetPosition(); rr = v.GetWidth(pcbnew.F_Cu) / 2
        inside = [n for n in nodes if math.hypot(pcbnew.FromMM(n[0]) - c.x, pcbnew.FromMM(n[1]) - c.y) <= rr + 1000]
        for n in inside: add(('via', k(c)), n, 1e-3)
# source: U103 output pad(s) on VCC_RGB
src = [n for n in G if n[0] == 'pad' and n[1] == 'U103']
loads = {n: I for n in G if n[0] == 'pad' and n[1].startswith('LED') and n[1] not in ('LED101', 'LED102', 'LED103')}
print('source', src, 'loads', len(loads), 'total %.2f A' % (I * len(loads)))
import json
names = list(G); idx = {n: i for i, n in enumerate(names)}
json.dump({'names': [list(map(str, n)) for n in names], 'edges': [[idx[a], idx[c], g] for a in G for c, g in G[a].items() if idx[a] < idx[c]],
           'src': [idx[n] for n in src], 'loads': {str(idx[n]): v for n, v in loads.items()}}, open(sys.argv[3], 'w'))
