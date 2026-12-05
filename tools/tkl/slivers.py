"""List GND fill islands at least 10 mm long tied down by at most one via / plated hole (candidates for
stitch_strips.py or kill_strips.py).  KiCad python: python3.11 slivers.py BOARD.kicad_pcb"""
import sys,pcbnew
from pcbnew import ToMM
b=pcbnew.LoadBoard(sys.argv[1]); pcbnew.ZONE_FILLER(b).Fill(b.Zones())
g=b.FindNet('GND').GetNetCode()
holes=[t.GetPosition() for t in b.GetTracks() if t.GetClass()=='PCB_VIA' and t.GetNetCode()==g]+[p.GetPosition() for f in b.GetFootprints() for p in f.Pads() if p.GetNetCode()==g and p.HasHole()]
bad=[]
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetNetCode()!=g: continue
    for L in z.GetLayerSet().Seq():
        fp=z.GetFilledPolysList(L)
        for i in range(fp.OutlineCount()):
            o=fp.Outline(i); bb=o.BBox(); ln=ToMM(max(bb.GetWidth(),bb.GetHeight()))
            nh=sum(1 for h in holes if o.PointInside(h))
            if nh<=1 and ln>=10: bad.append((round(ln,1),round(abs(o.Area())/1e12,1),nh,b.GetLayerName(L),round(ToMM(bb.GetLeft()),1),round(ToMM(bb.GetTop()),1),round(ToMM(bb.GetRight()),1),round(ToMM(bb.GetBottom()),1)))
print('slivers >=10 mm with <=1 hole:',sorted(bad,reverse=True))
