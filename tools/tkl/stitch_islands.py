"""Stitch GND pour islands to the main planes: islands are joined into groups by the GND vias / PTH pads they share
(and GND tracks are ignored); every group but the largest gets a 0.6 / 0.3 via where a 0.36 mm disc sits inside one
of its islands and inside the main group's fill on the other layer (else any GND fill there), >= 0.9 mm from any
hole.  Zones must be filled (kicad-cli drc
--refill-zones --save-board first).  Prints the islands it could not stitch.
KiCad python: [DISC=0.36 HOLESP=0.9] python3.11 stitch_islands.py BOARD.kicad_pcb [OFFSET=20]"""
import sys, math, os
import pcbnew
from pcbnew import ToMM, FromMM, VECTOR2I

path = sys.argv[1]
OFF = float(sys.argv[2]) if len(sys.argv) > 2 else 20.0
RD, HS = float(os.environ.get('DISC', 0.36)), float(os.environ.get('HOLESP', 0.9))   # disc radius, hole spacing (env)
b = pcbnew.LoadBoard(path)
gz = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == 'GND']
fills = {lay: [z.GetFilledPolysList(lay) for z in gz if z.IsOnLayer(lay)] for lay in (pcbnew.F_Cu, pcbnew.B_Cu)}
holes = [t.GetPosition() for t in b.GetTracks() if t.GetClass() == 'PCB_VIA'] + \
        [p.GetPosition() for f in b.GetFootprints() for p in f.Pads() if p.GetDrillSize().x > 0]
ties = [t.GetPosition() for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t.GetNetname() == 'GND'] + \
       [p.GetPosition() for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == 'GND' and p.GetDrillSize().x > 0]
added, failed = [], []
LAYS = (pcbnew.F_Cu, pcbnew.B_Cu)
isl = [(lay, k, i) for lay in LAYS for k, fp in enumerate(fills[lay]) for i in range(fp.OutlineCount())]
par = {n: n for n in isl}
def find(n):
    while par[n] != n:
        par[n] = par[par[n]]; n = par[n]
    return n
for v in ties:
    hit = [n for n in isl if fills[n[0]][n[1]].Contains(v, n[2])]
    for a in hit[1:]:
        par[find(a)] = find(hit[0])
groups = {}
for n in isl:
    groups.setdefault(find(n), []).append(n)
area = lambda g: sum(fills[l][k].Outline(i).Area() for l, k, i in g)
main = max(groups.values(), key=area)
for g in groups.values():
    if g is main:
        continue
    spot = None
    for prefer_main in (True, False):
        for lay, k, i in sorted(g, key=lambda n: -fills[n[0]][n[1]].Outline(n[2]).Area()):
            fp = fills[lay][k]; other = LAYS[1 - LAYS.index(lay)]
            tgt = [(fills[l2][k2], i2) for l2, k2, i2 in main if l2 == other] if prefer_main else [(o, None) for o in fills[other]]
            bb = fp.Outline(i).BBox()
            x0, y0, x1, y1 = ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())
            for ix in range(int((x1 - x0) / 0.05) + 1):
                for iy in range(int((y1 - y0) / 0.05) + 1):
                    x, y = x0 + ix * 0.05, y0 + iy * 0.05
                    c = VECTOR2I(FromMM(x), FromMM(y))
                    ring = [c] + [VECTOR2I(FromMM(x + RD * math.cos(q * math.pi / 8)), FromMM(y + RD * math.sin(q * math.pi / 8))) for q in range(16)]
                    if all(fp.Contains(p, i) for p in ring) and all(any((o.Contains(p, j) if j is not None else o.Contains(p)) for o, j in tgt) for p in ring) \
                            and all(ToMM((h - c).EuclideanNorm()) > HS for h in holes):
                        spot = c; break
                if spot:
                    break
            if spot:
                break
        if spot:
            break
    bb = fills[g[0][0]][g[0][1]].Outline(g[0][2]).BBox()
    where = (round(ToMM(bb.GetLeft()) - OFF, 2), round(ToMM(bb.GetTop()) - OFF, 2), round(ToMM(bb.GetRight()) - OFF, 2), round(ToMM(bb.GetBottom()) - OFF, 2))
    if spot is None:
        failed.append((len(g), where)); continue
    v = pcbnew.PCB_VIA(b); v.SetPosition(spot); v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3)); v.SetNet(b.FindNet('GND')); b.Add(v)
    holes.append(spot)
    added.append((len(g), round(ToMM(spot.x) - OFF, 2), round(ToMM(spot.y) - OFF, 2)))
if added:
    b.Save(path)
print('stitch_islands: added', added, 'unstitched', failed)
