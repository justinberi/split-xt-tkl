"""Move a via and drag every track end that sat on its copper (any layer) to the new centre.
python3.11 move_via.py BOARD X Y NX NY [DX DY]   (bar mm = board mm - 20; DX DY: offset of the bar inside BOARD,
e.g. a half that holds the bar shifted).  The via may be locked (a bar copy in a half); nothing else is touched."""
import sys
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

b = pcbnew.LoadBoard(sys.argv[1])
x, y, nx, ny = (float(v) for v in sys.argv[2:6])
dx, dy = (float(sys.argv[6]), float(sys.argv[7])) if len(sys.argv) > 7 else (0.0, 0.0)
P = VECTOR2I(FromMM(x + 20 + dx), FromMM(y + 20 + dy)); N = VECTOR2I(FromMM(nx + 20 + dx), FromMM(ny + 20 + dy))
vs = [v for v in b.GetTracks() if v.GetClass() == 'PCB_VIA' and (v.GetPosition() - P).EuclideanNorm() < FromMM(0.03)]
assert len(vs) == 1, ('vias found', len(vs))
v = vs[0]; r = max(v.GetWidth(pcbnew.F_Cu), v.GetWidth(pcbnew.B_Cu)) // 2; P = v.GetPosition()
n = 0
for t in b.GetTracks():
    if t.GetClass() != 'PCB_TRACK' or t.GetNetCode() != v.GetNetCode():
        continue
    if (t.GetStart() - P).EuclideanNorm() <= r:
        t.SetStart(N); n += 1
    if (t.GetEnd() - P).EuclideanNorm() <= r:
        t.SetEnd(N); n += 1
v.SetPosition(N)
for t in [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetLength() == 0]:
    b.Remove(t)
b.Save(sys.argv[1]); print('move_via %s: (%.2f, %.2f) -> (%.2f, %.2f), %d track ends dragged' % (v.GetNetname(), x, y, nx, ny, n))
