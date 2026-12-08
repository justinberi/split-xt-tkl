"""Review 22: the 6-layer FR4 "layer cake" case (the user's design).  Computes the three plate designs per half
in the case frame (layout mm, X right, Y up; Z from the PCB's top face):

  layer           Z (mm)        design
  top plate       1.0 .. 2.2    A  1.2 mm: switch + stabiliser cut-outs, countersunk M2.5 at the 6 holes, covers the strip
  spacer          0 .. 1.0      B  1.0 mm  \
  PCB            -1.6 .. 0                  |  one spacer design used four times: a web that clears every part on
  spacer         -2.8 .. -1.6   B  1.2 mm   |  both sides of the PCB, the battery, the nuts and the edge openings
  spacer         -4.0 .. -2.8   B  1.2 mm   |  (the same Gerbers, two ordered at 1.2 mm: 3.4 mm clear the E73,
  spacer         -5.0 .. -4.0   B  1.0 mm  /    3.0 +- 0.1 mm per Ebyte's drawing; review 22 round 3, 8.2 mm overall)
  bottom plate   -6.0 .. -5.0   C  1.0 mm: solid (antenna under FR4 only), reset pin hole, USB notches, SMT-nut pads

No printed band (the user's choice): the layers themselves close the sides.  Every layer ends 1.3 mm beyond the review-21
PCB outline (board_facts.json) and on the half-pitch line on the split edge, and the PCB itself has the same outline
(`pcb_outline`, eco_flush_edge.py), so the cased halves still
butt together on the 19.05 mm grid.  The spacers keep a RIM_W rim all round; the only side openings are the USB-C
ports (all layers), the power switch lever and the two status LEDs (spacers).

Usage (any python with shapely + Pillow, e.g. .work/venv-geo):
    python plates.py GEO.json BOARD_FACTS.json OUT.json [PREVIEW_DIR]
GEO.json from extract.py (KiCad), BOARD_FACTS.json = Hardware/case/board_facts.json."""
import sys, os, json, math
from shapely.geometry import Polygon, MultiPolygon, MultiPoint, Point, LineString, box
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'Hardware', 'case'))
from case_geom import offset, outer_corners, is_split

GEO, FACTS, OUT = sys.argv[1:4]
PREV = sys.argv[4] if len(sys.argv) > 4 else None
PLATE_OUT, PLATE_SPLIT = 1.3, 1.0     # plate edge beyond the review-21 PCB edge: outer edges / split (half-pitch line)
# board_facts.json's `outline` is that review-21 key outline, kept fixed: since review 22 the PCB's own edge is the
# plate outline (`pcb_outline`, eco_flush_edge.py), so never refresh `outline` from the current boards.
RIM_W = 0.8                           # spacer rim kept all round (stiffness, and a closed side where the PCB has its USB mouths)
CORNER_R = 2.0                        # plates' outer convex corners
SW_CUT = 14.0                         # top plate switch cut-out (PG1353 housing 13.95 +/- 0.05)
SW_KEEP = 14.6                        # spacer keep-out around a switch housing (13.95 + 0.3 each side)
STAB_KEEP = 1.0                       # spacer keep-out around the stabiliser cut-outs and the wire between them
PART_M = 0.3                          # spacer keep-out around bottom-side parts (courtyard, else pad hull)
HOLE_D, CSK_D = 3.1, 5.0              # top plate: M2.5 clearance, countersink 90 deg (head dk 5.0). JLC needs > 0.2 mm
                                      # of board under a countersink: (5.0 - 3.1) / 2 = 0.95 mm deep leaves 0.25 of 1.2 mm
LEAD_W, LEAD_DY = 2.0, 5.0            # battery-lead channel in the spacers: width, and how far below J103's centre it runs
                                      # (under the H6 nut hole) from the pocket to J103's window
SOLDER_CLR = 1.5                      # spacer clearance around J103's pads for the lead solder joints (the user's request):
                                      # room for the bulge of each joint and for the BAT+ wire to pass the BAT- joint
NUT_HOLE = 6.0                        # spacer hole around the nut (SMTSO2520: 5.56)
NUT_PAD = 5.8                         # bottom plate copper pad under the nut
MIN_WEB = 1.2                         # spacer webs narrower than this are removed (routing: 1.0 mm bit, JLC)
MIN_WEB_STRIP = 1.2                   # in the bar / battery strip (y > STRIP_Y), where the parts are dense
STRIP_Y = -22.5                       # the strip's lower edge (the top row's switch cut-outs start 2.5 mm below)
MIN_PIECE = 40.0                      # spacer pieces smaller than this (mm^2) are dropped
USB_W, PWR_W, LED_W = 12.8, 4.9, 2.6  # edge notches: USB-C plug overmold 12.4, power lever, side LEDs
RESET_HOLE = 1.5                      # bottom plate: pin hole under the reset button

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


SPLIT_IN_R, SPLIT_OUT_R = 0.5, 1.2     # review 22 pass B: a router can't cut a sharp inside corner (JLC leaves r >= 0.5,
                                      # r 1.0 with a 2 mm cutter), so the split edge's inside corners get an explicit r 0.5
                                      # fillet and its outside corners r 1.2: the halves (and every layer) still butt together


def split_corners(poly, pcb, outl):
    """round the step corners of the split edge (not its two end corners, which meet the other half's flush)"""
    n = len(outl)
    segs = [(outl[i], outl[(i + 1) % n]) for i in range(n) if is_split(pcb[i], pcb[(i + 1) % n])]
    pts = [q for sgm in segs for q in sgm]
    ends = [q for q in set(pts) if pts.count(q) == 1]               # the split edge's two end vertices
    assert len(ends) == 2, ('split edge ends', ends)
    zone = unary_union([LineString(sgm).buffer(3.0) for sgm in segs]).difference(
        unary_union([Point(q).buffer(3.0) for q in ends]))
    closed = poly.buffer(SPLIT_IN_R, 32, join_style=1).buffer(-SPLIT_IN_R, 32, join_style=1)   # fills inside corners
    poly = poly.union(closed.intersection(zone))
    opened = poly.buffer(-SPLIT_OUT_R, 32, join_style=1).buffer(SPLIT_OUT_R, 32, join_style=1)  # rounds outside corners
    poly = poly.difference(poly.difference(opened).intersection(zone))
    assert isinstance(poly, Polygon), 'split corners'
    poly = poly.simplify(0.0002, preserve_topology=True)
    line = unary_union([LineString(sgm) for sgm in segs])          # the half-pitch line: vertices the buffers left a few
    snap = lambda q: line.interpolate(line.project(Point(q))).coords[0] if line.distance(Point(q)) < 0.01 else q   # um off it go back on
    return Polygon([snap(q) for q in poly.exterior.coords], [list(r.coords) for r in poly.interiors])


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
    plate = split_corners(plate, pcb, outl)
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
            # both housings, the wire between them and (review 22 pass A) the footprint's own PCB cut-outs north of
            # the housings, where the wire swings through the board when the key is pressed
            rr += [Polygon(d['outer']) for d in fp.get('cuts', [])]
            keep.append(unary_union(rr).envelope.buffer(STAB_KEEP, join_style=2))
    keep_parts = [r.buffer((13.95 - SW_CUT) / 2, join_style=2) for r in sw]     # the housings themselves
    for fp in fps:
        if fp['side'] != 'B':
            continue
        shapes = [P(d) for d in fp['crt'].get('B', [])]
        pads = [P(d) for pd in fp['pads'] for d in pd['poly']]
        if pads:
            shapes.append(unary_union(pads).convex_hull)
        if len(fp.get('fab', {}).get('B', [])) >= 3:           # review 22 pass A: the body itself (B.Fab hull); the
            shapes.append(MultiPoint(fp['fab']['B']).convex_hull)   # E73 has no courtyard and its pads stop 3.5 mm short
        if shapes:
            keep.append(unary_union(shapes).buffer(PART_M, join_style=2))
            keep_parts.append(unary_union(shapes))             # courtyard + pad hull
    for z in g['zones']:
        if z['name'] == 'ANTENNA':
            pass                                          # FR4 (no copper) may sit near the antenna, as the old printed cover did
    px0, px1, py0, py1 = f['pocket']
    keep.append(box(px0, py0, px1, py1))                  # battery: through all spacers, as the PCB's pocket
    # review 22 pass 4: a channel for the cell's leads from the pocket to J103 (soldered on its back pads from below)
    j = next(tuple(fp['pos']) for fp in fps if fp['ref'] == 'J103')
    yb = j[1] - LEAD_DY
    xa, xb = (px1 - 0.5, j[0] + 1.25) if j[0] > px1 else (j[0] - 1.25, px0 + 0.5)
    lead = unary_union([box(xa, yb - LEAD_W / 2, xb, yb + LEAD_W / 2),
                        box(j[0] - 1.25, yb - LEAD_W / 2, j[0] + 1.25, j[1] - 2.0)])
    assert lead.distance(unary_union([Point(x, y).buffer(NUT_HOLE / 2, 8) for x, y in holes.values()])) > 0.5, (side, 'lead channel hits a nut hole')
    keep.append(lead)
    print(side, 'lead channel', [round(v, 2) for v in lead.bounds])
    # solder window: SOLDER_CLR all round both J103 pads, through every spacer (the same design above and below the
    # PCB, so the joint's top-side fillet has room too); it overlaps the channel's end, so the leads run straight in
    jfp = next(fp for fp in fps if fp['ref'] == 'J103')
    jpads = unary_union([P(d) for pd in jfp['pads'] for d in pd['poly']]).convex_hull
    solder = jpads.buffer(SOLDER_CLR, 16)
    assert solder.intersects(lead), (side, 'solder window misses the lead channel')
    keep.append(solder)
    print(side, 'J103 solder window', [round(v, 2) for v in solder.bounds])
    keep += [Point(x, y).buffer(NUT_HOLE / 2, 8) for x, y in holes.values()]
    sp = plate.difference(usb).difference(sideops).difference(unary_union(keep))
    opn = lambda geo, w: geo.buffer(-w / 2, 4, join_style=1).buffer(w / 2, 4, join_style=1)
    strip = box(-100, STRIP_Y, 600, 100)
    sp = unary_union([opn(sp.difference(strip), MIN_WEB), opn(sp.intersection(strip), MIN_WEB_STRIP)])
    sp = opn(sp, MIN_WEB)                                # also at the seam between the two regions
    rim = plate.difference(plate.buffer(-RIM_W, join_style=2)).difference(usb).difference(sideops)
    hard = unary_union([k for k in keep_parts])            # the parts themselves (no margin)
    clash = rim.intersection(hard)
    assert clash.area < 1e-6, (side, 'spacer rim hits a part', clash.bounds, clash.area)
    soft = rim.intersection(unary_union(keep)).area        # rim inside a keep-out margin only
    sp = unary_union([sp, rim])
    pieces = sorted(polys(sp), key=lambda p: -p.area)
    dropped = [round(p.area, 1) for p in pieces[1:]]    # one piece only: loose islands can't be held in a routed panel
    drop_geo = pieces[1:]
    pieces = pieces[:1]
    spacer = unary_union(pieces).simplify(0.005, preserve_topology=True)   # drop collinear points (Edge.Cuts size)

    # ---- C: bottom plate: solid (3.4 mm under the PCB clears the E73 and the reset button; FR4 over the antenna)
    bot = plate.difference(usb)
    reset_hole = f['reset']
    ant = box(f['antenna_x'][0], f['e73'][2], f['antenna_x'][1], f['e73'][3])
    nut_ant = min(Point(x, y).buffer(NUT_PAD / 2).distance(ant) for x, y in holes.values())

    def dump(geom):
        return [{'outer': [list(map(lambda v: round(v, 4), c)) for c in p.exterior.coords],
                 'holes': [[list(map(lambda v: round(v, 4), c)) for c in h.coords] for h in p.interiors]} for p in polys(geom)]
    res[side] = {
        'top_plate': dump(top), 'spacer': dump(spacer), 'bottom_plate': dump(bot),
        'holes': {h: [x, y] for h, (x, y) in holes.items()},
        'screw': {'clearance': HOLE_D, 'countersink': CSK_D, 'angle': 90}, 'nut_pad': NUT_PAD,
        'reset_hole': {'at': reset_hole, 'd': RESET_HOLE}, 'dropped': dump(unary_union(drop_geo)) if drop_geo else [], 'stats': {
            'top_area': round(top.area, 1), 'spacer_area': round(spacer.area, 1), 'spacer_pieces': [round(p.area, 1) for p in pieces],
            'spacer_dropped': dropped, 'bottom_area': round(bot.area, 1), 'rim_in_margin_mm2': round(soft, 2),
            'nut_pad_to_e73_mm': round(nut_ant, 2), 'plate_bbox': [round(v, 3) for v in plate.bounds]}}
    res[side]['_geo'] = {'top_plate': top, 'spacer': spacer, 'bottom_plate': bot, 'plate': plate}
    # review 22: the PCB's outline flush with the layers (the user's request): the plate outline, with the USB-C
    # receptacle cut-outs (9.24 x 6.70 mm from the old edge, y 0) and a USB_W mouth in front of each, the width of the
    # layers' notches, so the opening is one 12.8 mm slot through every layer down to the receptacle's face
    mouths = unary_union([box(x - USB_W / 2, 0, x + USB_W / 2, ytop + 1) for x in f['usb']] +
                         [box(x - 9.24 / 2, -6.70, x + 9.24 / 2, 0.01) for x in f['usb']])
    pcb_flush = plate.difference(mouths)
    assert isinstance(pcb_flush, Polygon) and not pcb_flush.interiors, (side, 'flush PCB outline')
    # review 22 pass 1: label the ports on the top plate (the link port is not a USB-C source)
    xsplit = min(p[0] for p in pcb) if side == 'right' else max(p[0] for p in pcb)
    near = min(f['usb'], key=lambda x: abs(x - xsplit))
    res[side]['ports'] = [[x, 'LINK' if x == near else 'USB'] for x in f['usb']]
    res[side]['pcb_outline'] = [[round(v, 4) for v in c] for c in pcb_flush.exterior.coords]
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
