"""Review 22: the 6-layer FR4 "layer cake" case (the user's design).  Computes the three plate designs per half
in the case frame (layout mm, X right, Y up; Z from the PCB's top face):

  layer           Z (mm)        design
  top plate       1.0 .. 2.2    A  1.2 mm: switch + stabiliser cut-outs, countersunk M2.5 at the 6 holes, covers the strip
  spacer          0 .. 1.0      B  1.0 mm  \
  PCB            -1.6 .. 0                  |  one spacer design used three times: a web that clears every part on
  spacer         -2.6 .. -1.6   B  1.0 mm   |  both sides of the PCB, the battery, the nuts and the edge openings
  spacer         -3.6 .. -2.6   B  1.0 mm  /
  bottom plate   -4.6 .. -3.6   C  1.0 mm: E73 / reset windows, USB notches, SMT-nut pads on top (no holes)

A 3D-printed band (Hardware/case/gen_case.py) wraps the outer edges: a lip at PCB level (inner face 0.3 mm from the
PCB) under the plates' last 1.0 mm, a wall 0.2 mm outside them.  On the split edge the plates end on the half-pitch
line (no band), so the cased halves still butt together on the 19.05 mm grid.

Usage (any python with shapely + Pillow, e.g. .work/venv-geo):
    python plates.py GEO.json BOARD_FACTS.json OUT.json [PREVIEW_DIR]
GEO.json from extract.py (KiCad), BOARD_FACTS.json = Hardware/case/board_facts.json."""
import sys, os, json, math
from shapely.geometry import Polygon, MultiPolygon, Point, box
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'Hardware', 'case'))
from case_geom import offset, outer_corners

GEO, FACTS, OUT = sys.argv[1:4]
PREV = sys.argv[4] if len(sys.argv) > 4 else None
PLATE_OUT, PLATE_SPLIT = 1.3, 1.0     # plate edge beyond the PCB edge: outer edges (under the band) / split (half-pitch line)
CORNER_R = 2.0                        # plates' outer convex corners (the band's channel follows at +0.2)
SW_CUT = 14.0                         # top plate switch cut-out (PG1353 housing 13.95 +/- 0.05)
SW_KEEP = 14.6                        # spacer keep-out around a switch housing (13.95 + 0.3 each side)
STAB_KEEP = 1.0                       # spacer keep-out around the stabiliser cut-outs and the wire between them
PART_M = 0.3                          # spacer keep-out around bottom-side parts (courtyard, else pad hull)
HOLE_D, CSK_D = 2.9, 5.0              # top plate: M2.5 clearance, countersink (ISO 10642, 90 deg)
NUT_HOLE = 6.0                        # spacer hole around the nut (SMTSO2520: 5.56)
NUT_PAD = 5.8                         # bottom plate copper pad under the nut
MIN_WEB = 1.2                         # spacer webs narrower than this are removed (routing: 1.0 mm bit, JLC)
MIN_WEB_STRIP = 1.2                   # in the bar / battery strip (y > STRIP_Y), where the parts are dense
STRIP_Y = -22.5                       # the strip's lower edge (the top row's switch cut-outs start 2.5 mm below)
MIN_PIECE = 40.0                      # spacer pieces smaller than this (mm^2) are dropped
USB_W, PWR_W, LED_W = 12.8, 4.9, 2.6  # edge notches (band openings 12.4 / 4.5 / 2.2 + 0.2 mm each side)
WIN_M, ANT_MARGIN = 0.5, 2.0          # bottom plate windows (as gen_case.py)

G = json.load(open(GEO)); F = json.load(open(FACTS))


def P(d):
    """extract.py polygon dict -> shapely"""
    return Polygon(d['outer'], d['holes']).buffer(0)


def round_corners(poly, corners, r):
    """convex corners: cut the corner square, add back the quarter disc centred r inside the corner"""
    for c in corners:
        x, y = c
        best = None
        for sx in (-1, 1):
            for sy in (-1, 1):
                if poly.contains(Point(x + sx * 0.5 * r, y + sy * 0.5 * r)) and not poly.contains(Point(x - sx * 0.1, y + sy * 0.1)) \
                        and not poly.contains(Point(x + sx * 0.1, y - sy * 0.1)):
                    best = (sx, sy)
        if best is None:
            continue
        sx, sy = best
        sq = box(min(x, x + sx * r), min(y, y + sy * r), max(x, x + sx * r), max(y, y + sy * r))
        disc = Point(x + sx * r, y + sy * r).buffer(r, 16)
        poly = poly.difference(sq.difference(disc))
    return poly


def polys(g):
    if g.is_empty:
        return []
    return list(g.geoms) if isinstance(g, MultiPolygon) else [g]


def eco_rects(fp):
    """Eco2.User line endpoints -> bounding boxes, split into clusters left / right of the footprint centre"""
    pts = [tuple(e['start']) for e in fp['eco2']] + [tuple(e['end']) for e in fp['eco2']]
    if fp['lib'].startswith('STAB'):
        groups = [[p for p in pts if p[0] < fp['pos'][0]], [p for p in pts if p[0] >= fp['pos'][0]]]
        # the footprint may be rotated: then split by y
        if not groups[0] or not groups[1]:
            groups = [[p for p in pts if p[1] < fp['pos'][1]], [p for p in pts if p[1] >= fp['pos'][1]]]
    else:
        groups = [pts]
    out = []
    for g in groups:
        xs = [p[0] for p in g]; ys = [p[1] for p in g]
        out.append(box(min(xs), min(ys), max(xs), max(ys)))
    return out


res = {}
for side in ('left', 'right'):
    f = F[side]; g = G[side]
    pcb = [tuple(p) for p in f['outline']]
    outl = offset(pcb, PLATE_OUT, PLATE_SPLIT)
    plate = round_corners(Polygon(outl), outer_corners(pcb, outl), CORNER_R)
    holes = f['holes']
    fps = g['fps']
    ytop = max(p[1] for p in outl)                       # plate top edge (y = 1.3)
    notch = lambda x, w: box(x - w / 2, -0.01, x + w / 2, ytop + 1)
    usb = unary_union([notch(x, USB_W) for x in f['usb']])
    sideops = unary_union([notch(f['power'], PWR_W)] + [notch(x, LED_W) for x in f['leds']])

    # ---- A: top plate
    sw = [r for fp in fps if fp['lib'].startswith('KEY_Choc') for r in eco_rects(fp)]
    stabs = [r for fp in fps if fp['lib'].startswith('STAB') for r in eco_rects(fp)]
    for r in sw:
        x0, y0, x1, y1 = r.bounds
        assert abs((x1 - x0) - SW_CUT) < 0.02 and abs((y1 - y0) - SW_CUT) < 0.02, ('switch cut-out', side, r.bounds)
    top = plate.difference(usb).difference(unary_union(sw + stabs))   # screw holes: drilled, countersunk (build.py)

    # ---- B: spacer
    keep = [r.buffer((SW_KEEP - SW_CUT) / 2, join_style=2) for r in sw]
    for fp in fps:
        if fp['lib'].startswith('STAB'):
            rr = eco_rects(fp)
            keep.append(unary_union(rr).envelope.buffer(STAB_KEEP, join_style=2))     # both housings + the wire between
    for fp in fps:
        if fp['side'] != 'B':
            continue
        shapes = [P(d) for d in fp['crt'].get('B', [])]
        pads = [P(d) for pd in fp['pads'] for d in pd['poly']]
        if pads:
            shapes.append(unary_union(pads).convex_hull)
        if shapes:
            keep.append(unary_union(shapes).buffer(PART_M, join_style=2))
    for z in g['zones']:
        if z['name'] == 'ANTENNA':
            pass                                          # FR4 (no copper) may sit near the antenna, as the old printed cover did
    px0, px1, py0, py1 = f['pocket']
    keep.append(box(px0, py0, px1, ytop + 1))             # battery: through all spacers, open to the band
    keep += [Point(x, y).buffer(NUT_HOLE / 2, 8) for x, y in holes.values()]
    sp = plate.difference(usb).difference(sideops).difference(unary_union(keep))
    opn = lambda geo, w: geo.buffer(-w / 2, 4, join_style=1).buffer(w / 2, 4, join_style=1)
    strip = box(-100, STRIP_Y, 600, 100)
    sp = unary_union([opn(sp.difference(strip), MIN_WEB), opn(sp.intersection(strip), MIN_WEB_STRIP)])
    sp = opn(sp, MIN_WEB)                                # also at the seam between the two regions
    pieces = sorted(polys(sp), key=lambda p: -p.area)
    dropped = [round(p.area, 1) for p in pieces[1:]]    # one piece only: loose islands can't be held in a routed panel
    drop_geo = pieces[1:]
    pieces = pieces[:1]
    spacer = unary_union(pieces).simplify(0.005, preserve_topology=True)   # drop collinear points (Edge.Cuts size)

    # ---- C: bottom plate
    e = f['e73']
    wx0, wx1 = min(e[0] - WIN_M, f['antenna_x'][0] - ANT_MARGIN), max(e[1] + WIN_M, f['antenna_x'][1] + ANT_MARGIN)
    wy0 = e[2] - WIN_M
    rb = f['reset_body']
    bot = plate.difference(usb).difference(box(wx0, wy0, wx1, ytop + 1)).difference(
        box(rb[0] - WIN_M, rb[2] - WIN_M, rb[1] + WIN_M, rb[3] + WIN_M))

    def dump(geom):
        return [{'outer': [list(map(lambda v: round(v, 4), c)) for c in p.exterior.coords],
                 'holes': [[list(map(lambda v: round(v, 4), c)) for c in h.coords] for h in p.interiors]} for p in polys(geom)]
    res[side] = {
        'top_plate': dump(top), 'spacer': dump(spacer), 'bottom_plate': dump(bot),
        'holes': {h: [x, y] for h, (x, y) in holes.items()},
        'screw': {'clearance': HOLE_D, 'countersink': CSK_D, 'angle': 90}, 'nut_pad': NUT_PAD,
        'e73_window': [wx0, wx1, wy0], 'dropped': dump(unary_union(drop_geo)) if drop_geo else [], 'stats': {
            'top_area': round(top.area, 1), 'spacer_area': round(spacer.area, 1), 'spacer_pieces': [round(p.area, 1) for p in pieces],
            'spacer_dropped': dropped, 'bottom_area': round(bot.area, 1), 'plate_bbox': [round(v, 3) for v in plate.bounds]}}
    res[side]['_geo'] = {'top_plate': top, 'spacer': spacer, 'bottom_plate': bot, 'plate': plate}
    # JLC order-number box ("JLCJLCJLCJLC", ~12 x 1.2 mm) on a hidden face: the first spot (bottom-left first) where a
    # 14 x 2.4 mm box lies inside the layer, clear of the holes
    lab = {}
    hz = unary_union([Point(x, y).buffer(4.0) for x, y in holes.values()])
    for nm, gm in (('top_plate', top), ('spacer', spacer), ('bottom_plate', bot)):
        x0, y0, x1, y1 = gm.bounds
        for yy in [y0 + 0.5 + 0.25 * k for k in range(int((y1 - y0) * 4))]:
            hit = next((xx for xx in [x0 + 0.5 + 0.25 * k for k in range(int((x1 - x0) * 4))]
                        if gm.contains(box(xx, yy, xx + 14, yy + 2.4)) and not hz.intersects(box(xx, yy, xx + 14, yy + 2.4))), None)
            if hit is not None:
                lab[nm] = [round(hit + 7, 3), round(yy + 1.2, 3)]
                break
    res[side]['label'] = lab
    print(side, json.dumps(res[side]['stats']))

# ---- panels: per layer one JLC design, the right half turned 180 deg under the left one (bottom edges facing across
# a GAP mm routed slot), joined by TAB_W mm breakaway tabs where both edges are solid, mouse bites inset HOLE_IN
GAP, TAB_W, NTABS = 2.0, 5.0, 6
HOLE_D_MB, HOLE_PITCH, HOLE_IN = 0.5, 0.8, 0.15
pl, pr = res['left']['_geo']['plate'], res['right']['_geo']['plate']
yb = pl.bounds[1]; assert abs(pr.bounds[1] - yb) < 1e-6
cxl, cxr = (pl.bounds[0] + pl.bounds[2]) / 2, (pr.bounds[0] + pr.bounds[2]) / 2
rx = lambda gm: affinity.translate(affinity.rotate(gm, 180, origin=(cxr, yb)), cxl - cxr, -GAP)
rpt = lambda x, y: (2 * cxr - x + cxl - cxr, 2 * yb - y - GAP)
panels = {}
for layer in ('top_plate', 'spacer', 'bottom_plate'):
    L = res['left']['_geo'][layer]; R = rx(res['right']['_geo'][layer])
    x0 = max(L.bounds[0], R.bounds[0]) + 6; x1 = min(L.bounds[2], R.bounds[2]) - 6
    ok = [x / 2 for x in range(int(x0 * 2), int(x1 * 2)) if
          L.buffer(1e-6).contains(box(x / 2 - TAB_W / 2 - 1.0, yb + 0.05, x / 2 + TAB_W / 2 + 1.0, yb + 1.2)) and
          R.buffer(1e-6).contains(box(x / 2 - TAB_W / 2 - 1.0, yb - GAP - 1.2, x / 2 + TAB_W / 2 + 1.0, yb - GAP - 0.05))]
    tabs = []
    for i in range(NTABS):
        want = x0 + (x1 - x0) * (i + 0.5) / NTABS
        c = min((x for x in ok if all(abs(x - t) > TAB_W + 4 for t in tabs)), key=lambda x: abs(x - want), default=None)
        if c is not None:
            tabs.append(c)
    tabs.sort()
    assert len(tabs) >= 4, (layer, tabs)
    geom = unary_union([L, R] + [box(t - TAB_W / 2, yb - GAP - 0.05, t + TAB_W / 2, yb + 0.05) for t in tabs])
    assert isinstance(geom, Polygon), (layer, 'panel not in one piece')
    n = int((TAB_W - 1.0) / HOLE_PITCH) + 1; w = (n - 1) * HOLE_PITCH
    bites = [[t - w / 2 + k * HOLE_PITCH, yy] for t in tabs for k in range(n) for yy in (yb + HOLE_IN, yb - GAP - HOLE_IN)]
    panels[layer] = {'geom': dump(geom), 'tabs': tabs, 'mousebites': bites, 'bbox': [round(v, 3) for v in geom.bounds]}
    print('panel', layer, 'tabs', tabs, 'size %.1f x %.1f' % (geom.bounds[2] - geom.bounds[0], geom.bounds[3] - geom.bounds[1]))
for side in res:
    del res[side]['_geo']
res['panel'] = {'layers': panels, 'right_xform': {'cxl': cxl, 'cxr': cxr, 'yb': yb, 'gap': GAP},
                'holes_right': {h: list(rpt(*xy)) for h, xy in res['right']['holes'].items()}, 'mb_drill': HOLE_D_MB}
json.dump(res, open(OUT, 'w'))

if PREV:
    from PIL import Image, ImageDraw
    os.makedirs(PREV, exist_ok=True)
    S = 5.0                                              # px per mm
    SIDES = ('left', 'right')
    xs = [c[0] for s in SIDES for c in res[s]['top_plate'][0]['outer']]; ys = [c[1] for s in SIDES for c in res[s]['top_plate'][0]['outer']]
    X0, X1, Y0, Y1 = min(xs) - 3, max(xs) + 3, min(ys) - 3, max(ys) + 3
    for layer in ('top_plate', 'spacer', 'bottom_plate'):
        im = Image.new('RGB', (int((X1 - X0) * S), int((Y1 - Y0) * S)), 'white'); dr = ImageDraw.Draw(im)
        T = lambda c: ((c[0] - X0) * S, (Y1 - c[1]) * S)
        for s in SIDES:
            # the PCB outline for reference
            dr.line([T(c) for c in F[s]['outline']] + [T(F[s]['outline'][0])], fill=(200, 60, 60), width=1)
            for p in res[s][layer]:
                dr.polygon([T(c) for c in p['outer']], fill=(60, 120, 60))
                for h in p['holes']:
                    dr.polygon([T(c) for c in h], fill='white')
            if layer == 'spacer':
                for p in res[s]['dropped']:
                    dr.polygon([T(c) for c in p['outer']], fill=(220, 40, 40))
            for x, y in res[s]['holes'].values():
                dr.ellipse([T((x - 0.6, y + 0.6)), T((x + 0.6, y - 0.6))], fill='red')
        im.save(os.path.join(PREV, layer + '.png'))
    # panels
    for layer, pn in res['panel']['layers'].items():
        X0, Y0, X1, Y1 = pn['bbox']; X0 -= 3; Y0 -= 3; X1 += 3; Y1 += 3; S2 = 3.0
        im = Image.new('RGB', (int((X1 - X0) * S2), int((Y1 - Y0) * S2)), 'white'); dr = ImageDraw.Draw(im)
        T = lambda c: ((c[0] - X0) * S2, (Y1 - c[1]) * S2)
        for p in pn['geom']:
            dr.polygon([T(c) for c in p['outer']], fill=(60, 120, 60))
            for h in p['holes']:
                dr.polygon([T(c) for c in h], fill='white')
        for x, y in pn['mousebites']:
            dr.ellipse([T((x - 0.25, y + 0.25)), T((x + 0.25, y - 0.25))], fill='red')
        im.save(os.path.join(PREV, 'panel_' + layer + '.png'))
