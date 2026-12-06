"""Apply a local layout change from a regenerated half to the routed half (review 13: left row 4 without a gap).
Footprints listed (or every footprint whose position / orientation / value differs from GEN) are moved to GEN's
placement; 'hole X Y' keep-outs that GEN no longer has are replaced by GEN's; then all unlocked copper of every net
inside the box X0 Y0 X1 Y1 (board mm) is removed, cutting tracks at the box edge (as clip_rip.py), for re-routing.
KiCad python:  python3.11 eco_regen.py BOARD GEN X0 Y0 X1 Y1"""
import sys, os
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hole_keepouts

path, gen = sys.argv[1], sys.argv[2]
x0, y0, x1, y1 = map(float, sys.argv[3:7])
b, g = pcbnew.LoadBoard(path), pcbnew.LoadBoard(gen)
G = {f.GetReference(): f for f in g.GetFootprints()}
moved = []
for f in b.GetFootprints():
    n = G.get(f.GetReference())
    if n is None:
        continue
    if (f.GetPosition() != n.GetPosition() or abs(f.GetOrientationDegrees() - n.GetOrientationDegrees()) > 0.01
            or f.GetValue() != n.GetValue()):
        assert str(f.GetFPID().GetLibItemName()) == str(n.GetFPID().GetLibItemName()), f.GetReference()
        f.SetOrientationDegrees(n.GetOrientationDegrees()); f.SetPosition(n.GetPosition()); f.SetValue(n.GetValue())
        moved.append(f.GetReference())
print('moved', len(moved), sorted(moved))
want = {z.GetZoneName() for z in g.Zones() if z.GetIsRuleArea() and z.GetZoneName().startswith('hole ')}
have = {z.GetZoneName(): z for z in list(b.Zones()) if z.GetIsRuleArea() and z.GetZoneName().startswith('hole ')}
REMOVE, ADD = [have[k] for k in have if k not in want], []
for k in sorted(want - set(have)):
    _, hx, hy = k.split(); hole_keepouts.add(b, float(hx), float(hy))
print('keep-outs: removed %s, added %s' % (sorted(set(have) - want), sorted(want - set(have))))
inside = lambda x, y: x0 < x < x1 and y0 < y < y1


def clip(ax, ay, bx, by):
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


nt = 0
for t in list(b.GetTracks()):
    if t.IsLocked():
        continue
    if t.GetClass() == 'PCB_VIA':
        if inside(ToMM(t.GetPosition().x), ToMM(t.GetPosition().y)):
            REMOVE.append(t); nt += 1
        continue
    if t.GetClass() != 'PCB_TRACK':
        continue
    ax, ay, bx, by = ToMM(t.GetStart().x), ToMM(t.GetStart().y), ToMM(t.GetEnd().x), ToMM(t.GetEnd().y)
    c = clip(ax, ay, bx, by)
    if not c:
        continue
    t0, t1 = c
    P = lambda s: VECTOR2I(FromMM(ax + (bx - ax) * s), FromMM(ay + (by - ay) * s))
    for s0, s1 in ((0.0, t0), (t1, 1.0)):
        if ((bx - ax) ** 2 + (by - ay) ** 2) ** .5 * (s1 - s0) > 0.01:
            n = pcbnew.PCB_TRACK(b); n.SetStart(P(s0)); n.SetEnd(P(s1)); n.SetWidth(t.GetWidth()); n.SetLayer(t.GetLayer()); n.SetNet(t.GetNet())
            ADD.append(n)
    REMOVE.append(t); nt += 1
for t in REMOVE:
    b.Remove(t)
for n in ADD:
    b.Add(n)
b.Save(path)
print('copper in box: removed %d items, kept %d outside pieces' % (nt, len(ADD)))
