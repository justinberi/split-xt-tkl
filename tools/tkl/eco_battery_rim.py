"""Review 22 (no printed band, the user's choice): close the battery pocket's open side with a PCB rim.

The pocket was a notch open to the top edge (the printed band closed it).  Now the top edge over the pocket moves out
RIM mm (to the case plates' edge, flush with them) from the outer corner (r 3 kept) to RIM mm past the pocket's inner
side, and the pocket becomes an internal cut-out with r 1 corners at the top as well.  Only Edge.Cuts changes.
KiCad python:  python3.11 eco_battery_rim.py BOARD.kicad_pcb left|right"""
import sys
import pcbnew
from pcbnew import FromMM, ToMM

PCB, SIDE = sys.argv[1:3]
RIM = 1.3
YE, YP = 20.0, 40.5              # top edge, pocket side's lower end (r 1 arcs below)
b = pcbnew.LoadBoard(PCB)
E = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
V = lambda x, y: pcbnew.VECTOR2I(FromMM(x), FromMM(y))
P = lambda v: (round(ToMM(v.x), 4), round(ToMM(v.y), 4))
W = E[0].GetWidth()


def find(shape, a, c=None):
    hits = [d for d in E if d.GetShape() == shape and (
        {P(d.GetStart()), P(d.GetEnd())} == {a, c} if c else P(d.GetStart()) == a or P(d.GetEnd()) == a)]
    assert len(hits) == 1, (SIDE, shape, a, c, len(hits))
    return hits[0]


def seg(a, c):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(W)
    s.SetStart(V(*a)); s.SetEnd(V(*c)); b.Add(s)


def arc(a, m, c):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(W)
    s.SetArcGeometry(V(*a), V(*m), V(*c)); b.Add(s)


def move_end(d, old, new):
    if P(d.GetStart()) == old:
        d.SetStart(V(*new))
    else:
        assert P(d.GetEnd()) == old, (old, P(d.GetStart()), P(d.GetEnd()))
        d.SetEnd(V(*new))


S = pcbnew.SHAPE_T_SEGMENT
r2 = 0.7071
if SIDE == 'left':
    X0, XC, P0, P1, XN = 20.0, 23.0, 28.0, 119.2625, 184.6425   # board edge, corner arc end, pocket sides, next run end
    assert not any(P(d.GetStart())[1] < YE - 0.01 or P(d.GetEnd())[1] < YE - 0.01 for d in E), 'already done'
    b.Remove(find(S, (XC, YE), (P0, YE)))
    corner = find(pcbnew.SHAPE_T_ARC, (X0, 23.0)); b.Remove(corner)
    move_end(find(S, (X0, 23.0)), (X0, 23.0), (X0, 23.0 - RIM))
    arc((X0, 23.0 - RIM), (XC - 3 * r2, 23.0 - RIM - 3 * r2), (XC, YE - RIM))
    xb = P1 + RIM
    seg((XC, YE - RIM), (xb, YE - RIM)); seg((xb, YE - RIM), (xb, YE))
    move_end(find(S, (P1, YE), (XN, YE)), (P1, YE), (xb, YE))
else:
    X0, XC, P0, P1, XN = 244.8375, 241.8375, 145.575, 236.8375, 61.145
    assert not any(P(d.GetStart())[1] < YE - 0.01 or P(d.GetEnd())[1] < YE - 0.01 for d in E), 'already done'
    b.Remove(find(S, (XC, YE), (P1, YE)))
    corner = find(pcbnew.SHAPE_T_ARC, (XC, YE)); b.Remove(corner)
    move_end(find(S, (X0, 23.0)), (X0, 23.0), (X0, 23.0 - RIM))
    arc((XC, YE - RIM), (XC + 3 * r2, 23.0 - RIM - 3 * r2), (X0, 23.0 - RIM))
    xa = P0 - RIM
    seg((xa, YE - RIM), (XC, YE - RIM)); seg((xa, YE), (xa, YE - RIM))
    move_end(find(S, (XN, YE), (P0, YE)), (P0, YE), (xa, YE))
# the pocket's top side: closed, r 1 corners
move_end(find(S, (P0, YE), (P0, YP)), (P0, YE), (P0, YE + 1))
move_end(find(S, (P1, YE), (P1, YP)), (P1, YE), (P1, YE + 1))
arc((P0, YE + 1), (P0 + 1 - r2, YE + 1 - r2), (P0 + 1, YE))
arc((P1 - 1, YE), (P1 - 1 + r2, YE + 1 - r2), (P1, YE + 1))
seg((P0 + 1, YE), (P1 - 1, YE))
b.Save(PCB)
ol = pcbnew.SHAPE_POLY_SET(); ok = b.GetBoardPolygonOutlines(ol, False)
print(PCB, 'outline ok' if ok else 'OUTLINE BROKEN', 'outlines', ol.OutlineCount(), 'holes', ol.HoleCount(0) if ol.OutlineCount() else '-')
