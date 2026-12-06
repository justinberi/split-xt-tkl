"""Review 21: drop the M2.5 hole between the USB-C receptacles (mid-mount shell legs at +-5.62 mm leave no room for
the screw head) and its round keep-out; the battery-end strip hole H7 becomes H6 (gen_tkl numbers them that way now).
KiCad python:  python3.11 eco_drop_port_hole.py BOARD.kicad_pcb SIDE        (a half or, with SIDE=bar-left/right, a master)"""
import sys
import pcbnew
from pcbnew import ToMM
path, side = sys.argv[1:3]
b = pcbnew.LoadBoard(path)
KEEP = []
name = {'left': 'hole 76 4.5', 'right': 'hole 16.3 4.5', 'bar-left': 'hole 76 4.5', 'bar-right': 'hole 16.3 4.5'}[side]
for z in list(b.Zones()):
    if z.GetIsRuleArea() and z.GetZoneName() == name:
        b.Remove(z); KEEP.append(z); print('removed keep-out', name)
if not side.startswith('bar'):
    h6, h7 = b.FindFootprintByReference('H6'), b.FindFootprintByReference('H7')
    j = [ToMM(b.FindFootprintByReference(r).GetPosition().x) for r in ('J101', 'J102')]
    assert h6 and min(j) < ToMM(h6.GetPosition().x) < max(j), 'H6 is not the hole between the ports'
    print('removed H6 at (%.2f, %.2f)' % (ToMM(h6.GetPosition().x), ToMM(h6.GetPosition().y)))
    b.Remove(h6); KEEP.append(h6)
    h7.SetReference('H6'); print('H7 -> H6')
b.Save(path)
