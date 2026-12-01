"""Add GND stitching vias where both GND pours are solid (>= 0.6 mm from fill edges and copper). KiCad python."""
import sys
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I
b = pcbnew.LoadBoard(sys.argv[1])
pitch = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0
gnd = b.FindNet('GND')
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
fills = {}
for z in b.Zones():
    if z.GetNetname() != 'GND' or z.GetIsRuleArea():
        continue
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        if z.IsOnLayer(L):
            fp = z.GetFilledPolysList(L)
            fills.setdefault(L, []).append(fp)
bb = b.GetBoardEdgesBoundingBox()
holes = [v.GetPosition() for v in b.GetTracks() if v.GetClass() == 'PCB_VIA']
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.HasHole():
            holes.append(p.GetPosition())
n = 0
x = ToMM(bb.GetLeft()) + 1.5
while x < ToMM(bb.GetRight()) - 1.0:
    y = ToMM(bb.GetTop()) + 1.5
    while y < ToMM(bb.GetBottom()) - 1.0:
        p = VECTOR2I(FromMM(x), FromMM(y))
        ok = True
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            inside = False
            for f in fills.get(L, []):
                # point must be inside and at least 0.6 mm away from the fill outline
                if f.Contains(p) and f.SquaredDistance(p) >= 0 and all(f.Contains(VECTOR2I(p.x + dx, p.y + dy)) for dx, dy in ((FromMM(0.6), 0), (-FromMM(0.6), 0), (0, FromMM(0.6)), (0, -FromMM(0.6)))):
                    inside = True
            ok = ok and inside
        if ok and all((h - p).EuclideanNorm() > FromMM(1.5) for h in holes):
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(p); v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3))
            v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(gnd)
            b.Add(v); holes.append(p); n += 1
        y += pitch
    x += pitch
b.Save(sys.argv[1])
print('stitching vias added:', n)
