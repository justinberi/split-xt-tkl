"""Apply the board-level drawing changes between two generator outputs to a routed board (review 20: the outline and
the battery outline moved; copper untouched).
KiCad python:  python3.11 sync_drawings.py OLD_GEN.kicad_pcb NEW_GEN.kicad_pcb ROUTED.kicad_pcb"""
import sys, pcbnew

def key(d):
    k = [d.GetClass(), d.GetLayer()]
    if d.GetClass() == 'PCB_SHAPE':
        k += [d.GetShape(), d.GetStart().x, d.GetStart().y, d.GetEnd().x, d.GetEnd().y, d.GetWidth()]
        if d.GetShape() == pcbnew.SHAPE_T_ARC:
            k += [d.GetArcMid().x, d.GetArcMid().y]
    else:
        k += [d.GetPosition().x, d.GetPosition().y, d.GetText()]
    return tuple(k)

old, new, routed = (pcbnew.LoadBoard(p) for p in sys.argv[1:4])
ko = {key(d) for d in old.GetDrawings()}
kn = {key(d): d for d in new.GetDrawings()}
gone = ko - set(kn)
add = [d for k, d in kn.items() if k not in ko]
KEEP, n_rm = [], 0
for d in list(routed.GetDrawings()):
    if key(d) in gone and d.GetParentGroup() is None:
        routed.Remove(d); KEEP.append(d); n_rm += 1
assert n_rm == len(gone), ('routed board lacks some old drawings', n_rm, len(gone))
for d in add:
    if d.GetClass() == 'PCB_SHAPE':
        c = pcbnew.PCB_SHAPE(routed); c.SetShape(d.GetShape())
        if d.GetShape() == pcbnew.SHAPE_T_ARC:
            c.SetArcGeometry(d.GetStart(), d.GetArcMid(), d.GetEnd())      # start/end alone leave the centre at 0,0
        else:
            c.SetStart(d.GetStart()); c.SetEnd(d.GetEnd())
        c.SetWidth(d.GetWidth()); c.SetLayer(d.GetLayer())
    else:
        c = pcbnew.PCB_TEXT(routed); c.SetText(d.GetText()); c.SetLayer(d.GetLayer()); c.SetPosition(d.GetPosition())
        c.SetTextSize(d.GetTextSize()); c.SetTextThickness(d.GetTextThickness()); c.SetMirrored(d.IsMirrored())
        c.SetHorizJustify(d.GetHorizJustify()); c.SetVertJustify(d.GetVertJustify())
    routed.Add(c)
routed.Save(sys.argv[3])
print('%s: removed %d, added %d drawings' % (sys.argv[3], n_rm, len(add)))
