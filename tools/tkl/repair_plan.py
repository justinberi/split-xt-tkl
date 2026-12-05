"""Rip-up plan for the nets KiCad still reports unconnected (after a routing pass).

KiCad python:  python3.11 repair_plan.py BOARD.kicad_pcb DRC.json BASE_PLAN.json OUT_PLAN.json [RADIUS_MM]
For every unconnected pair (signal nets; GND pairs are left to the GND clean-up), the unlocked tracks and vias of
signal nets inside the pair's bounding box grown by RADIUS (default 2.0 mm) are removed from the board (locked
interface vias stay).  Route order: the
open nets first, then the ripped neighbours.  Widths / no-go areas from BASE_PLAN.  Feed OUT_PLAN to eco_finish.sh.
"""
import sys, json, re
import pcbnew
from pcbnew import ToMM

pcb, drc, base, out = sys.argv[1:5]
R = float(sys.argv[5]) if len(sys.argv) > 5 else 2.0
b = pcbnew.LoadBoard(pcb)
d = json.load(open(drc))
bp = json.load(open(base))
open_nets, boxes = [], []
for u in d.get('unconnected_items', []):
    nets = set()
    pts = []
    for it in u['items']:
        m = re.search(r'\[([^\]]+)\]', it['description'])
        if m:
            nets.add(m.group(1))
        pts.append((it['pos']['x'], it['pos']['y']))
    nets.discard('GND')
    if len(nets) != 1:
        continue
    n = nets.pop()
    if n not in open_nets:
        open_nets.append(n)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    boxes.append((min(xs) - R, min(ys) - R, max(xs) + R, max(ys) + R))
rip = set(open_nets)
removed = 0
for t in list(b.GetTracks()):
    n = t.GetNetname()
    if not n or n == 'GND' or t.IsLocked():
        continue
    bb = t.GetBoundingBox()
    x1, y1, x2, y2 = ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())
    if any(x1 < c and x2 > a and y1 < e and y2 > bq for a, bq, c, e in boxes):
        rip.add(n)
        b.Remove(t); removed += 1
b.Save(pcb)
order = open_nets + sorted(rip - set(open_nets))
json.dump({'rip': [], 'route': order, 'connect': {}, 'width': bp.get('width', {}), 'nogo': bp.get('nogo', [])},
          open(out, 'w'), indent=1)
print('repair: open %s; removed %d tracks/vias of %d nets' % (open_nets, removed, len(rip)))
