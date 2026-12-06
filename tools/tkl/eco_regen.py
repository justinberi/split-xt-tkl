"""Apply a local layout change from a regenerated half to the routed half (review 13: left row 4 without a gap;
review 16: the row-4 split between B and N, Fn2 retired).
Every footprint whose position / orientation / value differs from GEN is moved to GEN's placement (mounting holes
matched by position, since their references follow the generator's search order); footprints GEN no longer has are
removed; key-side pad nets that differ are set to GEN's; Edge.Cuts and the User.Drawings keycap outlines are
replaced by GEN's; 'hole X Y' keep-outs that GEN no longer has are replaced by GEN's; then all unlocked copper of
every net inside the box X0 Y0 X1 Y1 (board mm) is removed, cutting tracks at the box edge (as clip_rip.py), and the
copper of nets left without pads, for re-routing.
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
ishole = lambda f: str(f.GetFPID().GetLibItemName()).startswith('MountingHole')
# holes: by position (a routed hole with no GEN hole at its spot takes a free GEN spot)
bh = [f for f in b.GetFootprints() if ishole(f)]
gfree = [f.GetPosition() for f in g.GetFootprints() if ishole(f) and not any(h.GetPosition() == f.GetPosition() for h in bh)]
for f in bh:
    if not any(h.GetPosition() == f.GetPosition() for h in g.GetFootprints() if ishole(h)):
        assert gfree, ('no GEN spot for', f.GetReference())
        p = gfree.pop(0); print('hole %s (%.3f, %.3f) -> (%.3f, %.3f)' % (f.GetReference(), ToMM(f.GetPosition().x), ToMM(f.GetPosition().y), ToMM(p.x), ToMM(p.y)))
        f.SetPosition(p); moved.append(f.GetReference())
assert not gfree, 'GEN has more holes'
gone = [f for f in b.GetFootprints() if f.GetReference() not in G]      # removed last (removing early breaks the bindings)
print('removing', sorted(f.GetReference() for f in gone))
norm = lambda n: n.replace('/core/', '').replace('/keys/', '')
renet = []
for f in b.GetFootprints():
    n = G.get(f.GetReference())
    if n is None or ishole(f):
        continue
    for p in f.Pads():
        q = n.FindPadByNumber(p.GetNumber())
        # only generator-named key nets (the netlist renames switch-diode nets Net-(Dn-A), the bar nets differ by prefix)
        if q is None or not q.GetNetname() or q.GetNetname().startswith('/core/') or norm(p.GetNetname()) == norm(q.GetNetname()) \
                or not p.GetNetname().startswith('/keys/') or p.GetNetname().startswith('/keys/Net-'):
            continue
        want = next((c for c in ('/keys/' + q.GetNetname(), q.GetNetname()) if b.FindNet(c)), '/keys/' + q.GetNetname())
        net = b.FindNet(want)
        if net is None:
            net = pcbnew.NETINFO_ITEM(b, want); b.Add(net)
        renet.append('%s.%s %s->%s' % (f.GetReference(), p.GetNumber(), p.GetNetname(), want)); p.SetNet(net)
print('re-netted', renet)
for f in b.GetFootprints():
    n = G.get(f.GetReference())
    if n is None or ishole(f):
        continue
    if (f.GetPosition() != n.GetPosition() or abs(f.GetOrientationDegrees() - n.GetOrientationDegrees()) > 0.01
            or f.GetValue() != n.GetValue()):
        assert str(f.GetFPID().GetLibItemName()) == str(n.GetFPID().GetLibItemName()), f.GetReference()
        f.SetOrientationDegrees(n.GetOrientationDegrees()); f.SetPosition(n.GetPosition()); f.SetValue(n.GetValue())
        moved.append(f.GetReference())
print('moved', len(moved), sorted(moved))
want = {z.GetZoneName() for z in g.Zones() if z.GetIsRuleArea() and z.GetZoneName().startswith('hole ')}
have = {z.GetZoneName(): z for z in list(b.Zones()) if z.GetIsRuleArea() and z.GetZoneName().startswith('hole ')}
# keep-outs GEN doesn't have are dropped only where no hole stays (hand-added ones at kept holes remain)
hpos = {(round(ToMM(f.GetPosition().x), 3), round(ToMM(f.GetPosition().y), 3)) for f in b.GetFootprints() if ishole(f)}
at = lambda k: (round(float(k.split()[1]), 3), round(float(k.split()[2]), 3))
drop = [k for k in have if k not in want and at(k) not in hpos]
REMOVE, ADD = [have[k] for k in drop], []
want = want | (set(have) - set(drop))
for k in sorted(want - set(have)):
    _, hx, hy = k.split(); hole_keepouts.add(b, float(hx), float(hy))
print('keep-outs: removed %s, added %s' % (sorted(drop), sorted(want - set(have))))
def copy_drawing(d):
    """a board-level segment / arc / rectangle / text of GEN, rebuilt on b (Duplicate() fails in this KiCad's python)"""
    if d.GetClass() == 'PCB_TEXT':
        t = pcbnew.PCB_TEXT(b); t.SetText(d.GetText()); t.SetLayer(d.GetLayer()); t.SetPosition(d.GetPosition())
        t.SetTextSize(d.GetTextSize()); t.SetTextThickness(d.GetTextThickness()); t.SetHorizJustify(d.GetHorizJustify())
        t.SetMirrored(d.IsMirrored()); t.SetTextAngle(d.GetTextAngle())
        return t
    assert d.GetClass() == 'PCB_SHAPE', d.GetClass()
    n = pcbnew.PCB_SHAPE(b); n.SetShape(d.GetShape()); n.SetLayer(d.GetLayer()); n.SetWidth(d.GetWidth())
    if d.GetShape() == pcbnew.SHAPE_T_ARC:
        n.SetArcGeometry(d.GetStart(), d.GetArcMid(), d.GetEnd())
    else:
        n.SetStart(d.GetStart()); n.SetEnd(d.GetEnd())
    return n


GD = list(g.GetDrawings())          # read once
KEEP = []                           # removed items stay referenced until the board is saved (freeing them breaks the bindings)
for lay in (pcbnew.Edge_Cuts, pcbnew.Dwgs_User):
    old = [d for d in b.GetDrawings() if d.GetLayer() == lay]
    for d in old:
        b.Remove(d)
    KEEP += old
    new = [copy_drawing(d) for d in GD if d.GetLayer() == lay]
    for d in new:
        b.Add(d)
    KEEP += new
    print('%s: %d drawings replaced by %d' % (pcbnew.BOARD.GetStandardLayerName(lay), len(old), len(new)))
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
padnets = {p.GetNetCode() for f in b.GetFootprints() if f.GetReference() in G for p in f.Pads()}
for t in b.GetTracks():
    if t.GetNetCode() not in padnets and not t.IsLocked() and t not in REMOVE:
        REMOVE.append(t); nt += 1
for t in REMOVE:
    b.Remove(t)
for f in gone:
    b.Remove(f)
for n in ADD:
    b.Add(n)
b.Save(path)
print('copper in box: removed %d items, kept %d outside pieces' % (nt, len(ADD)))
