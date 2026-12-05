"""Remove near-collinear same-net joints (< MAXDEG, default 6 deg) that fix_acute.py leaves: when two segments leave a
point almost along each other, the shorter one's far end Q lies on the longer one.  The long segment is split at Q's
projection P, the short segment is dropped and a tiny Q -> P joint keeps whatever is attached at Q.
KiCad python:  python3.11 fix_sliver_joints.py BOARD.kicad_pcb [MAXDEG=6]"""
import sys, math, collections
import pcbnew
from pcbnew import ToMM, VECTOR2I
path = sys.argv[1]; MAXDEG = float(sys.argv[2]) if len(sys.argv) > 2 else 6
b = pcbnew.LoadBoard(path)
ends = collections.defaultdict(list)
for t in b.GetTracks():
    if t.GetClass() == 'PCB_TRACK' and t.GetLength() > 0:
        for p, q in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())):
            ends[(p.x, p.y, t.GetLayer(), t.GetNetCode())].append((t, q))
todo, used = [], set()
for (x, y, L, net), lst in ends.items():
    for i in range(len(lst)):
        for j in range(i + 1, len(lst)):
            (t1, q1), (t2, q2) = lst[i], lst[j]
            d = abs(math.degrees(math.atan2(q1.y - y, q1.x - x) - math.atan2(q2.y - y, q2.x - x))) % 360
            if min(d, 360 - d) < MAXDEG and id(t1) not in used and id(t2) not in used:
                (lt, lq), (st, sq) = ((t1, q1), (t2, q2)) if t1.GetLength() >= t2.GetLength() else ((t2, q2), (t1, q1))
                todo.append((VECTOR2I(x, y), lt, lq, st, sq)); used |= {id(t1), id(t2)}
new = []
for X, lt, lq, st, sq in todo:
    seg = pcbnew.SEG(X, lq); P = seg.NearestPoint(sq)
    w, lay, nc = lt.GetWidth(), lt.GetLayer(), lt.GetNetCode()
    new += [(X, P, w, lay, nc), (P, lq, w, lay, nc), (sq, P, st.GetWidth(), lay, nc)]
    print('joint %s at (%.2f, %.2f): split at (%.3f, %.3f), dropped %.2f mm' % (lt.GetNetname(), ToMM(X.x), ToMM(X.y), ToMM(P.x), ToMM(P.y), ToMM(st.GetLength())))
for _, lt, _, st, _ in todo:
    b.Remove(lt); b.Remove(st)
for a, z, w, lay, nc in new:
    if a != z:
        t = pcbnew.PCB_TRACK(b); t.SetStart(a); t.SetEnd(z); t.SetWidth(w); t.SetLayer(lay); t.SetNetCode(nc); b.Add(t)
b.Save(path); print('fix_sliver_joints:', len(todo))
