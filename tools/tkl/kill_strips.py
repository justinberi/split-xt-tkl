"""Remove long GND pour slivers that can't be stitched: every GND fill island with at most MAXV vias / plated holes,
a bounding box at least MINLEN mm long and only a few mm^2 gets a matching "no zone fill" rule area, so the pour leaves it
out (a sliver grounded at one end near 2.4 GHz is a quarter-wave stub at ~17 mm).

KiCad python:  python3.11 kill_strips.py BOARD.kicad_pcb [MINLEN=6] [MAXV=1] [MAXAREA=20]"""
import sys
import pcbnew
from pcbnew import FromMM, ToMM

b = pcbnew.LoadBoard(sys.argv[1])
MINLEN = FromMM(float(sys.argv[2]) if len(sys.argv) > 2 else 6.0)
MAXV = int(sys.argv[3]) if len(sys.argv) > 3 else 1
MAXAREA = float(sys.argv[4]) if len(sys.argv) > 4 else 20.0
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
gnd = b.FindNet('GND')
holes = [t.GetPosition() for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t.GetNetCode() == gnd.GetNetCode()]
holes += [p.GetPosition() for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode() == gnd.GetNetCode() and p.HasHole()]
smd = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode() == gnd.GetNetCode() and not p.HasHole()]
n = 0
for z in list(b.Zones()):
    if z.GetIsRuleArea() or z.GetNetCode() != gnd.GetNetCode():
        continue
    for L in z.GetLayerSet().Seq():
        fp = z.GetFilledPolysList(L)
        for i in range(fp.OutlineCount()):
            o = fp.Outline(i); bb = o.BBox()
            if max(bb.GetWidth(), bb.GetHeight()) < MINLEN or abs(o.Area()) / 1e12 > MAXAREA:
                continue
            if sum(1 for h in holes if o.PointInside(h)) > MAXV:
                continue
            if any(p.IsOnLayer(L) and o.PointInside(p.GetPosition()) for p in smd):
                continue                       # it feeds a GND pad: keep it
            ka = pcbnew.ZONE(b); ka.SetIsRuleArea(True); ka.SetLayer(L)
            ka.SetDoNotAllowZoneFills(True); ka.SetDoNotAllowTracks(False); ka.SetDoNotAllowVias(False)
            ka.SetDoNotAllowPads(False); ka.SetDoNotAllowFootprints(False)
            ps = pcbnew.SHAPE_POLY_SET(); ps.AddOutline(o); ps.Inflate(FromMM(0.1), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, FromMM(0.01))
            ps.Simplify()
            for j in range(ps.OutlineCount()):
                ka.Outline().AddOutline(ps.Outline(j))
            ka.SetZoneName('no_sliver_%d' % n); b.Add(ka); n += 1
            print('  sliver %s (%.2f,%.2f)-(%.2f,%.2f) %.1f mm2' % (b.GetLayerName(L), ToMM(bb.GetLeft()) - 20, ToMM(bb.GetTop()) - 20,
                                                             ToMM(bb.GetRight()) - 20, ToMM(bb.GetBottom()) - 20, abs(o.Area()) / 1e12))
b.Save(sys.argv[1])
print('kill_strips: %d rule areas' % n)
