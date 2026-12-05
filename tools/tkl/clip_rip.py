"""Remove a net's copper inside a square around a point, cutting tracks that cross the square's edge, so incroute.py
only re-routes the short gap (rip_region.py removes whole segments, which can be 50 mm long).
KiCad python:  python3.11 clip_rip.py BOARD.kicad_pcb NET CX CY HALF        (board mm; NET with or without /core/)"""
import sys
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

path, net = sys.argv[1], sys.argv[2]
cx, cy, h = map(float, sys.argv[3:6])
x0, y0, x1, y1 = cx - h, cy - h, cx + h, cy + h
b = pcbnew.LoadBoard(path)
names = {net, '/core/' + net}
inside = lambda x, y: x0 < x < x1 and y0 < y < y1


def clip(ax, ay, bx, by):
    """parameter range [t0, t1] of segment a->b inside the box (Liang-Barsky), or None"""
    t0, t1 = 0.0, 1.0
    dx, dy = bx - ax, by - ay
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
        if p == 0:
            if q < 0:
                return None
        else:
            r = q / p
            if p < 0:
                t0 = max(t0, r)
            else:
                t1 = min(t1, r)
    return (t0, t1) if t0 < t1 else None


TR = list(b.GetTracks()); REMOVE, ADD = [], []
for t in TR:
    if t.GetNetname() not in names or t.IsLocked():
        continue
    if t.GetClass() == 'PCB_VIA':
        p = t.GetPosition()
        if inside(ToMM(p.x), ToMM(p.y)):
            REMOVE.append(t)
        continue
    if t.GetClass() != 'PCB_TRACK':
        continue
    ax, ay, bx, by = ToMM(t.GetStart().x), ToMM(t.GetStart().y), ToMM(t.GetEnd().x), ToMM(t.GetEnd().y)
    c = clip(ax, ay, bx, by)
    if not c:
        continue
    t0, t1 = c
    P = lambda s: VECTOR2I(FromMM(ax + (bx - ax) * s), FromMM(ay + (by - ay) * s))
    for s0, s1 in ((0.0, t0), (t1, 1.0)):          # the parts outside the box stay
        if s1 - s0 > 1e-6 and ((bx - ax) ** 2 + (by - ay) ** 2) ** .5 * (s1 - s0) > 0.01:
            n = pcbnew.PCB_TRACK(b); n.SetStart(P(s0)); n.SetEnd(P(s1)); n.SetWidth(t.GetWidth()); n.SetLayer(t.GetLayer()); n.SetNet(t.GetNet())
            ADD.append(n)
    REMOVE.append(t)
for t in REMOVE:
    b.Remove(t)
for n in ADD:
    b.Add(n)
b.Save(path)
print('clip_rip %s: removed %d, kept %d outside pieces' % (net, len(REMOVE), len(ADD)))
