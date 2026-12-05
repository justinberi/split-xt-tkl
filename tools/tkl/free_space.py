"""Free component-side (B) rectangles on a bar / board: python3.11 free_space.py BOARD [W H] (mm, default 9 x 5)
Blocked: B-side courtyards (+0.25), B.Cu tracks (+0.3), non-GND vias (+0.5), rule areas / keep-outs, 0.5 mm board edge.
GND stitching vias count as free (they can move).  Prints the best rectangles (bar mm = board - 20) and how many
F.Cu track cells cross each (fewer = more solid ground under a switcher)."""
import sys, pcbnew
from pcbnew import ToMM
b = pcbnew.LoadBoard(sys.argv[1]); RW = float(sys.argv[2]) if len(sys.argv) > 2 else 9; RH = float(sys.argv[3]) if len(sys.argv) > 3 else 5
bb = b.GetBoardEdgesBoundingBox(); X0, Y0, X1, Y1 = ToMM(bb.GetX()), ToMM(bb.GetY()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())
G = 0.25; nx, ny = int((X1 - X0) / G), int((Y1 - Y0) / G)
blk = [[False] * nx for _ in range(ny)]; fcu = [[0] * nx for _ in range(ny)]
def mark(x0, y0, x1, y1, grid=blk, val=True):
    for j in range(max(0, int((y0 - Y0) / G)), min(ny, int((y1 - Y0) / G) + 1)):
        for i in range(max(0, int((x0 - X0) / G)), min(nx, int((x1 - X0) / G) + 1)):
            grid[j][i] = val if val is True else grid[j][i] + 1
mark(X0, Y0, X1, Y0 + 0.5); mark(X0, Y1 - 0.5, X1, Y1); mark(X0, Y0, X0 + 0.5, Y1); mark(X1 - 0.5, Y0, X1, Y1)
for f in b.GetFootprints():
    if not f.IsFlipped():
        continue
    c = f.GetCourtyard(pcbnew.B_CrtYd)
    r = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
    mark(ToMM(r.GetX()) - .25, ToMM(r.GetY()) - .25, ToMM(r.GetRight()) + .25, ToMM(r.GetBottom()) + .25)
for t in b.GetTracks():
    a, z = t.GetStart(), t.GetEnd()
    if t.GetClass() == 'PCB_VIA':
        if t.GetNetname() != 'GND':
            p = t.GetPosition(); mark(ToMM(p.x) - .8, ToMM(p.y) - .8, ToMM(p.x) + .8, ToMM(p.y) + .8)
        continue
    w = ToMM(t.GetWidth()) / 2 + (0.3 if t.GetLayer() == pcbnew.B_Cu else 0)
    n = max(1, int(ToMM(t.GetLength()) / 0.2))
    for k in range(n + 1):
        x = ToMM(a.x) + (ToMM(z.x) - ToMM(a.x)) * k / n; y = ToMM(a.y) + (ToMM(z.y) - ToMM(a.y)) * k / n
        if t.GetLayer() == pcbnew.B_Cu: mark(x - w, y - w, x + w, y + w)
        else: mark(x - w, y - w, x + w, y + w, fcu, 1)
for z in b.Zones():
    if z.GetIsRuleArea():
        r = z.GetBoundingBox(); mark(ToMM(r.GetX()), ToMM(r.GetY()), ToMM(r.GetRight()), ToMM(r.GetBottom()))
w, h = int(RW / G), int(RH / G); out = []
for j in range(ny - h):
    for i in range(nx - w):
        if any(blk[jj][ii] for jj in range(j, j + h) for ii in (i, i + w - 1)) or any(blk[jj][ii] for jj in (j, j + h - 1) for ii in range(i, i + w)):
            continue
        if any(blk[jj][ii] for jj in range(j, j + h) for ii in range(i, i + w)):
            continue
        out.append((sum(1 for jj in range(j, j + h) for ii in range(i, i + w) if fcu[jj][ii]), X0 + i * G - 20, Y0 + j * G - 20))
out.sort()
seen = []
for f_, x, y in out:
    if all(abs(x - a) > RW / 2 or abs(y - c) > RH / 2 for a, c in seen):
        seen.append((x, y)); print('free %.0fx%.0f at bar (%.2f, %.2f)-(%.2f, %.2f)  F.Cu cells %d' % (RW, RH, x, y, x + RW, y + RH, f_))
    if len(seen) >= int(__import__("os").environ.get("N", "8")): break
if not seen: print('no free %gx%g rectangle' % (RW, RH))
