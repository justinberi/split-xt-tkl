"""Clip footprint silkscreen lines where they leave the board, come within EDGE of the board edge, or run over a pad
(copper + CLR): each offending straight segment is replaced by the parts that are fine (pieces < 0.2 mm dropped).
JLC clips silk off pads anyway; this keeps DRC clean.  Other shape types are reported, not changed.

KiCad python:  python3.11 clip_silk.py BOARD.kicad_pcb [REF ...]   (default: every footprint)"""
import sys
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

b = pcbnew.LoadBoard(sys.argv[1]); only = set(sys.argv[2:])
EDGE, CLR, STEP, MINLEN = FromMM(0.16), FromMM(0.16), FromMM(0.02), FromMM(0.2)
edges = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(edges, False)
outline = []
for i in range(edges.OutlineCount()):
    o = edges.Outline(i); outline += [o.GetSegment(k) for k in range(o.SegmentCount())]
pads = [p for f in b.GetFootprints() for p in f.Pads()]
SILK = (pcbnew.F_SilkS, pcbnew.B_SilkS)


def ok(p, L, w):
    if not edges.Contains(p) or any(s.Distance(p) < EDGE + w // 2 for s in outline):
        return False
    cu = pcbnew.F_Cu if L == pcbnew.F_SilkS else pcbnew.B_Cu
    c = pcbnew.SHAPE_CIRCLE(p, w // 2)
    for q in pads:
        if (q.IsOnLayer(cu) and q.GetEffectiveShape(cu).Collide(c, CLR)) or (q.HasHole() and q.GetEffectiveHoleShape().Collide(c, CLR)):
            return False
    return True


changed = 0
for f in b.GetFootprints():
    if only and f.GetReference() not in only:
        continue
    for g in list(f.GraphicalItems()):
        if g.GetClass() != 'PCB_SHAPE' or g.GetLayer() not in SILK:
            continue
        L, w = g.GetLayer(), g.GetWidth()
        segs = []
        if g.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            segs = [(g.GetStart(), g.GetEnd())]
        elif g.GetShape() == pcbnew.SHAPE_T_RECT:
            a, c = g.GetStart(), g.GetEnd()
            q = [a, VECTOR2I(c.x, a.y), c, VECTOR2I(a.x, c.y)]
            segs = [(q[k], q[(k + 1) % 4]) for k in range(4)]
        elif g.GetShape() == pcbnew.SHAPE_T_POLY:
            ps = g.GetPolyShape()
            for oi in range(ps.OutlineCount()):
                o = ps.Outline(oi); m = o.PointCount()
                segs += [(o.CPoint(k), o.CPoint((k + 1) % m)) for k in range(m)]
        else:
            continue
        allpts = []
        for a, c in segs:
            n = max(1, int((c - a).EuclideanNorm() / STEP))
            allpts.append([VECTOR2I(a.x + (c.x - a.x) * k // n, a.y + (c.y - a.y) * k // n) for k in range(n + 1)])
        allflags = [[ok(p, L, w) for p in pts] for pts in allpts]
        if all(all(fl) for fl in allflags):
            continue
        f.Remove(g); changed += 1
        for pts, flags in zip(allpts, allflags):
            runs, start = [], None
            for k, fl in enumerate(flags + [False]):
                if fl and start is None:
                    start = k
                elif not fl and start is not None:
                    runs.append((pts[start], pts[k - 1])); start = None
            for p, q in runs:
                if (q - p).EuclideanNorm() < MINLEN:
                    continue
                s = pcbnew.PCB_SHAPE(f); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(L); s.SetWidth(w)
                s.SetStart(p); s.SetEnd(q); f.Add(s)
b.Save(sys.argv[1]); print('clip_silk: %d silk segments clipped' % changed)
