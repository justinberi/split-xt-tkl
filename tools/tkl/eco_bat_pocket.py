"""Review 21: battery pocket.  The cell drops through the PCB onto the bottom plate (the case is 6.6 mm instead of
12.0: the battery no longer stacks on the PCB), so each half gets a notch in its top edge where the battery zone was.

KiCad python:  python3.11 eco_bat_pocket.py BOARD.kicad_pcb SIDE X0 X1 [DEPTH]
  X0..X1  pocket span (board mm, the old battery zone), DEPTH from the top edge (default 21.5: a <= 20.5 mm cell)
* Top edge: the review-20 1 mm raise over the battery (TOP_EXT) goes; the edge is straight at the bar's y.
  The outer corner arc keeps its 3 mm radius.
* Pocket: open notch X0..X1, DEPTH deep, r 1.0 inner corners (bigger than the fab's 0.5 mm router radius).
* The battery zone drawing (F.SilkS + User.2 rectangle, its text) is removed; a short F.SilkS note goes under the
  pocket.  Fiducials, the board title and the JLC order-number text that sat in the zone move to the nearest free
  spot (searched on a 0.25 mm grid against pads, vias, holes, courtyards, silk and the edge).
Copper is not touched: check DRC (tracks along the zone's lower edge were >= 0.3 mm from DEPTH 21.5)."""
import sys, math
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

path, side = sys.argv[1], sys.argv[2]
X0, X1 = float(sys.argv[3]), float(sys.argv[4])
DEPTH = float(sys.argv[5]) if len(sys.argv) > 5 else 21.5
R_IN, R_OUT = 1.0, 3.0
b = pcbnew.LoadBoard(path)
KEEP = []
V = lambda x, y: VECTOR2I(FromMM(x), FromMM(y))
P = lambda v: (round(ToMM(v.x), 4), round(ToMM(v.y), 4))
edges = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
W = edges[0].GetWidth()

# ---- outline: find the top edge y (the bar part, lower of the two) and the raised part
segs = [d for d in edges if d.GetShape() == pcbnew.SHAPE_T_SEGMENT]
horiz = [d for d in segs if P(d.GetStart())[1] == P(d.GetEnd())[1]]
ys = sorted({P(d.GetStart())[1] for d in horiz})
Y_RAISED, Y_TOP = ys[0], ys[1]
assert abs(Y_TOP - Y_RAISED - 1.0) < 1e-3, ys
arc = [d for d in edges if d.GetShape() == pcbnew.SHAPE_T_ARC and Y_RAISED in (P(d.GetStart())[1], P(d.GetEnd())[1])]
assert len(arc) == 1
arc = arc[0]
a, c = P(arc.GetStart()), P(arc.GetEnd())
corner_pt = a if a[1] != Y_RAISED else c            # on the outer vertical edge
X_OUT = corner_pt[0]
sgn = 1 if side == 'left' else -1                     # +x from the outer edge inwards
remove = [arc] + [d for d in segs if P(d.GetStart())[1] in (Y_RAISED, Y_TOP) and P(d.GetEnd())[1] in (Y_RAISED, Y_TOP)]
# the bar-side top segment ends at the split edge: keep its far end
top_bar = [d for d in horiz if P(d.GetStart())[1] == Y_TOP]
assert len(top_bar) == 1
xs = sorted([P(top_bar[0].GetStart())[0], P(top_bar[0].GetEnd())[0]], key=lambda x: sgn * x)
X_SPLIT = xs[1]
outer = [d for d in segs if P(d.GetStart())[0] == X_OUT and P(d.GetEnd())[0] == X_OUT]
assert len(outer) == 1
o = outer[0]
for d in remove:
    b.Remove(d); KEEP.append(d)
# the outer edge now ends R_OUT below the straight top edge
if P(o.GetStart())[1] == corner_pt[1]:
    o.SetStart(V(X_OUT, Y_TOP + R_OUT))
else:
    o.SetEnd(V(X_OUT, Y_TOP + R_OUT))


def seg(p, q):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(W)
    s.SetStart(V(*p)); s.SetEnd(V(*q)); b.Add(s); KEEP.append(s)


def arc3(p, m, q):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(W)
    s.SetArcGeometry(V(*p), V(*m), V(*q)); b.Add(s); KEEP.append(s)


k = math.sqrt(0.5)
cx = X_OUT + sgn * R_OUT
arc3((X_OUT, Y_TOP + R_OUT), (cx - sgn * R_OUT * k, Y_TOP + R_OUT - R_OUT * k), (cx, Y_TOP))
xa, xb = (X0, X1) if side == 'left' else (X1, X0)     # pocket ends nearer / farther from the outer edge
yb = Y_TOP + DEPTH
seg((cx, Y_TOP), (xa, Y_TOP))
seg((xa, Y_TOP), (xa, yb - R_IN))
arc3((xa, yb - R_IN), (xa + sgn * R_IN * (1 - k), yb - R_IN * (1 - k)), (xa + sgn * R_IN, yb))
seg((xa + sgn * R_IN, yb), (xb - sgn * R_IN, yb))
arc3((xb - sgn * R_IN, yb), (xb - sgn * R_IN * (1 - k), yb - R_IN * (1 - k)), (xb, yb - R_IN))
seg((xb, yb - R_IN), (xb, Y_TOP))
seg((xb, Y_TOP), (X_SPLIT, Y_TOP))
lo, hi = min(X0, X1), max(X0, X1)

# ---- remove the battery zone drawing
inzone = lambda bb: lo - 0.5 <= ToMM(bb.GetLeft()) and ToMM(bb.GetRight()) <= hi + 0.5 and ToMM(bb.GetTop()) >= Y_RAISED - 1 \
    and ToMM(bb.GetBottom()) <= yb + 1.0
moved_text = []
for d in list(b.GetDrawings()):
    if d.GetLayer() == pcbnew.Edge_Cuts:
        continue
    bb = d.GetBoundingBox()
    if d.GetClass() == 'PCB_SHAPE' and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.User_2) and inzone(bb):
        b.Remove(d); KEEP.append(d)
    elif d.GetClass() == 'PCB_TEXT' and inzone(bb):
        if d.GetText().startswith('BATTERY'):
            b.Remove(d); KEEP.append(d)
        else:
            moved_text.append(d)

# ---- free-spot finder
G = 0.25
blocked = []           # (x0, y0, x1, y1) boxes, mm


def box(bb, m=0.0):
    return (ToMM(bb.GetLeft()) - m, ToMM(bb.GetTop()) - m, ToMM(bb.GetRight()) + m, ToMM(bb.GetBottom()) + m)


def build(kind, skip=()):
    out = []
    for f in b.GetFootprints():
        if f in skip:
            continue
        for p in f.Pads():
            if kind == 'fid' and not (p.IsOnLayer(pcbnew.B_Cu) or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH):
                continue
            out.append(box(p.GetBoundingBox(), 0.3 if kind == 'silk' else 1.2))
        if kind == 'fid' and f.IsFlipped():
            cy = f.GetCourtyard(pcbnew.B_CrtYd)
            if cy.OutlineCount():
                out.append(box(cy.BBox(), 1.0))
        if kind == 'silk':
            for g in f.GraphicalItems():
                if g.GetLayer() == pcbnew.B_SilkS:
                    out.append(box(g.GetBoundingBox(), 0.2))
            if f.Reference().IsVisible() and f.Reference().GetLayer() == pcbnew.B_SilkS:
                out.append(box(f.Reference().GetBoundingBox(), 0.2))
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            out.append(box(t.GetBoundingBox(), 0.2 if kind == 'silk' else 1.2))
        elif kind == 'fid' and t.GetLayer() == pcbnew.B_Cu:
            out.append(box(t.GetBoundingBox(), 1.2))
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.B_SilkS and d not in skip:
            out.append(box(d.GetBoundingBox(), 0.3))
    for z in b.Zones():
        if z.GetIsRuleArea():
            out.append(box(z.GetBoundingBox(), 0.2))
    return out


poly = b.GetBoardEdgesBoundingBox()
outline = pcbnew.SHAPE_POLY_SET()
b.GetBoardPolygonOutlines(outline, False)


def free(cx, cy, hw, hh, boxes, edge_m):
    x0, y0, x1, y1 = cx - hw, cy - hh, cx + hw, cy + hh
    for (a0, b0, a1, b1) in boxes:
        if a0 < x1 and x0 < a1 and b0 < y1 and y0 < b1:
            return False
    for px, py in ((x0, y0), (x1, y0), (x0, y1), (x1, y1), (cx, cy)):
        if not outline.Contains(V(px, py)):
            return False
    # distance from the edge
    for px, py in ((x0 - edge_m, y0 - edge_m), (x1 + edge_m, y0 - edge_m), (x0 - edge_m, y1 + edge_m), (x1 + edge_m, y1 + edge_m)):
        if not outline.Contains(V(px, py)):
            return False
    return True


def spot(tx, ty, hw, hh, boxes, edge_m, rmax=40.0):
    n = int(rmax / G)
    best = None
    for r in range(n + 1):
        for i in range(-r, r + 1):
            for j in (-r, r) if abs(i) != r else range(-r, r + 1):
                x, y = tx + i * G, ty + j * G
                if free(x, y, hw, hh, boxes, edge_m):
                    dd = (x - tx) ** 2 + (y - ty) ** 2
                    if best is None or dd < best[0]:
                        best = (dd, x, y)
        if best and math.sqrt(best[0]) < (r + 1) * G:
            break
    assert best, ('no spot near', tx, ty)
    return best[1], best[2]


fids = [f for f in b.GetFootprints() if f.GetReference().startswith('FID')]
inpocket = [f for f in fids if lo <= ToMM(f.GetPosition().x) <= hi and ToMM(f.GetPosition().y) <= yb + 1.5]
others = [f for f in fids if f not in inpocket]
targets = [(X_OUT + sgn * 4.0, yb - 3.0), (xb + sgn * 3.0, yb + 3.0)]   # the outer strip end, beside the pocket's inner end
for f, (tx, ty) in zip(sorted(inpocket, key=lambda f: sgn * ToMM(f.GetPosition().x)), targets):
    boxes = build('fid', skip=(f,))
    x, y = spot(tx, ty, 0.5, 0.5, boxes, 2.0)
    print('%s %s: (%.2f, %.2f) -> (%.2f, %.2f)' % (side, f.GetReference(), ToMM(f.GetPosition().x), ToMM(f.GetPosition().y), x, y))
    f.SetPosition(V(x, y))
for t in sorted(moved_text, key=lambda t: -len(t.GetText())):
    bb = t.GetBoundingBox()
    hw, hh = ToMM(bb.GetWidth()) / 2, ToMM(bb.GetHeight()) / 2
    boxes = build('silk', skip=(t,))
    ox, oy = ToMM(t.GetPosition().x) - ToMM(bb.GetCenter().x), ToMM(t.GetPosition().y) - ToMM(bb.GetCenter().y)
    x, y = spot((lo + hi) / 2, yb + 6.0, hw, hh, boxes, 1.0, rmax=60.0)
    print('%s text %r -> (%.2f, %.2f)' % (side, t.GetText(), x, y))
    t.SetPosition(V(x + ox, y + oy))
# a note on the top side under the pocket
nt = pcbnew.PCB_TEXT(b); nt.SetText('BATTERY POCKET: cell <= %.1f x %.0f x 4.0 mm, sits on the bottom plate' % (DEPTH - 1.0, hi - lo - 2))
nt.SetLayer(pcbnew.User_2); nt.SetTextSize(V(1.0, 1.0)); nt.SetTextThickness(FromMM(0.15))
nt.SetPosition(V((lo + hi) / 2, Y_TOP + DEPTH / 2)); nt.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); b.Add(nt); KEEP.append(nt)
b.Save(path)
print('%s: top edge y %.3f (was %.3f over the battery), pocket x %.3f..%.3f y %.3f..%.3f' % (side, Y_TOP, Y_RAISED, lo, hi, Y_TOP, yb))
