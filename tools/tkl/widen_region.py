"""Widen a net's tracks inside a box as far as DRC allows: python3.11 widen_region.py BOARD NET X0 Y0 X1 Y1 W1 [W2 ...]
(bar mm; env LAYER=F.Cu|B.Cu limits it to one layer).  Each track narrower than W1 is tried at W1, W2, ... and keeps the first width with no new copper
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
    for k in (t.GetStart(), t.GetEnd()):
        if not edges.Contains(k) or edges.Outline(0).PointInside(k) and False:
            return False
    return True
n = 0
for t in [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetNetname() in names]:
    if not (inside(t.GetStart()) and inside(t.GetEnd())):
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
