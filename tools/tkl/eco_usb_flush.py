"""Split TKL review 23 (the user's request): USB-C receptacles flush with the case's outer face.

KiCad python:  python3.11 eco_usb_flush.py BOARD.kicad_pcb

The mid-mount receptacles' faces were at the review-21 edge (case y 0), 1.3 mm inside the flush edge behind a 12.8 mm
mouth.  J101 and J102 move 1.3 mm out (KiCad y -1.3), so the face is on the case's outer face (case y 1.3); the case
then encloses the shell with 0.2 mm all round (tools/tkl/plates/print_parts.py).  Every track leaves the receptacles'
pads straight back (away from the edge), so each track end at a moved pad's centre moves with it and that stub just
gets 1.3 mm longer (the jogs further back keep their shape); vias (also those inside a pad's outline) stay put.  The outline (a 9.54 mm slot, open to the edge,
in place of the mouth and cut-out) comes from plates.py's `pcb_outline` through eco_flush_edge.py.  Zones refilled.
Idempotent, receptacle by receptacle: one already at the flush position is left alone (a half whose bar was just
swapped in from the master, swap_bar.py, has J101 back at the master's y and J102 still flush).
"""
import sys
import pcbnew
from pcbnew import FromMM, ToMM

PCB = sys.argv[1]
DY = -1.3
OLD_Y, NEW_Y = 24.0, 24.0 + DY                          # the receptacles' KiCad y before / after
b = pcbnew.LoadBoard(PCB)
fps = [f for f in (b.FindFootprintByReference(r) for r in ('J101', 'J102')) if f]
ys = [round(ToMM(f.GetPosition().y), 4) for f in fps]
assert all(abs(y - NEW_Y) < 1e-4 or abs(y - OLD_Y) < 1e-4 for y in ys), (PCB, 'unexpected receptacle y', ys)
fps = [f for f, y in zip(fps, ys) if abs(y - OLD_Y) < 1e-4]
if not fps:
    print(PCB, 'already flush', ys)
    sys.exit(0)
assert all(f.GetFPIDAsString().endswith('USB-C-SMD_TYPE-C-16P-CB1.6-073') for f in fps)

vias = {(v.GetPosition().x, v.GetPosition().y) for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T}
moves = []                                              # (track, which end)
for f in fps:
    for pd in f.Pads():
        net = pd.GetNetCode()
        if net <= 0:
            continue
        for t in b.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T or t.GetNetCode() != net or not pd.IsOnLayer(t.GetLayer()):
                continue
            for end, pt in (('s', t.GetStart()), ('e', t.GetEnd())):
                c = pd.GetPosition()               # only ends at the pad's centre: the stubs then just get longer, and
                if (pt.x, pt.y) in vias or abs(pt.x - c.x) > FromMM(0.1) or abs(pt.y - c.y) > FromMM(0.1):
                    continue                       # the jogs at the pads' far ends (+0.45 .. +1.15) keep their shape
                moves.append((t, end))
moves = list({(id(t), e): (t, e) for t, e in moves}.values())
for t, e in moves:
    o = t.GetEnd() if e == 's' else t.GetStart()
    assert abs(o.x - (t.GetStart() if e == 's' else t.GetEnd()).x) < FromMM(0.06), \
        (PCB, 'a track leaves a pad sideways: stretching it would bend it', t.GetNetname())
d = pcbnew.VECTOR2I(0, FromMM(DY))
for f in fps:
    f.Move(d)
for t, e in moves:
    p = t.GetStart() if e == 's' else t.GetEnd()
    q = pcbnew.VECTOR2I(p.x, p.y + d.y)
    t.SetStart(q) if e == 's' else t.SetEnd(q)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
print(PCB, 'moved', [f.GetReference() for f in fps], 'by', DY, 'mm; stretched', len(moves), 'track ends')
