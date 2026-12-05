"""List acute track junctions (two same-net same-layer segments sharing an end at < MAXDEG degrees): acid traps / hairpins.
KiCad python: python3.11 acute.py BOARD.kicad_pcb [MAXDEG=30]   (bar mm = board - 20)"""
import sys, math, collections
import pcbnew
from pcbnew import ToMM
b = pcbnew.LoadBoard(sys.argv[1]); MAXDEG = float(sys.argv[2]) if len(sys.argv) > 2 else 30
ends = collections.defaultdict(list)
for t in b.GetTracks():
    if t.GetClass() != 'PCB_TRACK' or t.GetLength() == 0:
        continue
    for p, q in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())):
        ends[(p.x, p.y, t.GetLayer(), t.GetNetCode())].append((t, q))
n = 0
for (x, y, L, net), lst in ends.items():
    for i in range(len(lst)):
        for j in range(i + 1, len(lst)):
            (t1, q1), (t2, q2) = lst[i], lst[j]
            a1 = math.atan2(q1.y - y, q1.x - x); a2 = math.atan2(q2.y - y, q2.x - x)
            d = abs(math.degrees(a1 - a2)) % 360; d = min(d, 360 - d)
            if d < MAXDEG:
                n += 1
                print('%5.1f deg %-12s %s at (%.2f, %.2f) lens %.2f / %.2f' % (d, t1.GetNetname().replace('/core/', ''), b.GetLayerName(L),
                      ToMM(x) - 20, ToMM(y) - 20, ToMM(t1.GetLength()), ToMM(t2.GetLength())))
print('acute junctions:', n)
