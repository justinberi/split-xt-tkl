"""Add a track polyline (bar mm = board mm - 20): python3.11 add_track.py BOARD NET LAYER WIDTH x1 y1 x2 y2 [...]
LAYER F.Cu | B.Cu; a point written 'v' after its coordinates (x y v) also gets a 0.6/0.3 via there."""
import sys, pcbnew
from pcbnew import FromMM
b = pcbnew.LoadBoard(sys.argv[1]); net = sys.argv[2]
n = b.FindNet(net) or b.FindNet('/core/' + net); assert n, net
L = b.GetLayerID(sys.argv[3]); w = FromMM(float(sys.argv[4]))
pts, vias, a = [], [], sys.argv[5:]
i = 0
while i < len(a):
    p = pcbnew.VECTOR2I(FromMM(float(a[i]) + 20), FromMM(float(a[i + 1]) + 20)); pts.append(p); i += 2
    if i < len(a) and a[i] == 'v':
        vias.append(p); i += 1
for p, q in zip(pts, pts[1:]):
    t = pcbnew.PCB_TRACK(b); t.SetStart(p); t.SetEnd(q); t.SetWidth(w); t.SetLayer(L); t.SetNet(n); b.Add(t)
for p in vias:
    v = pcbnew.PCB_VIA(b); v.SetPosition(p); v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3)); v.SetNet(n); b.Add(v)
b.Save(sys.argv[1]); print('added %d segments, %d vias on %s' % (len(pts) - 1, len(vias), net))
