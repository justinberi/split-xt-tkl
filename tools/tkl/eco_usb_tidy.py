"""Review 26, design review 1: tidy the left bar's USB copper next to U106 (bar master and left half alike).

KiCad python:  python3.11 eco_usb_tidy.py BOARD DX     (DX: the bar's x offset in BOARD; 0 on the master, 101.263 on
the left half).  Removes the unlocked D+ chain beside the locked x 88.85 run (it overlaps it end to end) and the
unlocked knot of short D- segments between (85.45, 30.387) and U106.3, and lays one D- run (B.Cu, 0.254 mm) from the
locked run's end to the pad (the half's copies are locked, so there the locked stub into the pad is told by place): (85.45, 30.387) -> (85.613, 30.55) -> (87.713, 30.55).  Then refill, DRC, bar_match.py.
"""
import sys
import pcbnew
from pcbnew import FromMM, ToMM

B, DX = sys.argv[1], float(sys.argv[2])
b = pcbnew.LoadBoard(B)
inb = lambda q, x0, y0, x1, y1: FromMM(x0 + DX) <= q.x <= FromMM(x1 + DX) and FromMM(y0) <= q.y <= FromMM(y1)
rm = []
for t in b.GetTracks():
    if t.GetClass() != 'PCB_TRACK' or (t.IsLocked() and DX == 0):
        continue
    if abs(t.GetStart().x - FromMM(87.71 + DX)) < 2000 and abs(t.GetEnd().x - FromMM(87.71 + DX)) < 2000:
        continue                    # the locked stub into U106.3 (the half's bar copy is all locked)
    if t.GetNetname() == '/core/D+' and all(inb(q, 88.1, 29.9, 88.9, 32.5) for q in (t.GetStart(), t.GetEnd())):
        rm.append(t)
    if t.GetNetname() == '/core/D-' and all(inb(q, 85.44, 29.9, 87.8, 30.9) for q in (t.GetStart(), t.GetEnd())):
        rm.append(t)
dp = sum(t.GetNetname() == '/core/D+' for t in rm)
assert dp in (0, 4) and (len(rm) - dp) in (0, 13), (dp, len(rm) - dp)
net = None
for t in rm:
    if t.GetNetname() == '/core/D-':
        net = t.GetNet()
    b.Remove(t)
if net is not None:
    pts = [(85.45, 30.387), (85.613, 30.55), (87.713, 30.55)]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        s = pcbnew.PCB_TRACK(b)
        s.SetStart(pcbnew.VECTOR2I(FromMM(xa + DX), FromMM(ya)))
        s.SetEnd(pcbnew.VECTOR2I(FromMM(xb + DX), FromMM(yb)))
        s.SetWidth(FromMM(0.254)); s.SetLayer(pcbnew.B_Cu); s.SetNet(net)
        s.SetLocked(DX != 0)
        b.Add(s)
b.Save(B)
print('eco_usb_tidy %s: removed %d D+ and %d D- segments' % (B.split('/')[-1], dp, len(rm) - dp))
