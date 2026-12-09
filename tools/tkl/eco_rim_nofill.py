"""Review 22 pass B: no copper pour on the 1.3 mm rim in front of the battery pocket.

The rim (the board's edge strip between the pocket and the top edge) is 1.3 mm wide; with 0.3 mm copper-to-edge on both
sides the GND fill left a 0.25 mm sliver along it, ~87 mm long, on both layers.  A rule area (zone fills only) over the
rim, the pocket's width plus 1 mm each side, removes it; then every zone is refilled.
Review 25: with the pocket open to the top edge (no rim) it only removes that rule area and refills.
KiCad python:  python3.11 eco_rim_nofill.py BOARD_FACTS.json BOARD.kicad_pcb left|right"""
import sys, json
import pcbnew
from pcbnew import FromMM

FACTS, PCB, SIDE = sys.argv[1:4]
SHIFT = {'left': -20.0, 'right': 166.7375}[SIDE]          # case x = KiCad x + SHIFT; case y = 20 - KiCad y
px0, px1, py0, py1 = json.load(open(FACTS))[SIDE]['pocket']
K = lambda x, y: pcbnew.VECTOR2I(FromMM(x - SHIFT), FromMM(20 - y))
b = pcbnew.LoadBoard(PCB)
for z in [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName() == 'no_rim_fill']:
    b.Remove(z)
# review 25: the pocket open to the top edge (no rim): only the old rule area goes
o = pcbnew.SHAPE_POLY_SET(); assert b.GetBoardPolygonOutlines(o, False) and o.OutlineCount() == 1
if not o.Contains(K((px0 + px1) / 2, py1 + 0.5)):
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(PCB)
    print(PCB, 'no rim (battery notch): no_rim_fill removed, zones refilled')
    sys.exit(0)
x0, x1, y0, y1 = px0 - 1.0, px1 + 1.0, py1 - 0.2, py1 + 3.0     # from just inside the pocket to past the edge (+1.3)
z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName('no_rim_fill')
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False)
z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
ol = z.Outline(); ol.NewOutline()
for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
    v = K(x, y); ol.Append(v.x, v.y)
b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
print(PCB, 'no_rim_fill', (round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)), 'zones refilled')
