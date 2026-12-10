"""Replace the core bar in a board (one built with place_bar.py) by the current core-bar.kicad_pcb.

KiCad python:  python3.11 swap_bar.py CORE-BAR.kicad_pcb TARGET.kicad_pcb [OUT.kicad_pcb] [--old OLD-CORE-BAR.kicad_pcb]

Everything in the target's "core-bar" group (footprints, tracks, vias, keep-outs, graphics) is removed and the bar
is placed again at the same spot (the offset most of the parts the bar and the target share agree on: a change
order moves single parts, U101 in review 26, J101 in the halves' eco_usb_flush), so the bar's
interface vias land where the key layout's tracks end.  Footprints keep the target's schematic links (sheet path per
reference); a part new to the bar gets the target's core-sheet path with its own symbol uuid.  Bar parts that dropped
out of the group are removed too.  --old: the master the target's bar was taken from; copper of it that a change order
on the target left outside the group (same layer, ends and width, or via spot, at the bar's offset) goes as well.
Refill the zones and run renamenets.py with the target's netlist afterwards (its sheet-local net names).
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from pcbnew import ToMM
import place_bar

argv = sys.argv[1:]
old_pcb = None
if '--old' in argv:
    i = argv.index('--old'); old_pcb = argv[i + 1]; del argv[i:i + 2]
bar_pcb, target = argv[:2]
out = argv[2] if len(argv) > 2 else target
t = pcbnew.LoadBoard(target)
src = pcbnew.LoadBoard(bar_pcb)
g = [x for x in t.Groups() if x.GetName() == 'core-bar']
assert len(g) == 1, 'no single core-bar group in the target'
g = g[0]
ANCHOR = 'J101'                                          # (its sheet link serves the parts new to the bar)
import collections
pos_t = {f.GetReference(): f.GetPosition() for f in t.GetFootprints()}
votes = collections.Counter()
for f in src.GetFootprints():
    q = pos_t.get(f.GetReference())
    if q is not None:
        votes[(round(ToMM(q.x - f.GetPosition().x), 3), round(ToMM(q.y - f.GetPosition().y), 3))] += 1
(dx, dy), nv = votes.most_common(1)[0]
assert nv >= 10, votes.most_common(3)
x = dx + place_bar.BX
y = dy + place_bar.BY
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
if old_pcb:                                               # the old bar's copper outside the group
    ob = pcbnew.LoadBoard(old_pcb)
    ox, oy = pcbnew.FromMM(x - place_bar.BX), pcbnew.FromMM(y - place_bar.BY)
    tol = pcbnew.FromMM(0.02)
    def key(p):
        return (round(p.x / tol), round(p.y / tol))
    def keys(p):
        k = key(p)
        return {(k[0] + i, k[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1)}
    old = set()
    for o in ob.GetTracks():
        if o.GetClass() == 'PCB_VIA':
            p = o.GetPosition(); old.add(('via', key(pcbnew.VECTOR2I(p.x + ox, p.y + oy))))
        else:
            a, e = o.GetStart(), o.GetEnd()
            a, e = key(pcbnew.VECTOR2I(a.x + ox, a.y + oy)), key(pcbnew.VECTOR2I(e.x + ox, e.y + oy))
            old.add(('trk', o.GetLayer(), min(a, e), max(a, e), o.GetWidth()))
    ing = {it.m_Uuid.AsString() for it in items}
    gone_old = []
    for o in t.GetTracks():
        if o.m_Uuid.AsString() in ing:
            continue
        if o.GetClass() == 'PCB_VIA':
            hit = any(('via', k) in old for k in keys(o.GetPosition()))
        else:
            hit = any(('trk', o.GetLayer(), min(a, e), max(a, e), o.GetWidth()) in old
                      for a in keys(o.GetStart()) for e in keys(o.GetEnd()))
        if hit:
            gone_old.append(o)
    for o in gone_old:
        t.Remove(o)
    n += len(gone_old)
    print('swap_bar: %d items of the old bar outside the group removed' % len(gone_old))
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
