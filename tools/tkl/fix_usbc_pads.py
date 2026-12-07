"""Review 21: the mid-mount USB-C SMD pads start 0.3 mm behind the board cut-out (was 0.2): pads 0.9 mm long instead of
1.0, the end at the cut-out moved back 0.1 mm, as in the library footprint.  Updates J101 / J102 on a board in place.
KiCad python:  python3.11 fix_usbc_pads.py BOARD.kicad_pcb"""
import sys
import pcbnew
from pcbnew import ToMM, FromMM
b = pcbnew.LoadBoard(sys.argv[1]); n = 0
for ref in ('J101', 'J102'):
    f = b.FindFootprintByReference(ref)
    assert 'CB1.6' in str(f.GetFPID().GetLibItemName()), ref
    cut = ToMM(f.GetPosition().y) - 4.0 + 6.70            # the cut-out's inner edge (footprint flipped: pads at +y)
    for p in f.Pads():
        if p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
            continue
        bb = p.GetBoundingBox(); top, bot = ToMM(bb.GetTop()), ToMM(bb.GetBottom())
        if abs(top - (cut + 0.3)) < 0.005:
            continue                                      # already done
        assert abs(top - (cut + 0.2)) < 0.005 and abs(bot - top - 1.0) < 0.005, (ref, p.GetNumber(), top, bot, cut)
        p.SetSizeY(FromMM(0.9))                           # pad angle 0 in the footprint: Y is the pad's length
        q = p.GetPosition(); p.SetPosition(pcbnew.VECTOR2I(q.x, q.y + FromMM(0.05)))
        bb = p.GetBoundingBox()
        assert abs(ToMM(bb.GetTop()) - (cut + 0.3)) < 0.005 and abs(ToMM(bb.GetBottom()) - bot) < 0.005, (ref, p.GetNumber(), ToMM(bb.GetTop()), ToMM(bb.GetBottom()))
        n += 1
b.Save(sys.argv[1]); print(sys.argv[1], n, 'pads')
