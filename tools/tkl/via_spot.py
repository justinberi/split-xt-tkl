"""Find spots near a via where it could move out of the SMD pad it sits in: hole edge >= 0.1 mm off that pad, via
copper clear of other-net copper (CLR) on both layers and of holes, and straight links from every track end on the
via to the new spot clear on their layers.  Prints the best few (nearest first).
python3.11 via_spot.py BOARD X Y [DX DY]   (bar mm)"""
import sys, math
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

b = pcbnew.LoadBoard(sys.argv[1])
x, y = float(sys.argv[2]), float(sys.argv[3])
dx, dy = (float(sys.argv[4]), float(sys.argv[5])) if len(sys.argv) > 5 else (0.0, 0.0)
P = VECTOR2I(FromMM(x + 20 + dx), FromMM(y + 20 + dy))
v = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and (t.GetPosition() - P).EuclideanNorm() < FromMM(0.03)][0]
P = v.GetPosition(); net = v.GetNetCode(); R = v.GetWidth(pcbnew.F_Cu) // 2; H = v.GetDrillValue() // 2
CLR, HCLR = FromMM(0.16), FromMM(0.25)
pads = [p for f in b.GetFootprints() for p in f.Pads()]
host = [p for p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.GetNetCode() == net and
        p.GetEffectiveShape(pcbnew.B_Cu if p.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu).Collide(pcbnew.SHAPE_CIRCLE(P, 0), 0)]
own = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetNetCode() == net and
       ((t.GetStart() - P).EuclideanNorm() <= R or (t.GetEnd() - P).EuclideanNorm() <= R)]
others = [t for t in b.GetTracks() if t.GetNetCode() != net]
vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t is not v]
def clear(sh, L):
    if any(o.IsOnLayer(L) and o.GetEffectiveShape(L).Collide(sh, CLR) for o in others):
        return False
    return not any(p.IsOnLayer(L) and p.GetNetCode() != net and p.GetEffectiveShape(L).Collide(sh, CLR) for p in pads)
res = []
for rr in [k * 0.05 for k in range(4, 30)]:
    for k in range(32):
        a = 2 * math.pi * k / 32
        N = VECTOR2I(int(P.x + FromMM(rr) * math.cos(a)), int(P.y + FromMM(rr) * math.sin(a)))
        hole = pcbnew.SHAPE_CIRCLE(N, H)
        if any(h.GetEffectiveShape(pcbnew.B_Cu if h.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu).Collide(hole, FromMM(0.1)) for h in host):
            continue
        if any(p.HasHole() and p.GetEffectiveHoleShape().Collide(hole, HCLR) for p in pads):
            continue
        if any((o.GetPosition() - N).EuclideanNorm() < FromMM(0.6) + 2 * H for o in vias):
            continue
        if not all(clear(pcbnew.SHAPE_CIRCLE(N, R), L) for L in (pcbnew.F_Cu, pcbnew.B_Cu)):
            continue
        ok = True
        for t in own:
            far = t.GetEnd() if (t.GetStart() - P).EuclideanNorm() <= R else t.GetStart()
            if not clear(pcbnew.SHAPE_SEGMENT(far, N, t.GetWidth()), t.GetLayer()):
                ok = False; break
        if ok:
            res.append((rr, round(ToMM(N.x) - 20 - dx, 3), round(ToMM(N.y) - 20 - dy, 3)))
    if len(res) >= 4:
        break
print('host pads', [(h.GetParentFootprint().GetReference(), h.GetNumber()) for h in host], 'spots', res[:6])
