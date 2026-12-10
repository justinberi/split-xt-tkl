"""Split 80% (TKL, ANSI) layout proposal: key positions, flush-joining split edge, core bar + battery zones -> SVG.

python3 layout_tkl_split.py OUT.svg

Units: U = 19.05 mm key pitch.  Key area origin = left edge + M, top = BAR_H + GAP.
The split edge runs along key-cell boundaries (half-pitch lines), so the two outlines are the same polyline and the
halves butt together with the 19.05 mm grid unbroken across the join.
"""
import sys

U = 19.05
M = 1.0            # PCB margin around the key cells on the outer edges
BAR_H = 22.0       # core bar strip (bar is 22 x 92 mm, top edge = board edge, antenna at the edge)
GAP = 0.5          # bar bottom edge -> top of the function-row key cells
BAR_W = 92.0
Y0 = BAR_H + GAP

# (x, y, w, label) in key units; rows: number 0, Q 1, A 2, Z 3, bottom 4.
# Function keys in a 3 x 5 block on the left of the left half (like the Quefrency 65XT's macro block): spare keys M1,
# M2 and Esc on top (review 19, the user's choice: M2 and Esc swapped in the keymap only), the F-key groups of four as columns.  Nav cluster beside the main block, PrtSc row level with Bksp.
OFF = 3.25          # main block starts after the F block + 0.25 U gap
K = []
def row(y, items, off=OFF):
    for x, w, lab in items:
        K.append((x + off, y, w, lab))
for r, labs in enumerate([('M1', 'M2', 'Esc'), ('F1', 'F5', 'F9'), ('F2', 'F6', 'F10'), ('F3', 'F7', 'F11'), ('F4', 'F8', 'F12')]):
    row(r, [(i, 1, l) for i, l in enumerate(labs)], off=0)
row(0, [(0, 1, '`')] + [(i, 1, str(i % 10)) for i in range(1, 11)] + [(11, 1, '-'), (12, 1, '='), (13, 2, 'Bksp'),
        (15.25, 1, 'PrtSc'), (16.25, 1, 'ScrLk'), (17.25, 1, 'Pause')])
row(1, [(0, 1.5, 'Tab')] + [(1.5 + i, 1, c) for i, c in enumerate('QWERTYUIOP[]')] + [(13.5, 1.5, '\\'),
        (15.25, 1, 'Ins'), (16.25, 1, 'Home'), (17.25, 1, 'PgUp')])
row(2, [(0, 1.75, 'Caps')] + [(1.75 + i, 1, c) for i, c in enumerate("ASDFGHJKL;'")] + [(12.75, 2.25, 'Enter'),
        (15.25, 1, 'Del'), (16.25, 1, 'End'), (17.25, 1, 'PgDn')])
row(3, [(0, 2.25, 'Shift')] + [(2.25 + i, 1, c) for i, c in enumerate('ZXCVBNM,./')] + [(12.25, 2.75, 'Shift'),
        (16.25, 1, '↑')])
# review 9 (the user's choice): the spaces meet under B; review 13: Ctrl 1.25, Win 1.5, Alt 1.25, Space 2.75 on the left.
# Review 16 (the user's choice): full ANSI modifiers on both halves and the row-4 split between B and N (7.25 u, the
# Z row's split), like Keebio's Quefrency / Sinc: Ctrl, Win, Alt 1.25u and a 3.5u Space (a 3D-printed cap: no
# low-profile set has one) on the left; a 2.75u Space (a stock right-Shift cap) then Fn, Alt, Menu, Ctrl 1.25u on the
# right, in their old places.  Fn2 is gone (see GHOSTS).
row(4, [(0, 1.25, 'Ctrl'), (1.25, 1.25, 'Win'), (2.5, 1.25, 'Alt'), (3.75, 3.5, 'Space'),
        (7.25, 2.75, 'Space'), (10, 1.25, 'Fn'), (11.25, 1.25, 'Alt'), (12.5, 1.25, 'Menu'),
        (13.75, 1.25, 'Ctrl'), (15.25, 1, '←'), (16.25, 1, '↓'), (17.25, 1, '→')])
# Retired keys (x, row, w, label) at their old places: not placed, but still counted for the reference numbers, the
# matrix columns and the LED chain order, so the keys after them keep their references and nets (review 16: an ECO
# on the routed boards).  Their matrix position stays empty.
GHOSTS = [(9.0 + OFF, 4, 1, 'Fn2')]
ROWS = [0, 1, 2, 3, 4]
SPLIT = {r: v + OFF for r, v in {0: 7.0, 1: 6.5, 2: 6.75, 3: 7.25, 4: 7.25}.items()}   # key-unit x of the boundary
WIDTH_U = OFF + 18.25
W = 2 * M + WIDTH_U * U
H = Y0 + 5 * U + M

def X(u): return M + u * U
def Yk(u): return Y0 + u * U

# split polyline, top to bottom (mm).  F-row -> number-row step sits in the middle of the 0.25 U gap.
def split_poly():
    p = [(X(SPLIT[0]), 0.0)]
    prev = 0
    for r in ROWS[1:]:
        p += [(X(SPLIT[prev]), Yk(r)), (X(SPLIT[r]), Yk(r))]
        prev = r
    p.append((X(SPLIT[prev]), H))
    out = [p[0]]
    for q in p[1:]:
        if abs(q[0] - out[-1][0]) > 1e-9 or abs(q[1] - out[-1][1]) > 1e-9:
            out.append(q)
    # review 16: rows 3 and 4 split at the same x, so drop the straight-through points (inset_split needs corners)
    i = 1
    while i < len(out) - 1:
        (ax, ay), (bx, by), (cx, cy) = out[i - 1], out[i], out[i + 1]
        if (abs(ax - bx) < 1e-9 and abs(bx - cx) < 1e-9) or (abs(ay - by) < 1e-9 and abs(by - cy) < 1e-9):
            del out[i]
        else:
            i += 1
    return out

SP = split_poly()
LEFT = [(0, 0)] + SP + [(0, H)]          # the halves' outlines up to the half-pitch line (the case outline at the join)
RIGHT = SP + [(W, H), (W, 0)]

# Review 21 and before: each half's case had a WALL mm wall along the split edge whose OUTER face lies on SP, so the
# generated PCB split edge sits WALL inside SP (8.525 mm from the key centres next to it).  gen_tkl.py still builds
# that outline; since review 22 tools/tkl/eco_battery_rim.py and eco_flush_edge.py move the edges: the PCB follows
# the case outline (recessed 1.0 mm inside it since review 23), its split edge on SP and its outer edges FLUSH_OUT beyond the generated ones.
WALL = 1.0
FLUSH_OUT = 1.3


def _inside(pts, x, y):
    c = False
    for i in range(len(pts)):
        (x1, y1), (x2, y2) = pts[i - 1], pts[i]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def inset_split(pts, d=None, outer=0.0):
    """pts with its split-edge segments (consecutive SP points) moved d mm inward and every other edge outer mm
    outward; rectilinear outlines only"""
    d = WALL if d is None else d
    n = len(pts)
    spi = {p: i for i, p in enumerate(SP)}
    lines = []                                  # per edge i (pts[i] -> pts[i+1]): ('x', c) or ('y', c)
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        a, b = spi.get(pts[i]), spi.get(pts[(i + 1) % n])
        off = d if a is not None and b is not None and abs(a - b) == 1 else -outer
        nx, ny = -(y2 - y1), (x2 - x1)
        ln = (nx * nx + ny * ny) ** 0.5; nx, ny = nx / ln, ny / ln
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        if not _inside(pts, mx + nx * 1e-3, my + ny * 1e-3):
            nx, ny = -nx, -ny
        assert abs(x1 - x2) < 1e-9 or abs(y1 - y2) < 1e-9, 'rectilinear outlines only'
        lines.append(('x', x1 + nx * off) if abs(x1 - x2) < 1e-9 else ('y', y1 + ny * off))
    out = []
    for i in range(n):
        p, q = lines[i - 1], lines[i]
        assert p[0] != q[0], 'consecutive edges must be perpendicular'
        out.append((p[1], q[1]) if p[0] == 'x' else (q[1], p[1]))
    return out



# every key on exactly one side; split edge exactly on its cell boundary (half-pitch line)
left_keys, right_keys = [], []
for x, y, w, lab in K:
    s = SPLIT[y]
    assert x + w <= s + 1e-9 or x >= s - 1e-9, ('key crosses split', lab, x, w, s)
    (left_keys if x + w <= s + 1e-9 else right_keys).append((x, y, w, lab))
for y in ROWS:
    s = SPLIT[y]
    ends = [x + w for x, yy, w, _ in K if yy == y]
    starts = [x for x, yy, w, _ in K if yy == y]
    if True:
        assert any(abs(e - s) < 1e-9 for e in ends) and any(abs(b - s) < 1e-9 for b in starts), ('split not on a key boundary', y)

# core bar placement (bar coordinates from core-bar.kicad_pcb; top-left corner at (bx, 0))
# right bar (inside edge = its left end); the left bar is its mirror image (the radio module itself only moves)
BAR_PARTS = [('J102 link', 8.0, 4.0, 9.0, 7.5), ('J101 USB-C', 24.0, 4.0, 9.0, 7.5), ('ESP32-S3', 41.5, 10.25, 15.4, 20.5),
             ('SW101', 86.3, 1.6, 9.0, 3.5), ('', 75.2, 1.0, 1.7, 1.2), ('LEDs', 79.0, 1.0, 1.7, 1.2),
             ('BAT', 88.5, 12.5, 5.0, 2.0)]


def bar_parts(side):
    return BAR_PARTS if side == 'right' else [(l, BAR_W - x, y, w, h) for l, x, y, w, h in BAR_PARTS]
X_SPLIT_TOP = M + SPLIT[0] * U   # the split edge through the bar strip
EDGE = 3.0                        # bar / battery to board edge or split edge
# core bars on the inside edges (next to the split), batteries on the outside edges, same size on both halves
BARS = {'left': X_SPLIT_TOP - EDGE - BAR_W, 'right': X_SPLIT_TOP + EDGE}
BAT_GAP = 2.0                     # battery to bar outline (top side; keeps clear of the USB-C shell pegs)
_L = min(BARS['left'] - BAT_GAP - EDGE, (W - EDGE) - (BARS['right'] + BAR_W + BAT_GAP))
STRIP_HOLE = 5.0                  # room for an M2.5 mounting hole at the outer end of the top strip (beside the battery)
HOLE_STRIP_X = {'left': 4.0, 'right': W - 4.0}    # its centre (y = strip middle, 11 mm)
BATT = {'left': (EDGE + STRIP_HOLE, EDGE + _L), 'right': (W - EDGE - _L, W - EDGE - STRIP_HOLE)}
# review 20 (the user's suggestion) raised the top edge TOP_EXT = 1 mm over the battery for a 22.5 mm zone.
# Review 21 (6.6 mm case): the cell drops through a POCKET in the PCB onto the bottom plate, so the edge is straight
# again and the battery zone becomes an open notch in the top edge, POCKET_D deep (a <= 20.5 mm cell, 0.5 mm each
# side; the case wall closes the open side), r 1 inner corners.  STEP_X is kept for the review-20 history only.
TOP_EXT = 0.0
POCKET_D = 21.5
POCKET_R = 1.0
STEP_X = {'left': BARS['left'] - 1.0, 'right': BARS['right'] + BAR_W + 1.0}
LEFT = [(0, 0), (BATT['left'][0], 0), (BATT['left'][0], POCKET_D), (BATT['left'][1], POCKET_D), (BATT['left'][1], 0)] \
    + SP + [(0, H)]
RIGHT = SP + [(W, H), (W, 0), (BATT['right'][1], 0), (BATT['right'][1], POCKET_D), (BATT['right'][0], POCKET_D),
              (BATT['right'][0], 0)]
LEFT_PCB = inset_split(LEFT)
RIGHT_PCB = inset_split(RIGHT)
# review 22: the PCB / case outline (flush), drawn without the USB-C mouths; the battery pocket was internal (review 25:
# open to the top edge again, the case holds the cell)
LEFT_FLUSH = inset_split([(0, 0)] + SP + [(0, H)], 0.0, FLUSH_OUT)
RIGHT_FLUSH = inset_split(SP + [(W, H), (W, 0)], 0.0, FLUSH_OUT)
# review 9 (the user's request): two more M2.5 holes in each top strip - one between the USB-C receptacles at the
# split end (the bar's GND-via field) and one between the battery pads J103 and the battery.  Bar mm (bar x from the
# bar's left end, y from the top edge); the bar masters carry round keep-outs there (tkl/eco_bat_holes.py).  The
# right bar ends 21 mm short of its battery, so that hole sits in the strip beyond the bar (layout mm, HOLES_STRIP),
# 5.2 mm from the battery zone.  Review 10: the left one moved 1 mm outboard (bar x 2.2), 1.8 mm from J103's BAT_RAW
# pad to the screw head.
# Review 21: the hole between the USB-C receptacles (left (76.0, 4.5), right (16.3, 4.5)) is gone: the mid-mount
# receptacles' shell legs sit at +-5.62 mm and a screw head there would land on both ports' leg joints.
HOLES_BAR = {'left': [(2.2, 12.5)], 'right': []}    # (x, y[, keep-out r])
HOLES_STRIP = {'left': [], 'right': [(BATT['right'][0] - 5.2, 12.5)]}    # 5.2 mm from the battery zone
BATT_T = 4.0      # cell thickness budget (mm) for the ultra-low-profile case
# review 20: the zone was y 1..21 (20 mm) with a <= 19.5 mm cell, which ruled out the common 20 mm-wide pouch family
# (specified up to 20.5 mm wide).  With the top edge 1 mm higher over the battery (TOP_EXT) the zone is y -0.5..22.0:
# 0.5 mm from the new edge (the case wall is outside it) to 0.5 mm short of the first key cell at 22.5 (keycap edges
# at 23.0, the right Bksp stabiliser cut-outs at 22.98).
BATT_Y = (0.0, POCKET_D)          # review 21: the pocket (was the 22.5 mm zone y -0.5..22.0)
BATT_W_MAX = 20.5      # cell width to order, max (nominal 20 mm)
MAH_PER_CM3 = 95  # rough LiPo pouch energy density (250 mAh 502030 ~ 83, 1000 mAh 503450 ~ 118)
# battery on the TOP (switch) side, in the bar strip at the outer end (46 / 64 mm from the modules), 2 mm from the bar,
# with a mounting hole beyond it at the board's outer top corner.  Ultra-low-profile: cell <= ~4 mm thick.
# (x0, x1) absolute mm; y 1..21 (the zone is 20 mm: order a cell <= 19.5 mm wide, length incl. its protection board)

def svg(out):
    gap_x = 28.0   # exploded view separation
    oy2 = H + 40   # exploded view y offset
    total_h = oy2 + H + 30
    total_w = W + gap_x + 20
    s = []
    a = s.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-10 -16 {total_w:.1f} {total_h:.1f}" width="{total_w*4:.0f}" height="{total_h*4:.0f}" font-family="Helvetica,Arial,sans-serif">')
    a('<style>.k{fill:#fbfbf7;stroke:#7a8579;stroke-width:.35}.t{font-size:3.2px;fill:#2b332d;text-anchor:middle}.ts{font-size:2.4px;fill:#2b332d;text-anchor:middle}'
      '.L{fill:#d9e8dd;stroke:#173426;stroke-width:.5}.R{fill:#dfe3ef;stroke:#1f2e55;stroke-width:.5}.sp{fill:none;stroke:#c0392b;stroke-width:.5}.wall{fill:#8e9690;stroke:none}'
      '.bar{fill:#173426;opacity:.88}.bp{fill:#d9a62a}.bt{font-size:2.6px;fill:#fff;text-anchor:middle}.bat{fill:#f6d55c;fill-opacity:.55;stroke:#a07c00;stroke-dasharray:1.5 1;stroke-width:.4}'
      '.d{stroke:#555;stroke-width:.25;fill:none}.dt{font-size:3.4px;fill:#333;text-anchor:middle}.h{font-size:5px;font-weight:bold;fill:#222}</style>')

    def poly(pts, cls, dx=0, dy=0):
        a(f'<polygon class="{cls}" points="' + ' '.join(f'{x+dx:.3f},{y+dy:.3f}' for x, y in pts) + '"/>')

    def keys(lst, dx, dy):
        for x, y, w, lab in lst:
            kx, ky = X(x) + dx, Yk(y) + dy
            a(f'<rect class="k" x="{kx+0.6:.2f}" y="{ky+0.6:.2f}" width="{w*U-1.2:.2f}" height="{U-1.2:.2f}" rx="1.6"/>')
            cls = 't' if len(lab) <= 4 else 'ts'
            a(f'<text class="{cls}" x="{kx+w*U/2:.2f}" y="{ky+U/2+1.1:.2f}">{lab}</text>')

    def batt(side, dx, dy):
        x0, x1 = BATT[side]
        L = x1 - x0
        mah = (BATT_T / 10) * 2.0 * (L / 10) * MAH_PER_CM3   # cm^3 x mAh/cm^3
        a(f'<rect class="bat" x="{x0+dx:.2f}" y="{BATT_Y[0]+dy:.2f}" width="{L:.1f}" height="{BATT_Y[1]-BATT_Y[0]:.1f}" rx="1.2"/>')
        a(f'<text class="bt" x="{x0+L/2+dx:.2f}" y="{9.6+dy:.2f}" style="fill:#5a4500;font-size:3px">battery pocket</text>')
        # review 17: the volume estimate (~700 mAh) overstated what is stocked; the README's order spec is a <= 19.5 x 89 x
        # 4 mm cell, about 300-400 mAh (4 mm x 18 mm pouches of 65-80 mm)
        a(f'<text class="bt" x="{x0+L/2+dx:.2f}" y="{13.4+dy:.2f}" style="fill:#5a4500">{L:.1f} × {BATT_Y[1]-BATT_Y[0]:.1f} mm pocket: cell ≤ {BATT_W_MAX:g} × {L-2:.0f} × {BATT_T:.0f} mm (20 mm nominal)</text>')

    def bar(bx, dx, dy, side):
        a(f'<rect class="bar" x="{bx+dx:.2f}" y="{dy:.2f}" width="{BAR_W}" height="{BAR_H}" rx="0.6"/>')
        for lab, cx, cy, w, h in bar_parts(side):
            a(f'<rect class="bp" x="{bx+cx-w/2+dx:.2f}" y="{cy-h/2+dy:.2f}" width="{w}" height="{h}" rx="0.4"/>')
            ty = cy + h / 2 + 3.0 if cy < 8 else cy + 1
            a(f'<text class="bt" x="{bx+cx+dx:.2f}" y="{ty+dy:.2f}">{lab}</text>')

    # ---- joined
    JW, JH = W + 2 * FLUSH_OUT, H + 2 * FLUSH_OUT
    a(f'<text class="h" x="0" y="-8">Joined: one 80%-class ANSI board (F keys in a left block), {JW:.1f} × {JH:.1f} mm (cased halves flush, 19.05 mm grid unbroken)</text>')
    poly(LEFT_FLUSH, 'L'); poly(RIGHT_FLUSH, 'R')
    bar(BARS['left'], 0, 0, 'left'); bar(BARS['right'], 0, 0, 'right'); batt('left', 0, 0); batt('right', 0, 0)
    keys(left_keys, 0, 0); keys(right_keys, 0, 0)
    a('<polyline class="sp" points="' + ' '.join(f'{x:.3f},{y:.3f}' for x, y in SP) + '"/>')
    a(f'<line class="d" x1="{-FLUSH_OUT}" y1="{H+6}" x2="{W+FLUSH_OUT}" y2="{H+6}"/><text class="dt" x="{W/2}" y="{H+11}">{JW:.1f} mm</text>')
    a(f'<line class="d" x1="{W+6}" y1="{-FLUSH_OUT}" x2="{W+6}" y2="{H+FLUSH_OUT}"/><text class="dt" transform="translate({W+9},{H/2}) rotate(90)">{JH:.1f} mm</text>')

    # ---- exploded
    dyy = oy2
    lw = max(x for x, y in LEFT_FLUSH) - min(x for x, y in LEFT_FLUSH)
    rw = max(x for x, y in RIGHT_FLUSH) - min(x for x, y in RIGHT_FLUSH)
    a(f'<text class="h" x="0" y="{dyy-8}">Split: left {lw:.1f} × {JH:.1f} mm ({len(left_keys)} keys), right {rw:.1f} × {JH:.1f} mm ({len(right_keys)} keys)</text>')
    poly(LEFT_FLUSH, 'L', 0, dyy); poly(RIGHT_FLUSH, 'R', gap_x, dyy)
    bar(BARS['left'], 0, dyy, 'left'); bar(BARS['right'], gap_x, dyy, 'right'); batt('left', 0, dyy); batt('right', gap_x, dyy)
    keys(left_keys, 0, dyy); keys(right_keys, gap_x, dyy)
    a('<polyline class="sp" points="' + ' '.join(f'{x:.3f},{y+dyy:.3f}' for x, y in SP) + '"/>')
    a('<polyline class="sp" points="' + ' '.join(f'{x+gap_x:.3f},{y+dyy:.3f}' for x, y in SP) + '"/>')
    # split x per row (from the left edge)
    for y in ROWS:
        yy = Yk(y) + U / 2 + dyy
        xs = X(SPLIT[y])
        a(f'<text class="dt" x="{xs+gap_x/2:.2f}" y="{yy+1:.2f}" style="fill:#c0392b;font-size:2.8px">{xs:.2f}</text>')
    a(f'<text class="dt" x="{W/2}" y="{dyy+H+12}">Red: the half-pitch line (key-cell boundaries; numbers = mm from the left key edge) = the PCB split edge, flush with every case layer; the outer edges sit {FLUSH_OUT:g} mm beyond the key area. Yellow: the battery, in a pocket in the PCB, under the top plate.</text>')
    a(f'<text class="dt" x="{W/2}" y="{dyy+H+17}">Core bars on the inside edges, next to the join; batteries on the outside edges, the same size on both halves. From the join outwards on each bar: J102 link port, J101 USB-C, the ESP32-S3-MINI-1 module, status LEDs, power switch.</text>')
    a('</svg>')
    open(out, 'w').write('\n'.join(s))
    return lw, rw

if __name__ == '__main__':
    lw, rw = svg(sys.argv[1])
    print('board %.2f x %.2f mm; left %.2f (%d keys), right %.2f (%d keys); split polyline %s' % (
        W, H, lw, len(left_keys), rw, len(right_keys), [(round(x, 3), round(y, 3)) for x, y in SP]))
