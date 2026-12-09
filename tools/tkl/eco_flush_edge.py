"""Review 22 (the user's request): the PCB's edge on the case outline on every side
(since review 23 recessed PCB_RECESS inside it: the outline plates.py writes).

The outline becomes the layers' outline (tools/tkl/plates/plates.py, `pcb_outline`): 1.3 mm beyond the old outer
edges, on the half-pitch line along the split edge (was 1.0 mm short of it), the plates' r 2 outer corners, and in
front of each USB-C receptacle cut-out a 12.8 mm mouth the width of the layers' notches.  The battery pocket stays an
internal cut-out (the review-22 rim is now simply the board's edge strip); since review 25 the outline has the pocket as a
notch open to the top edge, and the old internal pocket loop is removed with the rest.  The antenna keep-out is extended past the
new edge.  Only Edge.Cuts and that rule area change; copper, parts and nets are untouched.
KiCad python:  python3.11 eco_flush_edge.py PLATES.json BOARD_FACTS.json BOARD.kicad_pcb left|right"""
import sys, json
import pcbnew
from pcbnew import FromMM, ToMM

PL, FACTS, PCB, SIDE = sys.argv[1:5]
SHIFT = {'left': -20.0, 'right': 166.7375}[SIDE]          # case x = KiCad x + SHIFT; case y = 20 - KiCad y
ring = json.load(open(PL))[SIDE]['pcb_outline']
px0, px1, py0, py1 = json.load(open(FACTS))[SIDE]['pocket']
K = lambda x, y: (x - SHIFT, 20 - y)
V = lambda x, y: pcbnew.VECTOR2I(FromMM(x), FromMM(y))
b = pcbnew.LoadBoard(PCB)
E = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
W = E[0].GetWidth()
kx0, ky0 = K(px0, py1); kx1, ky1 = K(px1, py0)              # pocket in KiCad coordinates (y down)


def in_pocket(d):
    bb = d.GetBoundingBox()
    return (ToMM(bb.GetLeft()) >= kx0 - 0.1 and ToMM(bb.GetRight()) <= kx1 + 0.1 and
            ToMM(bb.GetTop()) >= ky0 - 0.1 and ToMM(bb.GetBottom()) <= ky1 + 0.1)


def inside(ring, x, y):
    """point in polygon (even-odd), case frame"""
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


# review 25: when the outline has the battery notch (open to the top edge), the old internal pocket loop goes too
notch = not inside([tuple(p) for p in ring], (px0 + px1) / 2, (py0 + py1) / 2)
keep = [] if notch else [d for d in E if in_pocket(d)]
assert notch or len(keep) >= 8, (SIDE, 'pocket loop not found', len(keep))
for d in E:
    if d not in keep:
        b.Remove(d)
pts = [K(*p) for p in ring]
if pts[0] == pts[-1]:
    pts = pts[:-1]
for a, c in zip(pts, pts[1:] + pts[:1]):
    if abs(a[0] - c[0]) < 1e-6 and abs(a[1] - c[1]) < 1e-6:
        continue
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(W)
    s.SetStart(V(*a)); s.SetEnd(V(*c)); b.Add(s)
# antenna keep-out: run it past the new edge (was 0.5 mm past the old one)
ytop = min(p[1] for p in pts)
ant = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == 'ANTENNA']
assert len(ant) == 1, len(ant)
ol = ant[0].Outline(); n = 0
for i in range(ol.TotalVertices()):
    v = ol.CVertex(i)
    if ToMM(v.y) < 20.0:
        ol.SetVertex(i, pcbnew.VECTOR2I(v.x, FromMM(ytop - 0.5))); n += 1
assert n == 2, ('antenna keep-out top corners', n)
b.Save(PCB)
o = pcbnew.SHAPE_POLY_SET(); ok = b.GetBoardPolygonOutlines(o, False)
bb = b.GetBoardEdgesBoundingBox()
print(PCB, 'outline ok' if ok and o.OutlineCount() == 1 else 'OUTLINE BROKEN', 'kept', len(keep), 'new segments', len(pts),
      'bbox', [round(ToMM(v), 3) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())])
