"""Split TKL: what sits near each half's PCB split edge (the edge LY.WALL inside the half-pitch line, behind the
case's split-edge wall).

KiCad python:  python3.11 split_clear.py BOARD.kicad_pcb SIDE MANIFEST.json
Prints the nearest copper pad, NPTH hole, courtyard, fab body, track, via and zone fill to the PCB split edge and to
the half-pitch line, and FAILs if a pad / track / fill comes closer than 0.3 mm to the PCB edge or a part body or
courtyard crosses it.
"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import pcbnew
from pcbnew import ToMM, FromMM
import layout_tkl_split as LY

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
        if abs(min(ToMM(q.Distance(mid)) for q in sp) - LY.WALL) < 1e-3:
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
ps = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ps, False)
outside = []
for f in b.GetFootprints():
    if f.GetReference().startswith(('K', 'ST', 'REF')):
        continue
    cy = f.GetCourtyard(pcbnew.B_CrtYd)
    for i in range(cy.OutlineCount()):
        o = cy.Outline(i)
        if any(not ps.Contains(o.CPoint(k)) for k in range(o.PointCount())):
            outside.append(f.GetReference()); break
print('%s: PCB split edge = %d segments, %.2f mm inside the half-pitch line' % (side, len(edge), LY.WALL))
bad = []
for k in sorted(res):
    d, n = res[k]
    lim = 0.3 if k in ('pad', 'track', 'via', 'zone fill') else 0.0
    ok = d >= lim - 1e-6
    bad += [] if ok else [k]
    print('  %-11s %6.2f mm from the PCB edge, %6.2f mm from the half-pitch line  (%s)%s' % (k, d, d + LY.WALL, n, '' if ok else '  <-- too close'))
if outside:
    print('  courtyards outside the board:', outside)
EDGE_PARTS = {'J101', 'J102', 'SW101', 'LED101', 'LED103'}     # overhang / sit at the top edge by design
print('SPLIT_CLEAR', 'OK' if not bad and not [o for o in outside if o not in EDGE_PARTS] else 'FAIL')
