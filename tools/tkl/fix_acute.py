"""Remove acute same-net junctions (hairpins / acid traps) and collinear duplicate segments.

For two same-net, same-layer segments that share an end P at less than MAXDEG degrees (short leg S = P->qs, long leg
G = P->qg):
  * qs within G's copper (distance <= G.width/2): S only doubles G -> G's end moves from P to qs and S is deleted
    (KiCad connects tracks at their ends only); skipped when anything else meets at P;
  * otherwise: replace S by qs -> F, F = qs's foot on G (a right-angle tee instead of the hairpin).
Locked items are left alone.  KiCad python: python3.11 fix_acute.py BOARD.kicad_pcb [MAXDEG=25]"""
import sys, math, collections
import pcbnew
from pcbnew import ToMM, VECTOR2I

b = pcbnew.LoadBoard(sys.argv[1]); MAXDEG = float(sys.argv[2]) if len(sys.argv) > 2 else 25


def foot(p, a, c):
    dx, dy = c.x - a.x, c.y - a.y; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0.0, min(1.0, ((p.x - a.x) * dx + (p.y - a.y) * dy) / L))
    return VECTOR2I(int(a.x + t * dx), int(a.y + t * dy)), t


fixed = 0
todo = []
vias = [v for v in b.GetTracks() if v.GetClass() == 'PCB_VIA']
pads = [p for f in b.GetFootprints() for p in f.Pads()]
for _round in range(1):           # one pass per run (removing items invalidates the track list): rerun until 0
    ends = collections.defaultdict(list)
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_TRACK' and t.GetLength() > 0:
            for p, q in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())):
                ends[(p.x, p.y, t.GetLayer(), t.GetNetCode())].append((t, q))
    done, gone = 0, set()
    for (x, y, L, net), lst in ends.items():
        P = VECTOR2I(x, y)
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                (t1, q1), (t2, q2) = lst[i], lst[j]
                if id(t1) in gone or id(t2) in gone:
                    continue
                a1 = math.atan2(q1.y - y, q1.x - x); a2 = math.atan2(q2.y - y, q2.x - x)
                d = abs(math.degrees(a1 - a2)) % 360; d = min(d, 360 - d)
                if d >= MAXDEG:
                    continue
                (S, qs), (G, qg) = ((t1, q1), (t2, q2)) if t1.GetLength() <= t2.GetLength() else ((t2, q2), (t1, q1))
                if S.IsLocked():
                    continue
                F, tpar = foot(qs, P, qg)
                dist = (qs - F).EuclideanNorm()
                busy = len(lst) != 2 or any(v.GetPosition() == P for v in vias) or \
                    any(pd.IsOnLayer(L) and pd.HitTest(P) for pd in pads)
                if dist <= G.GetWidth() // 2:
                    # S only doubles G, but KiCad joins tracks at their ends: G takes S's far end (qs) as its own
                    # end, so whatever S reached at qs stays connected; with something else at P, leave it
                    if busy or G.IsLocked():
                        continue
                    if (G.GetStart().x, G.GetStart().y) == (x, y):
                        G.SetStart(qs)
                    else:
                        G.SetEnd(qs)
                    todo.append(S); gone.add(id(S)); gone.add(id(G)); done += 1
                    print('  removed %s leg at (%.2f, %.2f)' % (S.GetNetname().replace('/core/', ''), ToMM(x) - 20, ToMM(y) - 20))
                elif 0 < tpar < 1:
                    # move S's shared end from P to the foot on G; G's end leaves P for F too when nothing else
                    # meets at P (else G would keep a dangling P..F stub)
                    if not busy and G.IsLocked():
                        continue
                    for T in ((S,) if busy else (S, G)):      # something else holds P: G keeps its end there
                        if (T.GetStart().x, T.GetStart().y) == (x, y):
                            T.SetStart(F)
                        else:
                            T.SetEnd(F)
                    gone.add(id(G))
                    gone.add(id(S)); done += 1
                    print('  tee  %s at (%.2f, %.2f)' % (S.GetNetname().replace('/core/', ''), ToMM(x) - 20, ToMM(y) - 20))
    fixed += done
    if not done:
        break
# collinear duplicates: a segment lying wholly inside another same-net same-layer segment of at least its width
tracks = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
dups = 0
removed = set()
for t in tracks:
    if t.IsLocked():
        continue
    for o in tracks:
        if o is t or id(o) in removed or id(t) in gone or id(o) in gone or o.GetLayer() != t.GetLayer() or o.GetNetCode() != t.GetNetCode() or o.GetWidth() < t.GetWidth():
            continue
        if o.GetLength() < t.GetLength() or (o.GetLength() == t.GetLength() and o.GetWidth() == t.GetWidth() and
                                             o.m_Uuid.AsString() > t.m_Uuid.AsString()):
            continue                         # equal twins: keep the one with the smaller uuid; else the wider one
        tol = (o.GetWidth() - t.GetWidth()) // 2 + 1000
        if all((p - foot(p, o.GetStart(), o.GetEnd())[0]).EuclideanNorm() <= tol for p in (t.GetStart(), t.GetEnd())):
            todo.append(t); removed.add(id(t)); dups += 1
            break
for t in todo:
    b.Remove(t)
b.Save(sys.argv[1]); print('fix_acute: %d hairpins, %d duplicate segments' % (fixed, dups))
