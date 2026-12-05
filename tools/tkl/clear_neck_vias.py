"""Remove free GND stitching vias (no track on them, not locked) that pinch thin power tracks, so widen_region.py
can widen them: a via goes when its copper is within W/2 + 0.16 mm of a thin segment (< 0.45 mm, > 0.6 mm long)
of the listed nets.  KiCad python: python3.11 clear_neck_vias.py BOARD.kicad_pcb W NET [NET ...]"""
import sys, pcbnew
from pcbnew import FromMM, ToMM
b = pcbnew.LoadBoard(sys.argv[1]); W = float(sys.argv[2]); nets = set(sys.argv[3:]) | {'/core/' + n for n in sys.argv[3:]}
tr = list(b.GetTracks())
ends = {}
for t in tr:
    if t.GetClass() == 'PCB_TRACK':
        for p in (t.GetStart(), t.GetEnd()):
            ends.setdefault((p.x, p.y), []).append(t)
thin = [t for t in tr if t.GetClass() == 'PCB_TRACK' and t.GetNetname() in nets and ToMM(t.GetWidth()) < 0.45 and ToMM(t.GetLength()) > 0.6]
gone = []
for v in tr:
    if v.GetClass() != 'PCB_VIA' or v.GetNetname() != 'GND' or v.IsLocked():
        continue
    p = v.GetPosition()
    if any((q.GetStart() - p).EuclideanNorm() < v.GetWidth(pcbnew.F_Cu) // 2 or (q.GetEnd() - p).EuclideanNorm() < v.GetWidth(pcbnew.F_Cu) // 2
           for q in tr if q.GetClass() == 'PCB_TRACK' and q.GetNetname() == 'GND'):
        continue
    r = ToMM(v.GetWidth(pcbnew.F_Cu)) / 2
    if any(ToMM(pcbnew.SEG(t.GetStart(), t.GetEnd()).Distance(p)) - r < W / 2 + 0.16 for t in thin):
        gone.append(v)
pos = [(round(ToMM(v.GetPosition().x) - 20, 2), round(ToMM(v.GetPosition().y) - 20, 2)) for v in gone]
for v in gone:
    b.Remove(v)
b.Save(sys.argv[1])
print('clear_neck_vias: removed %d GND vias %s' % (len(gone), pos))
