"""Split TKL: after swap_bar.py puts a new bar master into a half, take out the half's own copper that now runs into
the bar: every unlocked track / via named in a DRC error (clearance, short, crossing, hole clearance, mask bridge,
item not allowed) that is not a copy of a master item (bar_match.py's offset and keys).  The nets it breaks are
rejoined by reroute_half.sh (incroute.py).
KiCad python: python3.11 clear_bar_conflicts.py SPLIT_TKL_DIR SIDE DRC.json"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from pcbnew import FromMM
import layout_tkl_split as LY
from gen_tkl import OX, OY

D, side, drc = sys.argv[1:4]
B = os.path.join(D, side, '%s.kicad_pcb' % side)
m = pcbnew.LoadBoard(os.path.join(D, 'core-bar-%s' % side, 'core-bar-%s.kicad_pcb' % side))
h = pcbnew.LoadBoard(B)
ox, oy = FromMM(OX[side] + LY.BARS[side] - 20.0), FromMM(OY - 20.0)
tol = FromMM(0.02)
key = lambda p: (round(p.x / tol), round(p.y / tol))
keys = lambda p: {(key(p)[0] + i, key(p)[1] + j) for i in (-1, 0, 1) for j in (-1, 0, 1)}
sh = lambda p: pcbnew.VECTOR2I(p.x + ox, p.y + oy)
master = set()
for t in m.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        master.add(('via', key(sh(t.GetPosition()))))
    else:
        a, e = key(sh(t.GetStart())), key(sh(t.GetEnd()))
        master.add(('trk', t.GetLayer(), min(a, e), max(a, e), t.GetWidth()))
def is_master(t):
    if t.GetClass() == 'PCB_VIA':
        return any(('via', k) in master for k in keys(t.GetPosition()))
    return any(('trk', t.GetLayer(), min(a, e), max(a, e), t.GetWidth()) in master
               for a in keys(t.GetStart()) for e in keys(t.GetEnd()))
ERR = {'clearance', 'shorting_items', 'tracks_crossing', 'hole_clearance', 'solder_mask_bridge', 'items_not_allowed'}
named = {it['uuid'] for v in json.load(open(drc))['violations'] if v['severity'] == 'error' and v['type'] in ERR
         for it in v['items']}
gone = [t for t in h.GetTracks() if t.m_Uuid.AsString() in named and not t.IsLocked() and not is_master(t)]
nets = sorted({t.GetNetname() for t in gone})
for t in gone:
    h.Remove(t)
h.Save(B)
print('clear_bar_conflicts: %d items of the half\'s own copper out, nets %s' % (len(gone), nets))
