"""Replace the core bar in a board (one built with place_bar.py) by the current core-bar.kicad_pcb.

KiCad python:  python3.11 swap_bar.py CORE-BAR.kicad_pcb TARGET.kicad_pcb [OUT.kicad_pcb]

Everything in the target's "core-bar" group (footprints, tracks, vias, keep-outs, graphics) is removed and the bar
is placed again at the same spot (found from J101, the USB-C port: review 26 moved U101 itself), so the bar's
interface vias land where the key layout's tracks end.  Footprints keep the target's schematic links (sheet path per
reference); a part new to the bar gets the target's core-sheet path with its own symbol uuid.  Bar parts that dropped
out of the group are removed too.  Refill the zones and run renamenets.py with the target's netlist afterwards (its sheet-local net names).
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from pcbnew import ToMM
import place_bar

bar_pcb, target = sys.argv[1:3]
out = sys.argv[3] if len(sys.argv) > 3 else target
t = pcbnew.LoadBoard(target)
src = pcbnew.LoadBoard(bar_pcb)
g = [x for x in t.Groups() if x.GetName() == 'core-bar']
assert len(g) == 1, 'no single core-bar group in the target'
g = g[0]
ANCHOR = 'J101'
u_t = [f for f in t.GetFootprints() if f.GetReference() == ANCHOR][0].GetPosition()
u_s = [f for f in src.GetFootprints() if f.GetReference() == ANCHOR][0].GetPosition()
x = ToMM(u_t.x - u_s.x) + place_bar.BX
y = ToMM(u_t.y - u_s.y) + place_bar.BY
links = {}
bar_refs = {f.GetReference() for f in src.GetFootprints()}
strays = []
for f in t.GetFootprints():
    ing = f.GetParentGroup() and f.GetParentGroup().GetName() == 'core-bar'
    if ing or f.GetReference() in bar_refs:
        links[f.GetReference()] = (f.GetPath(), f.GetSheetname(), f.GetSheetfile())
    if f.GetReference() in bar_refs and not ing:
        strays.append(f)          # a bar part that had dropped out of the group
items = list(g.GetItems())
g.SetLocked(False)
n = 0
for it in items:
    g.RemoveItem(it)
    t.Remove(it)
    n += 1
t.Remove(g)
for f in strays:
    t.Remove(f); n += 1
fps = place_bar.place(t, bar_pcb, x, y)
miss = []
for f in fps:
    r = f.GetReference()
    if r in links:
        f.SetPath(links[r][0]); f.SetSheetname(links[r][1]); f.SetSheetfile(links[r][2])
    else:
        sheet = links[ANCHOR][0].AsString().rsplit('/', 1)[0]
        f.SetPath(pcbnew.KIID_PATH('%s/%s' % (sheet, f.GetPath().AsString().rsplit('/', 1)[1])))
        f.SetSheetname(links[ANCHOR][1]); f.SetSheetfile(links[ANCHOR][2])
        miss.append(r)
t.Save(out)
print('swap_bar: removed %d items, placed %d footprints at (%.3f, %.3f); new (linked to the core sheet): %s' % (n, len(fps), x, y, miss or 'none'))
