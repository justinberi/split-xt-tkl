"""Split TKL: what sits near each half's PCB split edge (the edge LY.WALL inside the half-pitch line, behind the
case's split-edge wall).

KiCad python:  python3.11 split_clear.py BOARD.kicad_pcb SIDE MANIFEST.json
Prints the nearest copper pad, NPTH hole, courtyard, fab body, track, via and zone fill to the PCB split edge and to
the half-pitch line, and FAILs if a pad / track / fill comes closer than 0.3 mm to the PCB edge, a part body leaves the
board, or a courtyard overhangs it by more than OVERHANG.
Review 23: the PCB is recessed 1.0 mm inside the case (plates.py PCB_RECESS), so SEAM_INSET defaults to 1.0 (0 for a review-22 board).
"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import pcbnew
from pcbnew import ToMM, FromMM
import layout_tkl_split as LY
WALL = float(os.environ.get('SEAM_INSET', 1.0))   # review 23: the PCB recessed 1.0 mm inside the printed case (review 22: 0, review 21: 1.0)

path, side, man = sys.argv[1:4]
m = json.load(open(man))
ox, oy = m[side]['ox'], m[side]['oy'] if 'oy' in m[side] else 20.0
b = pcbnew.LoadBoard(path)
V = lambda x, y: pcbnew.VECTOR2I(FromMM(x + ox), FromMM(y + oy))
sp = [pcbnew.SEG(V(*LY.SP[i]), V(*LY.SP[i + 1])) for i in range(len(LY.SP) - 1)]
# PCB split edge = the board's Edge_Cuts segments lying WALL from the half-pitch line
edge = []
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
        s = pcbnew.SEG(d.GetStart(), d.GetEnd())
        mid = (s.A + s.B) / 2
        if abs(min(ToMM(q.Distance(mid)) for q in sp) - WALL) < 1e-3:
            edge.append(s)
assert edge, 'no split edge found'


def dpoly(poly, segs):
    best = 1e9
    for i in range(poly.OutlineCount()):
        o = poly.Outline(i)
        for k in range(o.SegmentCount()):
            g = o.GetSegment(k)
            best = min(best, min(ToMM(s.Distance(g)) for s in segs))
    return best


res = {}


def put(kind, d, name):
    if kind not in res or d < res[kind][0]:
        res[kind] = (d, name)


for f in b.GetFootprints():
    r = f.GetReference()
    for p in f.Pads():
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            c = p.GetPosition()
            put('NPTH hole', min(ToMM(s.Distance(c)) for s in edge) - ToMM(p.GetDrillSizeX()) / 2, r)
            continue
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            if p.IsOnLayer(L):
                poly = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(poly, L, 0, FromMM(0.005), pcbnew.ERROR_INSIDE)
                put('pad', dpoly(poly, edge), '%s.%s' % (r, p.GetNumber()))
    for L in (pcbnew.B_CrtYd, pcbnew.F_CrtYd):
        cy = f.GetCourtyard(L)
        if cy.OutlineCount():
            put('courtyard', dpoly(cy, edge), r)
    fab = pcbnew.SHAPE_POLY_SET()
    for it in f.GraphicalItems():
        if it.GetLayer() in (pcbnew.B_Fab, pcbnew.F_Fab):
            it.TransformShapeToPolygon(fab, it.GetLayer(), 0, FromMM(0.01), pcbnew.ERROR_INSIDE)
    if fab.OutlineCount():
        put('body (fab)', dpoly(fab, edge), r)
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        put('via', min(ToMM(s.Distance(t.GetPosition())) for s in edge) - ToMM(t.GetWidth(pcbnew.F_Cu)) / 2, t.GetNetname())
    else:
        put('track', min(ToMM(s.Distance(pcbnew.SEG(t.GetStart(), t.GetEnd()))) for s in edge) - ToMM(t.GetWidth()) / 2, t.GetNetname())
for z in b.Zones():
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        if z.IsOnLayer(L) and not z.GetIsRuleArea():
            fp = z.GetFilledPolysList(L)
            if fp.OutlineCount():
                put('zone fill', dpoly(fp, edge), z.GetNetname())
# a part that crosses the edge would read a small positive distance too: test that every body / courtyard point is inside
# A courtyard may overhang the split edge by up to OVERHANG when the part's fab body stays on the board: the courtyard
# is only a placement margin, and above the PCB edge sits the case wall, not another part (the step-adjacent sockets).
OVERHANG = 0.25
ps = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ps, False)
po = ps.Outline(0)
outside, overhang = [], []


def beyond(o):
    w = 0.0
    for k in range(o.PointCount()):
        q = o.CPoint(k)
        if not ps.Contains(q):
            w = max(w, ToMM(po.SquaredDistance(q) ** 0.5))
    return w


for f in b.GetFootprints():
    if f.GetReference().startswith(('K', 'ST', 'REF')):
        continue
    cy = f.GetCourtyard(pcbnew.B_CrtYd)
    w = max([beyond(cy.Outline(i)) for i in range(cy.OutlineCount())] + [0.0])
    if w > 0:
        fab = pcbnew.SHAPE_POLY_SET()
        for it in f.GraphicalItems():
            if it.GetLayer() in (pcbnew.B_Fab, pcbnew.F_Fab):
                it.TransformShapeToPolygon(fab, it.GetLayer(), 0, FromMM(0.01), pcbnew.ERROR_INSIDE)
        body_in = all(beyond(fab.Outline(i)) < 1e-3 for i in range(fab.OutlineCount()))
        (overhang if body_in and w <= OVERHANG else outside).append('%s (%.2f mm)' % (f.GetReference(), w))
print('%s: PCB split edge = %d segments, %.2f mm inside the half-pitch line' % (side, len(edge), WALL))
bad = []
for k in sorted(res):
    d, n = res[k]
    lim = 0.3 if k in ('pad', 'track', 'via', 'zone fill') else 0.0
    ok = d >= lim - 1e-6
    bad += [] if ok else [k]
    print('  %-11s %6.2f mm from the PCB edge, %6.2f mm from the half-pitch line  (%s)%s' % (k, d, d + WALL, n, '' if ok else '  <-- too close'))
EDGE_PARTS = {'J101', 'J102', 'SW101', 'LED101', 'LED103'}     # overhang / sit at the top edge by design
edge_ok = [o for o in outside if o.split()[0] in EDGE_PARTS]
outside = [o for o in outside if o.split()[0] not in EDGE_PARTS]
if overhang:
    print('  courtyard overhang <= %.2f mm, body on the board (allowed):' % OVERHANG, overhang)
if edge_ok:
    print('  top-edge parts past the outline by design:', edge_ok)
if outside:
    print('  courtyards / bodies outside the board:', outside)
print('SPLIT_CLEAR', 'OK' if not bad and not outside else 'FAIL')
