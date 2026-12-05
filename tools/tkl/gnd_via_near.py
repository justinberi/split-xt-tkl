"""Tie a cut-off GND pad to the planes: add a 0.6/0.3 via at the nearest spot (<= 2.5 mm) where it clears every
other-net item on both layers, joined to the pad by a 0.3 mm track that also clears everything.
KiCad python: python3.11 gnd_via_near.py BOARD.kicad_pcb REF.PAD [REF.PAD ...]"""
import sys, math
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

b = pcbnew.LoadBoard(sys.argv[1])
gnd = b.FindNet('GND')
R, CLR, HCLR, W = FromMM(0.3), FromMM(0.17), FromMM(0.26), FromMM(0.3)
edges = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(edges, False)
outline = []
for i in range(edges.OutlineCount()):
    o = edges.Outline(i); outline += [o.GetSegment(k) for k in range(o.SegmentCount())]
others = [t for t in b.GetTracks() if t.GetNetCode() != gnd.GetNetCode()]
pads = [p for f in b.GetFootprints() for p in f.Pads()]
holes = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)


def clear(shape, layers, hole=None):
    for L in layers:
        for o in others:
            if o.IsOnLayer(L) and o.GetEffectiveShape(L).Collide(shape, CLR):
                return False
        for q in pads:
            if q.GetNetCode() != gnd.GetNetCode() and q.IsOnLayer(L) and q.GetEffectiveShape(L).Collide(shape, CLR):
                return False
    if hole is not None:
        for q in pads:
            if q.HasHole() and q.GetEffectiveHoleShape().Collide(hole, HCLR):
                return False
        for v in holes:
            if (v.GetPosition() - hole.GetCenter()).EuclideanNorm() < FromMM(0.9):
                return False
    return True


for spec in sys.argv[2:]:
    ref, num = spec.split('.')
    pad = [p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == num][0]
    L = pcbnew.B_Cu if pad.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu
    c = pad.GetPosition(); best = None
    for rr in [x * 0.1 for x in range(6, 26)]:
        for k in range(24):
            a = 2 * math.pi * k / 24
            p = VECTOR2I(int(c.x + FromMM(rr) * math.cos(a)), int(c.y + FromMM(rr) * math.sin(a)))
            if not edges.Contains(p) or any(s.Distance(p) < FromMM(0.7) for s in outline):
                continue
            if not clear(pcbnew.SHAPE_CIRCLE(p, R), LAYERS, pcbnew.SHAPE_CIRCLE(p, FromMM(0.15))):
                continue
            seg = pcbnew.SHAPE_SEGMENT(c, p, W)
            if not clear(seg, (L,)):
                continue
            best = p; break
        if best:
            break
    if not best:
        print('  %s: no room' % spec); continue
    v = pcbnew.PCB_VIA(b); v.SetPosition(best); v.SetWidth(2 * R); v.SetDrill(FromMM(0.3)); v.SetNet(gnd); b.Add(v)
    t = pcbnew.PCB_TRACK(b); t.SetStart(c); t.SetEnd(best); t.SetWidth(W); t.SetLayer(L); t.SetNet(gnd); b.Add(t)
    holes.append(v)
    print('  %s: via at (%.2f, %.2f)' % (spec, ToMM(best.x), ToMM(best.y)))
b.Save(sys.argv[1])
