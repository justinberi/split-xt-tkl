"""Keycap set for the split TKL: both halves, every cap with its legend and width, coloured by size, and a count
table per size (what to order).  The Choc v2 (PG1353) has an MX-compatible cross stem on the 19.05 mm grid, so
low-profile MX-stem caps fit; caps of 2u and wider need plate-mount stabilisers (cut-outs on the PCB).

python3 tools/tkl/keycaps_svg.py OUT.svg"""
import os, sys, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import layout_tkl_split as LY

U = LY.U
COL = {1.0: '#fbfbf7', 1.25: '#e3efe6', 1.5: '#dfe9f5', 1.75: '#f6ead6', 2.0: '#f3dede', 2.25: '#e9dff3',
       2.5: '#f7e3c4', 2.75: '#d9ecec', 3.5: '#f9d9e6'}
GAP = 24.0          # drawn gap between the halves (mm)


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace("'", '&#39;')


def main(out):
    keys = []
    for x, r, w, lab in LY.K:
        side = 'left' if x + w <= LY.SPLIT[r] + 1e-9 else 'right'
        keys.append((side, x, r, w, lab))
    W = LY.WIDTH_U * U + GAP + 8
    H = 5 * U + 82
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -14 %.1f %.1f" width="100%%" font-family="Helvetica,Arial,sans-serif">' % (W, H),
         '<style>.c{stroke:#5d6a60;stroke-width:.35}.t{font-size:3.4px;fill:#1f2622;text-anchor:middle}'
         '.s{font-size:2.3px;fill:#5d6a60;text-anchor:middle}.h{font-size:5px;font-weight:bold;fill:#1f2622}'
         '.th{font-size:3.6px;font-weight:bold;fill:#1f2622}.td{font-size:3.6px;fill:#1f2622}</style>',
         '<text class="h" x="0" y="-6">Keycaps: %d caps (left %d, right %d); MX-compatible stem (Choc v2), 19.05 mm grid</text>'
         % (len(keys), sum(1 for k in keys if k[0] == 'left'), sum(1 for k in keys if k[0] == 'right'))]
    for side, x, r, w, lab in keys:
        dx = GAP if side == 'right' else 0.0
        X, Y = x * U + dx, r * U
        o.append('<rect class="c" x="%.2f" y="%.2f" width="%.2f" height="%.2f" rx="1.6" fill="%s"/>'
                 % (X + 0.6, Y + 0.6, w * U - 1.2, U - 1.2, COL.get(w, '#ffffff')))
        o.append('<text class="t" x="%.2f" y="%.2f">%s</text>' % (X + w * U / 2, Y + U / 2 + 0.6, esc(lab)))
        if w != 1.0:
            o.append('<text class="s" x="%.2f" y="%.2f">%gu%s</text>' % (X + w * U / 2, Y + U - 2.6, w, ' + stab' if w >= 2 else ''))
    # count table
    cnt = collections.Counter(w for _, _, _, w, _ in keys)
    side_cnt = collections.Counter((s, w) for s, _, _, w, _ in keys)
    ty = 5 * U + 14
    o.append('<text class="th" x="0" y="%.1f">Size</text><text class="th" x="26" y="%.1f">Left</text>'
             '<text class="th" x="46" y="%.1f">Right</text><text class="th" x="68" y="%.1f">Total</text>'
             '<text class="th" x="92" y="%.1f">Caps</text>' % (ty, ty, ty, ty, ty))
    for i, w in enumerate(sorted(cnt)):
        y = ty + 7 + i * 6.2
        labs = sorted({esc(l) for _, _, _, ww, l in keys if ww == w})
        lst = ', '.join(labs) if w != 1.0 else 'letters, numbers, F1-F12, Esc, M1, M2, nav and arrow keys'
        o.append('<rect x="-1" y="%.1f" width="5" height="4.4" rx=".8" fill="%s" stroke="#5d6a60" stroke-width=".3"/>' % (y - 3.6, COL.get(w, '#fff')))
        o.append('<text class="td" x="6" y="%.1f">%gu%s</text>' % (y, w, ' (stab)' if w >= 2 else ''))
        o.append('<text class="td" x="26" y="%.1f">%d</text><text class="td" x="46" y="%.1f">%d</text>'
                 '<text class="td" x="68" y="%.1f">%d</text><text class="td" x="92" y="%.1f">%s</text>'
                 % (y, side_cnt[('left', w)], y, side_cnt[('right', w)], y, cnt[w], y, lst))
    y = ty + 7 + len(cnt) * 6.2 + 4
    o.append('<text class="td" x="0" y="%.1f">Spacebars: 3.5u left (no low-profile set has one: 3D-print it, 2u-spaced stabiliser stems at +/-12 mm),'
             ' 2.75u right (a right-Shift cap). An LPF Shine 110 set covers the rest except one more 2.75u. Use a uniform (flat) low-profile set.</text>' % y)
    o.append('</svg>')
    open(out, 'w').write('\n'.join(o) + '\n')
    print('keycaps: %d caps -> %s' % (len(keys), out), dict(sorted(cnt.items())))


if __name__ == '__main__':
    main(sys.argv[1])
