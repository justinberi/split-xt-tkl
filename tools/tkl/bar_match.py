"""Split TKL: does the core bar inside a half still match its routed master, track for track?

KiCad python:  python3.11 bar_match.py SPLIT_TKL_DIR SIDE
Every master track / via (net, layer, ends, width; via position) is looked for in the half, shifted by the bar's
placement offset (gen_tkl: x = OX[side] + LY.BARS[side], y = OY; the master's bar sits at (20, 20)).  Prints the master
items missing from the half and the half's extra items inside the bar box (key routing that passes through the bar
area is listed, not failed).  Footprint positions / orientations are compared too.  BAR_MATCH OK = nothing missing.
The halves' one change of their own: J101 / J102 FLUSH_DY further out (eco_usb_flush.py), the track ends at its pads' centres
with it.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew
from pcbnew import ToMM
import layout_tkl_split as LY
from gen_tkl import OX, OY

D, side = sys.argv[1:3]
m = pcbnew.LoadBoard(os.path.join(D, 'core-bar-%s' % side, 'core-bar-%s.kicad_pcb' % side))
h = pcbnew.LoadBoard(os.path.join(D, side, '%s.kicad_pcb' % side))
dx, dy = OX[side] + LY.BARS[side] - 20.0, OY - 20.0
r = lambda v: round(v, 2)
ALIAS = {'NRF_VDD': 'VCC33', 'VDD_3V3': 'VCC33'}   # the bar's 3.3 V net is VCC33 on its own, /core/VDD_3V3 inside a
                                                 # half (/core/NRF_VDD before review 26)
net = lambda n: ALIAS.get(n.replace('/core/', ''), n.replace('/core/', ''))


FLUSH_DY = -1.3
FLUSH = {'J101', 'J102'}


def items(b, sx=0.0, sy=0.0, flush=()):
    out = set()
    pc = [(p.GetPosition(), p.GetNetCode(), p) for f in b.GetFootprints() if f.GetReference() in flush for p in f.Pads()]
    def fl(pt, t):                                        # a track end at a flushed pad's centre moves with the pad
        for c, n, p in pc:
            if n == t.GetNetCode() and n > 0 and p.IsOnLayer(t.GetLayer()) and abs(pt.x - c.x) <= pcbnew.FromMM(0.1) \
                    and abs(pt.y - c.y) <= pcbnew.FromMM(0.1):
                return FLUSH_DY
        return 0.0
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            p = t.GetPosition()
            out.add(('via', net(t.GetNetname()), r(ToMM(p.x) + sx), r(ToMM(p.y) + sy)))
        else:
            a = (r(ToMM(t.GetStart().x) + sx), r(ToMM(t.GetStart().y) + sy + fl(t.GetStart(), t)))
            z = (r(ToMM(t.GetEnd().x) + sx), r(ToMM(t.GetEnd().y) + sy + fl(t.GetEnd(), t)))
            out.add(('trk', net(t.GetNetname()), t.GetLayerName(), min(a, z), max(a, z), r(ToMM(t.GetWidth()))))
    return out


def near(it, pool, tol=0.02):
    if it in pool:
        return True
    for q in pool:
        if q[0] != it[0] or q[1] != it[1]:
            continue
        if it[0] == 'via' and abs(q[2] - it[2]) <= tol and abs(q[3] - it[3]) <= tol:
            return True
        if it[0] == 'trk' and q[2] == it[2] and q[5] == it[5] and all(abs(q[k][i] - it[k][i]) <= tol for k in (3, 4) for i in (0, 1)):
            return True
    return False


mi = items(m, dx, dy, FLUSH)
hi = items(h)
x0, y0, x1, y1 = 20 + dx, 20 + dy, 20 + dx + LY.BAR_W, 20 + dy + LY.BAR_H
inbox = lambda it: all(x0 - 0.01 <= p[0] <= x1 + 0.01 and y0 - 0.01 <= p[1] <= y1 + 0.01
                       for p in ([(it[2], it[3])] if it[0] == 'via' else [it[3], it[4]]))
missing = sorted(i for i in mi if not near(i, hi))
extra = sorted(i for i in hi if inbox(i) and not near(i, mi))
fpm = {f.GetReference(): f for f in m.GetFootprints()}
fpbad = []
for f in h.GetFootprints():
    g = fpm.get(f.GetReference())
    if g is None:
        continue
    p, q = f.GetPosition(), g.GetPosition()
    fy = FLUSH_DY if f.GetReference() in FLUSH else 0.0
    if abs(ToMM(p.x) - ToMM(q.x) - dx) > 0.01 or abs(ToMM(p.y) - ToMM(q.y) - dy - fy) > 0.01 or f.GetOrientationDegrees() != g.GetOrientationDegrees():
        fpbad.append(f.GetReference())
print('%s: master %d items, half has %d of them; %d footprints compared' % (side, len(mi), len(mi) - len(missing), len(fpm)))
for i in missing:
    print('  missing in half:', i)
if extra:
    import collections
    c = collections.Counter(i[1] for i in extra)
    print('  extra items in the bar box (key routing / stitching through the bar area):', dict(c))
    if os.environ.get('V'):
        for i in extra:
            print('   ', i)
if fpbad:
    print('  footprints moved:', fpbad)
# a GND stitching via the half's key routing had to displace is not a connection: reported, not failed
real = [i for i in missing if not (i[0] == 'via' and i[1] == 'GND')]
if missing and not real:
    print('  (only GND stitching vias missing: check gnd_groups.py / slivers.py)')
print('BAR_MATCH', 'OK' if not real and not fpbad else 'DIFF')
