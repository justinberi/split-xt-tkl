"""Split TKL review 23 (the user's request): the PCB's battery pocket ends where the printed case's pocket does.

KiCad python:  python3.11 eco_battery_wall.py BOARD_FACTS.json BOARD.kicad_pcb left|right

The printed case's pocket stops BATT_WALL (2.0 mm) behind the outer face (plates.py `pocket_p`); the PCB's pocket ran to
1.3 mm.  The pocket's outer side (its straight edge and the two r 1 arcs) moves DY = 0.7 mm inward and the two short
sides end 0.7 mm sooner, so the PCB's edge strip in front of the cell is 0.7 mm wider (1.0 mm once the board is
recessed 1.0 mm inside the case, plates.py PCB_RECESS).  Only Edge.Cuts changes; board_facts.json's `pocket` follows
(its y1: 0 -> -0.7), which eco_flush_edge.py, eco_rim_nofill.py and plates.py read.  Idempotent.
"""
import json
import sys
import pcbnew
from pcbnew import FromMM, ToMM

FACTS, PCB, SIDE = sys.argv[1:4]
DY, Y1_OLD = 0.7, 0.0
SHIFT = {'left': -20.0, 'right': 166.7375}[SIDE]
facts = json.load(open(FACTS))
px0, px1, py0, py1 = facts[SIDE]['pocket']
b = pcbnew.LoadBoard(PCB)
E = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
kx0, kx1 = px0 - SHIFT, px1 - SHIFT
ky_old, ky_new = 20 - Y1_OLD, 20 - Y1_OLD + DY
in_x = lambda d: ToMM(d.GetBoundingBox().GetLeft()) >= kx0 - 0.1 and ToMM(d.GetBoundingBox().GetRight()) <= kx1 + 0.1
tops = lambda ky: [d for d in E if in_x(d) and abs(ToMM(d.GetBoundingBox().GetTop()) - ky) < 0.06
                   and ToMM(d.GetBoundingBox().GetBottom()) <= ky + 1.06]
done = len(tops(ky_new)) == 3 and abs(py1 - (Y1_OLD - DY)) < 1e-6
if done:
    print(PCB, 'pocket wall already moved'); sys.exit(0)
assert abs(py1 - Y1_OLD) < 1e-6, (SIDE, 'facts pocket y1', py1)
top = tops(ky_old)
assert len(top) == 3 and sorted(d.GetShape() for d in top) == sorted([pcbnew.SHAPE_T_SEGMENT, pcbnew.SHAPE_T_ARC, pcbnew.SHAPE_T_ARC]), \
    (SIDE, 'pocket top edge + 2 arcs not found', len(top))
d = pcbnew.VECTOR2I(0, FromMM(DY))
ends = set()
for s in top:
    for p in (s.GetStart(), s.GetEnd()):
        ends.add((p.x, p.y))
    s.Move(d)
sides = 0
for s in E:
    if s in top or s.GetShape() != pcbnew.SHAPE_T_SEGMENT or not in_x(s):
        continue
    for get, put in ((s.GetStart, s.SetStart), (s.GetEnd, s.SetEnd)):
        p = get()
        if (p.x, p.y) in ends:
            assert s.GetStart().x == s.GetEnd().x, (SIDE, 'pocket side not vertical')
            put(pcbnew.VECTOR2I(p.x, p.y + d.y)); sides += 1
assert sides == 2, (SIDE, 'pocket sides', sides)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
facts[SIDE]['pocket'] = [px0, px1, py0, round(Y1_OLD - DY, 4)]
json.dump(facts, open(FACTS, 'w'), indent=1)
print(PCB, 'pocket outer side moved %.1f mm in; facts pocket' % DY, facts[SIDE]['pocket'])
