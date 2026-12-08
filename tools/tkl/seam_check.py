"""Split TKL: check that the cased halves join flush.

KiCad python:  python3.11 seam_check.py LEFT.kicad_pcb RIGHT.kicad_pcb MANIFEST.json
Each case has a LY.WALL mm wall along the split edge whose outer face lies on the half-pitch line LY.SP.
* in the joined frame (the right half shifted back), each half's PCB split edge lies exactly WALL inside LY.SP
  (every split-edge segment WALL from the line, on its own side), the outlines don't overlap, and the gap between
  the two PCBs is 2 x WALL everywhere along the split: room for both walls, whose outer faces meet on LY.SP
* across the join, neighbouring key centres in each row are (w1 + w2) / 2 x 19.05 mm apart (unbroken grid)
Review 22: the case has no split wall and the PCB edge is flush with the case layers on the half-pitch line, so the inset
SEAM_INSET defaults to 0 (set SEAM_INSET=1 to check a review-21 board): every split-edge segment on the line, the outlines touching, not overlapping.
"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import pcbnew
from pcbnew import ToMM, FromMM
import layout_tkl_split as LY
WALL = float(os.environ.get('SEAM_INSET', 0.0))   # review 22: the PCB edge is on the half-pitch line; 1.0 for review 21

lp, rp, man = sys.argv[1:4]
m = json.load(open(man))
dx = m['right']['ox'] - m['left']['ox']
ox, oy = m['left']['ox'], m['left'].get('oy', 20.0)
V = lambda x, y: pcbnew.VECTOR2I(FromMM(x + ox), FromMM(y + oy))
sp = [pcbnew.SEG(V(*LY.SP[i]), V(*LY.SP[i + 1])) for i in range(len(LY.SP) - 1)]
d_sp = lambda p: min(ToMM(s.Distance(p)) for s in sp)


def load(path, shift):
    b = pcbnew.LoadBoard(path)
    ps = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ps, False)
    ps.Move(pcbnew.VECTOR2I(-FromMM(shift), 0))
    segs = []
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            s = pcbnew.SEG(d.GetStart() - pcbnew.VECTOR2I(FromMM(shift), 0), d.GetEnd() - pcbnew.VECTOR2I(FromMM(shift), 0))
            if d_sp((s.A + s.B) / 2) < WALL + 0.5:
                segs.append(s)
    return ps, segs


lpoly, lsegs = load(lp, 0)
rpoly, rsegs = load(rp, dx)
bad = 0
for name, segs, own in (('left', lsegs, lpoly), ('right', rsegs, rpoly)):
    # midpoints exactly WALL from the line; corners at least WALL (an outside step corner is WALL x sqrt 2 away)
    off = [abs(d_sp((s.A + s.B) / 2) - WALL) for s in segs]
    worst = max(off) if off else 1e9
    ok = len(segs) >= 5 and worst < 2e-3 and min(d_sp(p) for s in segs for p in (s.A, s.B)) > WALL - 2e-3
    bad += not ok
    print('%s: %d split-edge segments, each %.3f mm inside the half-pitch line (worst deviation %.4f mm) %s'
          % (name, len(segs), WALL, worst, 'OK' if ok else 'BAD'))
inter = pcbnew.SHAPE_POLY_SET(lpoly); inter.BooleanIntersection(rpoly)
area = inter.Area() / 1e12 if inter.OutlineCount() else 0.0
gap = min(ToMM(a.Distance(b)) for a in lsegs for b in rsegs)
ok = area < (1e-6 if WALL > 0 else 0.01) and abs(gap - 2 * WALL) < 2e-3   # touching edges: < 0.1 um along the seam (0.1 um rounding)
bad += not ok
print('outline overlap %.4f mm^2; PCB-to-PCB gap along the split %.3f mm (2 x %.1f mm wall) %s' % (area, gap, WALL, 'OK' if ok else 'BAD'))
for r in range(5):
    lk = [k for k in m['left']['keys'] if k['row'] == r]
    rk = [k for k in m['right']['keys'] if k['row'] == r]
    a = max(lk, key=lambda k: k['x']); c = min(rk, key=lambda k: k['x'])
    g = (c['x'] - dx) - a['x']
    want = (a['w'] + c['w']) / 2 * 19.05
    ok = abs(g - want) < 1e-3
    bad += not ok
    print('row %d: %s | %s  centre distance %.3f mm (grid %.3f) %s' % (r, a['label'], c['label'], g, want, 'OK' if ok else 'BAD'))
print('SEAM', 'OK' if bad == 0 else 'FAIL')
