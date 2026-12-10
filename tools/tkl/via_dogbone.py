"""Move one via, dragging the track ends that meet it; optionally leave a stub back to where it was (a dog-bone).

KiCad python:  python3.11 via_dogbone.py BOARD X Y NX NY [STUB_LAYER STUB_WIDTH]
The via at (X, Y) (within 2 µm) goes to (NX, NY); the tracks of its net that end at (X, Y) end at (NX, NY).  With
STUB_LAYER (F.Cu / B.Cu) a track of STUB_WIDTH mm runs from (NX, NY) back to (X, Y), so a via that sat in a pad keeps
its joint to that pad.  The lock state follows the via.  Review 26: vias left in small pads after bar_polish.py
(left bar U111.6, left half C104.2, right half U101.61, moved between the module's ground pads).  Run it on the bar master and on the half
(at the half's offset) alike, then DRC and bar_match.py.
"""
import sys
import pcbnew
from pcbnew import FromMM, ToMM

B = sys.argv[1]
x, y, nx, ny = map(float, sys.argv[2:6])
b = pcbnew.LoadBoard(B)
P0 = pcbnew.VECTOR2I(FromMM(x), FromMM(y))
Q = pcbnew.VECTOR2I(FromMM(nx), FromMM(ny))
vias = [v for v in b.GetTracks() if v.GetClass() == 'PCB_VIA' and (v.GetPosition() - P0).EuclideanNorm() < 2000]
assert len(vias) == 1, 'vias at (%.3f, %.3f): %d' % (x, y, len(vias))
v = vias[0]
P = v.GetPosition()
n = 0
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA' or t.GetNetCode() != v.GetNetCode():
        continue
    if t.GetStart() == P:
        t.SetStart(Q); n += 1
    if t.GetEnd() == P:
        t.SetEnd(Q); n += 1
v.SetPosition(Q)
if len(sys.argv) > 7:
    s = pcbnew.PCB_TRACK(b)
    s.SetStart(Q); s.SetEnd(P); s.SetWidth(FromMM(float(sys.argv[7])))
    s.SetLayer(b.GetLayerID(sys.argv[6])); s.SetNet(v.GetNet()); s.SetLocked(v.IsLocked())
    b.Add(s)
b.Save(B)
print('via_dogbone: %s %s (%.3f, %.3f) -> (%.3f, %.3f), %d track ends%s' % (B.split('/')[-1], v.GetNetname(), ToMM(P.x), ToMM(P.y),
      nx, ny, n, ', stub on ' + sys.argv[6] if len(sys.argv) > 7 else ''))
