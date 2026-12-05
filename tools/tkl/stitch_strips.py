"""Stitch thin GND pour pieces (strips the grid stitcher misses): every GND fill island gets a 0.6/0.3 via at least
every PITCH mm along it, wherever a via fits wholly inside the island and clears every other-net item on the other
layer.  Antenna keep-outs (rule areas) and the board edge are respected.

KiCad python:  python3.11 stitch_strips.py BOARD.kicad_pcb [PITCH=2.5] [MIN_AREA=1.0] [MAX_AREA=80]"""
import sys, math
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

b = pcbnew.LoadBoard(sys.argv[1])
PITCH = FromMM(float(sys.argv[2]) if len(sys.argv) > 2 else 2.5)
MIN_AREA = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
MAX_AREA = float(sys.argv[4]) if len(sys.argv) > 4 else 80.0   # bigger pieces: the grid stitcher's job
R, DRILL = FromMM(0.3), FromMM(0.3)
CLR, HCLR, EDGE = FromMM(0.17), FromMM(0.25), FromMM(0.65)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
gnd = b.FindNet('GND')
edges = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(edges, False)
outline_segs = []
for i in range(edges.OutlineCount()):
    o = edges.Outline(i)
    outline_segs += [o.GetSegment(k) for k in range(o.SegmentCount())]
keepouts = [z for z in b.Zones() if z.GetIsRuleArea()]
others = [t for t in b.GetTracks() if t.GetNetCode() != gnd.GetNetCode()]
pads = [p for f in b.GetFootprints() for p in f.Pads()]
vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)


def fits(p):
    if not edges.Contains(p) or any(s.Distance(p) < EDGE for s in outline_segs):
        return False
    for z in keepouts:
        if z.GetDoNotAllowVias() and z.Outline().Contains(p):
            return False
    circ = pcbnew.SHAPE_CIRCLE(p, R)
    hole = pcbnew.SHAPE_CIRCLE(p, DRILL // 2)
    for L in LAYERS:
        for o in others:
            if o.IsOnLayer(L) and o.GetEffectiveShape(L).Collide(circ, CLR):
                return False
        for q in pads:
            if q.IsOnLayer(L) and q.GetNetCode() != gnd.GetNetCode() and q.GetEffectiveShape(L).Collide(circ, CLR):
                return False
    for q in pads:
        if q.HasHole() and q.GetEffectiveHoleShape().Collide(hole, HCLR):
            return False
        if q.GetNetCode() == gnd.GetNetCode() and q.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
            for L in LAYERS:
                if q.IsOnLayer(L) and q.GetEffectiveShape(L).Collide(circ, 0):
                    return False             # no via in a GND SMD pad
    for v in vias + added:
        if (v.GetPosition() - p).EuclideanNorm() < FromMM(0.6) + R * 2 - FromMM(0.05):
            return False                     # hole to hole >= ~1.15 mm centre to centre
    return True


added = []
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetNetCode() != gnd.GetNetCode():
        continue
    for L in z.GetLayerSet().Seq():
        if L not in LAYERS:
            continue
        fp = z.GetFilledPolysList(L)
        other = pcbnew.B_Cu if L == pcbnew.F_Cu else pcbnew.F_Cu
        for i in range(fp.OutlineCount()):
            o = fp.Outline(i)
            if not MIN_AREA <= abs(o.Area()) / 1e12 <= MAX_AREA:
                continue
            poly = pcbnew.SHAPE_POLY_SET(); poly.AddOutline(o)
            for h in range(fp.HoleCount(i)):
                poly.AddHole(fp.Hole(i, h))
            bb = o.BBox()
            have = [v.GetPosition() for v in vias + added if o.PointInside(v.GetPosition())]
            step = FromMM(0.2)
            cands = []
            y = bb.GetTop()
            while y <= bb.GetBottom():
                x = bb.GetLeft()
                while x <= bb.GetRight():
                    p = VECTOR2I(x, y)
                    if poly.Contains(p):
                        # wholly inside this island (distance to its outline >= via radius)
                        d = min(o.GetSegment(k).Distance(p) for k in range(o.SegmentCount()))
                        if d >= R + FromMM(0.02):
                            cands.append((-d, x, y))
                    x += step
                y += step
            cands.sort()
            for _, x, y in cands:
                p = VECTOR2I(x, y)
                if any((p - q).EuclideanNorm() < PITCH for q in have):
                    continue
                if not fits(p):
                    continue
                v = pcbnew.PCB_VIA(b); v.SetPosition(p); v.SetWidth(2 * R); v.SetDrill(DRILL); v.SetNet(gnd)
                b.Add(v); added.append(v); have.append(p)
b.Save(sys.argv[1])
print('stitch_strips: %d vias added' % len(added))
for v in added:
    print('  via (%.2f, %.2f)' % (ToMM(v.GetPosition().x) - 20, ToMM(v.GetPosition().y) - 20))
