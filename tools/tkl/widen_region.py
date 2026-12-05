"""Widen a net's tracks inside a box as far as DRC allows: python3.11 widen_region.py BOARD NET X0 Y0 X1 Y1 W1 [W2 ...]
(bar mm; env LAYER=F.Cu|B.Cu limits it to one layer; env SEGS=file.json, a list of [.., .., [x,y], [x,y]] board-mm
end pairs, limits it to those segments, rounded to 0.01 mm).  Each track narrower than W1 is tried at W1, W2, ... and keeps the first width with no new copper
clearance problem (checked with the board's own copper shapes, CLR 0.15 mm + hole 0.21 mm)."""
import sys, os, pcbnew
from pcbnew import FromMM, ToMM
b = pcbnew.LoadBoard(sys.argv[1]); names = {sys.argv[2], '/core/' + sys.argv[2]}
x0, y0, x1, y1 = (float(v) + 20 for v in sys.argv[3:7]); widths = [float(v) for v in sys.argv[7:]]
CLR, HCLR, EDGE = FromMM(0.155), FromMM(0.21), FromMM(0.31)
inside = lambda p: x0 <= ToMM(p.x) <= x1 and y0 <= ToMM(p.y) <= y1
others = [t for t in b.GetTracks() if t.GetNetname() not in names]
pads = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() not in names or p.GetNetname() == '']
zones = []
edges = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(edges, False)
edge_segs = []                              # board outline and every cut-out (incl. the LED windows), as segments
for i in range(edges.OutlineCount()):
    for ch in [edges.Outline(i)] + [edges.Hole(i, h) for h in range(edges.HoleCount(i))]:
        edge_segs += [ch.CSegment(k) for k in range(ch.SegmentCount())]
def ok(t):
    L = t.GetLayer(); sh = t.GetEffectiveShape(L)
    for o in others:
        if o.IsOnLayer(L) and o.GetEffectiveShape(L).Collide(sh, CLR):
            return False
    for p in pads:
        if p.IsOnLayer(L) and p.GetEffectiveShape(L).Collide(sh, CLR):
            return False
        if p.HasHole() and p.GetEffectiveHoleShape().Collide(sh, HCLR):
            return False
    for e in edge_segs:
        if sh.Collide(e, EDGE - FromMM(0.01)):
            return False
    return True
import json
segs = None
if os.environ.get('SEGS'):
    segs = set()
    for *_, a, c in json.load(open(os.environ['SEGS'])):
        a = (round(float(a[0]), 2), round(float(a[1]), 2)); c = (round(float(c[0]), 2), round(float(c[1]), 2))
        segs |= {(a, c), (c, a)}
key = lambda p: (round(ToMM(p.x), 2), round(ToMM(p.y), 2))
def on(t, q):
    P = pcbnew.VECTOR2I(pcbnew.FromMM(q[0]), pcbnew.FromMM(q[1]))
    return t.GetEffectiveShape(t.GetLayer()).Collide(pcbnew.SHAPE_CIRCLE(P, 0), FromMM(0.006))
n = 0
for t in [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetNetname() in names]:
    if not (inside(t.GetStart()) and inside(t.GetEnd())):
        continue
    if segs is not None:
        # a hot list may hold sub-pieces of a track split at T-junctions: match if both ends lie on the track
        if (key(t.GetStart()), key(t.GetEnd())) not in segs and not any(
                on(t, a) and on(t, c) for a, c in segs):
            continue
    if os.environ.get('LAYER') and b.GetLayerName(t.GetLayer()) != os.environ['LAYER']:
        continue
    w0 = t.GetWidth()
    for w in widths:
        if FromMM(w) <= w0:
            break
        t.SetWidth(FromMM(w))
        if ok(t):
            n += 1; break
        t.SetWidth(w0)
b.Save(sys.argv[1]); print('widen_region: %d tracks widened' % n)
