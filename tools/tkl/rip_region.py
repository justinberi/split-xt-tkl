"""Delete a net's tracks / vias inside a box so incroute.py can re-route that stretch (wider, or another way).

KiCad python:  python3.11 rip_region.py BOARD.kicad_pcb NET X0 Y0 X1 Y1 [LAYER|*] [--narrow W] [--all]
  coordinates in bar mm (board mm - 20); a track goes if either end (or its midpoint) lies in the box.
  --narrow W  only tracks narrower than W mm;  --all  also locked items (interface vias are never removed:
  vias on the interface line y = 21.2 stay).
NET may be given without the '/core/' prefix."""
import sys
import pcbnew
from pcbnew import FromMM, ToMM

a = sys.argv[1:]
narrow = float(a[a.index('--narrow') + 1]) if '--narrow' in a else None
allow_locked = '--all' in a
pos = [x for i, x in enumerate(a) if not x.startswith('--') and not (i > 0 and a[i - 1] == '--narrow')]
path, net = pos[0], pos[1]
x0, y0, x1, y1 = (float(v) + 20 for v in pos[2:6])
layer = pos[6] if len(pos) > 6 else '*'
b = pcbnew.LoadBoard(path)
names = {n for n in (net, '/core/' + net) if b.FindNet(n)}
assert names, 'no net ' + net
inside = lambda p: x0 <= ToMM(p.x) <= x1 and y0 <= ToMM(p.y) <= y1
gone = []
for t in list(b.GetTracks()):
    if t.GetNetname() not in names or (t.IsLocked() and not allow_locked):
        continue
    if t.GetClass() == 'PCB_VIA':
        if abs(ToMM(t.GetPosition().y) - 41.2) < 0.05 or not inside(t.GetPosition()):
            continue
    else:
        if layer != '*' and b.GetLayerName(t.GetLayer()) != layer:
            continue
        if narrow is not None and ToMM(t.GetWidth()) >= narrow - 1e-6:
            continue
        mid = pcbnew.VECTOR2I((t.GetStart().x + t.GetEnd().x) // 2, (t.GetStart().y + t.GetEnd().y) // 2)
        if not (inside(t.GetStart()) or inside(t.GetEnd()) or inside(mid)):
            continue
    gone.append(t)
for t in gone:
    b.Remove(t)
b.Save(path)
print('rip_region %s: removed %d items' % (net, len(gone)))
