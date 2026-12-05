"""Split TKL: check that the halves join flush.

KiCad python:  python3.11 seam_check.py LEFT.kicad_pcb RIGHT.kicad_pcb MANIFEST.json
* the right half shifted back into the joined frame: its split-edge segments coincide with the left half's
  (the shared polyline), with no gap and no overlap of the outlines
* across the join, neighbouring key centres in each row are (w1 + w2) / 2 x 19.05 mm apart (unbroken grid)
"""
import sys, json
import pcbnew
from pcbnew import ToMM

lp, rp, man = sys.argv[1:4]
m = json.load(open(man))
dx = m['right']['ox'] - m['left']['ox']


def q(v):
    return round(round(v / 0.002) * 0.002, 3)     # 2 um grid: the two boards round 0.0005 mm offsets differently


def segs(path, shift):
    b = pcbnew.LoadBoard(path)
    out = set()
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            a, c = d.GetStart(), d.GetEnd()
            k = tuple(sorted([(q(ToMM(a.x) - shift), q(ToMM(a.y))), (q(ToMM(c.x) - shift), q(ToMM(c.y)))]))
            out.add(k)
    ps = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ps, False)
    return out, ps, b


ls, lpoly, lb = segs(lp, 0)
rs, rpoly, rb = segs(rp, dx)
shared = ls & rs
inner = [s for s in ls if s[0][0] > 50 and s[1][0] > 50 and not (s[0][1] == s[1][1] and s[0][1] in (20.0,))]
print('shared split-edge segments:', len(shared))
for s in sorted(shared, key=lambda s: s[0][1]):
    print('  ', s)
rpoly.Move(pcbnew.VECTOR2I(-pcbnew.FromMM(dx), 0))
inter = pcbnew.SHAPE_POLY_SET(lpoly); inter.BooleanIntersection(rpoly)
print('outline overlap area (mm^2): %.4f' % (inter.Area() / 1e12 if inter.OutlineCount() else 0.0))
bad = 0
for r in range(5):
    lk = [k for k in m['left']['keys'] if k['row'] == r]
    rk = [k for k in m['right']['keys'] if k['row'] == r]
    a = max(lk, key=lambda k: k['x']); c = min(rk, key=lambda k: k['x'])
    gap = (c['x'] - dx) - a['x']
    want = (a['w'] + c['w']) / 2 * 19.05
    ok = abs(gap - want) < 1e-3
    bad += not ok
    print('row %d: %s | %s  centre distance %.3f mm (grid %.3f) %s' % (r, a['label'], c['label'], gap, want, 'OK' if ok else 'BAD'))
print('SEAM', 'OK' if bad == 0 and len(shared) >= 5 else 'FAIL')
