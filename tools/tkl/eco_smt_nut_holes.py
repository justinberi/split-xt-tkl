"""Review 22 (the user's request: a flush case bottom, no nuts standing under the plate): the case screws from the top
into SMT nuts (Sinhoo SMTSO2520CTJ, M2.5 x 2 mm) soldered flat end down on the bottom plate; each nut's 4.09 x 1.53 mm
pilot points up into the PCB.  The mounting holes become zx66:MountingHole_M2.5_SMTSO (4.2 mm plated, still GND; the nut
body drawn on B.Fab).  Swaps every H footprint in place (position, side, reference, schematic link kept).
KiCad python:  python3.11 eco_smt_nut_holes.py BOARD.kicad_pcb ZX66_PRETTY"""
import sys
import pcbnew
pcb, pretty = sys.argv[1:3]
b = pcbnew.LoadBoard(pcb); n = 0
for f in list(b.GetFootprints()):
    if str(f.GetFPID().GetLibItemName()) != 'MountingHole_M2.5_ISO7380':
        continue
    g = pcbnew.FootprintLoad(pretty, 'MountingHole_M2.5_SMTSO')
    g.SetFPID(pcbnew.LIB_ID('zx66', 'MountingHole_M2.5_SMTSO'))
    b.Add(g)
    if f.IsFlipped() != g.IsFlipped():
        g.Flip(g.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM if hasattr(pcbnew, 'FLIP_DIRECTION_TOP_BOTTOM') else False)
    g.SetPosition(f.GetPosition()); g.SetOrientation(f.GetOrientation())
    g.SetReference(f.GetReference()); g.SetValue(f.GetValue()); g.SetPath(f.GetPath())
    g.Reference().SetVisible(f.Reference().IsVisible()); g.Value().SetVisible(f.Value().IsVisible())
    g.Reference().SetPosition(f.Reference().GetPosition()); g.Value().SetPosition(f.Value().GetPosition())
    g.SetLocked(f.IsLocked())
    op = list(f.Pads())[0]
    for p in g.Pads():
        p.SetNet(op.GetNet())
    b.Remove(f); n += 1
b.Save(pcb); print(pcb, n, 'holes')
