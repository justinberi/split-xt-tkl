"""Review 26, design review 1: keep the ground pour back from the sides of the ESP32-S3's antenna (idempotent).

KiCad python:  python3.11 eco_ant_side.py BOARD [WEST_MM [EAST_MM]]   (bars and halves alike; then refill, DRC, bar_match.py)

The ANTENNA rule area (no tracks, vias or pour, the module's width + 0.5 mm a side) let the GND pour come to 0.3 mm of
the antenna's sides.  This adds a rule area ANTENNA_SIDE, WEST_MM / EAST_MM (default 2.0) wider on each side over the
same height, that keeps only the pour out (tracks, vias and parts stay allowed: the right bar's battery divider sits there),
on both copper layers.  The GND vias inside it that no track meets (pour stitching, with no pour left there) move
just outside its nearer side, same y (on the bars one of them is the only F.Cu / B.Cu link of the pour on that side);
one that would land within 0.9 mm of another GND via is removed.
"""
import sys
import pcbnew
from pcbnew import FromMM, ToMM

B = sys.argv[1]
WW = FromMM(float(sys.argv[2]) if len(sys.argv) > 2 else 2.0)
WE = FromMM(float(sys.argv[3]) if len(sys.argv) > 3 else ToMM(WW))
b = pcbnew.LoadBoard(B)
ant = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == 'ANTENNA']
assert len(ant) == 1, len(ant)
bb = ant[0].GetBoundingBox()
x0, y0, x1, y1 = bb.GetLeft() - WW, bb.GetTop(), bb.GetRight() + WE, bb.GetBottom()
for z in [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == 'ANTENNA_SIDE']:
    b.Remove(z)
z = pcbnew.ZONE(b)
z.SetIsRuleArea(True)
z.SetZoneName('ANTENNA_SIDE')
ls = pcbnew.LSET()
ls.AddLayer(pcbnew.F_Cu)
ls.AddLayer(pcbnew.B_Cu)
z.SetLayerSet(ls)
z.SetDoNotAllowZoneFills(True)
z.SetDoNotAllowTracks(False)
z.SetDoNotAllowVias(False)
z.SetDoNotAllowPads(False)
z.SetDoNotAllowFootprints(False)
o = z.Outline()
o.NewOutline()
for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
    o.Append(x, y)
b.Add(z)

ends = set()
for t in b.GetTracks():
    if t.GetClass() != 'PCB_VIA':
        ends.add((t.GetStart().x, t.GetStart().y))
        ends.add((t.GetEnd().x, t.GetEnd().y))
gone, moved = [], []
M = FromMM(0.45)
gvias = [v for v in b.GetTracks() if v.GetClass() == 'PCB_VIA' and v.GetNetname() == 'GND']
for v in gvias:
    p = v.GetPosition()
    if not (x0 <= p.x <= x1 and y0 <= p.y <= y1) or (p.x, p.y) in ends:
        continue
    nx = x0 - M if p.x - x0 < x1 - p.x else x1 + M
    q = pcbnew.VECTOR2I(nx, p.y)
    if any(w is not v and (w.GetPosition() - q).EuclideanNorm() < FromMM(0.9) for w in gvias):
        gone.append('(%.2f, %.2f)' % (ToMM(p.x), ToMM(p.y)))
        b.Remove(v)
    else:
        moved.append('(%.2f, %.2f) -> %.2f' % (ToMM(p.x), ToMM(p.y), ToMM(nx)))
        v.SetPosition(q)
b.Save(B)
print('eco_ant_side %s: ANTENNA_SIDE x %.2f..%.2f y %.2f..%.2f; GND vias moved out: %s; removed: %s' % (
    B.split('/')[-1], ToMM(x0), ToMM(x1), ToMM(y0), ToMM(y1), ', '.join(moved) or 'none', ' '.join(gone) or 'none'))
