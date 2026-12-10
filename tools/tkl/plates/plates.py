"""The printed case's outlines and keep-outs, per half, in the case frame (layout mm, X right, Y up; Z from the PCB's
top face), for print_parts.py:

  * the plate outline: 1.3 mm beyond the review-21 key outline (board_facts.json) on the outer edges, on the half-pitch
    line on the split edge, r 2 outer corners, filleted split-edge steps (so the cased halves butt on the 19.05 mm grid);
  * the top plate (switch and stabiliser cut-outs) and the floor outline (bottom part);
  * the keep-outs above and below the PCB, the full-depth ones (the radio module, battery, its lead channel, J103's solder window),
    the battery pocket (BATT_WALL behind the outer face), the power-lever notch and the USB-C ports;
  * the recessed PCB outline (PCB_RECESS inside the plate outline, USB_LOBE_Y at the USB-C lobes, the battery notch
    open to the top edge since review 25), which eco_flush_edge.py puts on the boards.

Usage (any python with shapely + Pillow, e.g. .work/venv-geo):
    python plates.py GEO.json BOARD_FACTS.json OUT.json [PREVIEW_DIR]
GEO.json from extract.py (KiCad), BOARD_FACTS.json = Hardware/case/board_facts.json."""
import sys, os, json, math
from shapely.geometry import Polygon, MultiPolygon, MultiPoint, Point, LineString, box
from shapely.ops import unary_union, polygonize
from shapely import affinity
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from case_geom import offset, outer_corners, is_split

GEO, FACTS, OUT = sys.argv[1:4]
PREV = sys.argv[4] if len(sys.argv) > 4 else None
PLATE_OUT, PLATE_SPLIT = 1.3, 1.0     # plate edge beyond the review-21 PCB edge: outer edges / split (half-pitch line)
# board_facts.json's `outline` is that review-21 key outline, kept fixed: since review 22 the PCB's own edge is the
# plate outline (`pcb_outline`, eco_flush_edge.py), so never refresh `outline` from the current boards.
CORNER_R = 2.0                        # outer convex corners
SW_CUT = 14.0                         # top plate switch cut-out (PG1353 housing 13.95 +/- 0.05)
STAB_KEEP = 1.0                       # keep-out around the stabiliser cut-outs and the wire between them
PART_M = 0.3                          # keep-out around parts (courtyard, else pad hull)
LEAD_W, LEAD_DY = 2.0, 5.0            # battery-lead channel in the bottom part: width, and how far below J103's centre it
                                      # runs from the pocket to J103's window
SOLDER_CLR = 1.5                      # clearance around J103's pads for the lead solder joints (the user's request):
                                      # room for the bulge of each joint and for the BAT+ wire to pass the BAT- joint
NUT_HOLE = 6.0                        # the lead channel keeps 0.5 mm from a circle this size round each screw (nut recess)
PWR_W = 4.9                           # edge notch: power lever
# review 23: USB-C receptacle face flush with the outer face (eco_usb_flush.py).  The shell (SHOU HAN 16P CB1.6, LCSC's
# model) is an 8.94 x 3.16 mm stadium (r 1.58) centred on the PCB's underside, its top level with the PCB's top face;
# the case opening is that outline + USB_CLR (print_parts.py).  The PCB's slot: USB_SLOT_HW either side of the
# port, from USB_SLOT_L behind the face to the edge (the cut-out's old 6.70 mm depth: the SMD pads stay 0.2 mm behind it).
USB_HW, USB_R, USB_CLR = 4.47, 1.58, 0.2
USB_SLOT_HW, USB_SLOT_L = USB_HW + USB_CLR + 0.1, 6.70   # 0.1 round the printed corner ribs; 0.35 to the leg pads
RESET_HOLE = 1.5                      # bottom part: pin holes under the reset and boot buttons
BATT_WALL, BATT_W = 2.0, 20.0           # wall between the battery pocket and the top edge; 402080 cell width
# review 23 (the user's request): the PCB recessed inside the printed case, no PCB edge showing.  Its outline is the
# plate's, PCB_RECESS inside, and the top part's skirt closes the gap (print_parts.py).  Near the USB-C ports the edge
# stays USB_LOBE_Y behind the face, so the receptacles' front leg pads (to 0.29 mm behind it) keep 0.3 mm to the edge.
PCB_RECESS, USB_LOBE_Y, USB_LOBE_X = 1.0, 0.7, 7.0
# review 25 (the user's request): the battery pocket is open to the PCB's top edge again (a notch: no thin PCB strip in
# front of the cell to rout and crack); the printed case alone holds the cell (BATT_WALL in front: the bottom part's
# wall, the top part's skirt in the PCB's layer, the upper spacer and the top plate).  r POCKET_R inner corners.
POCKET_R = 1.0
SW_PIN_M = 0.8                        # bottom part: room round a switch's pins and post (joint + 0.5)
SW_GRIP, CLIP_W, CLIP_D = 0.1, 6.0, 0.6  # upper spacer (top part): switch clearance, clip relief width / depth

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


SPLIT_IN_R, SPLIT_OUT_R = 0.5, 1.2     # the split edge's inside corners r 0.5, outside corners r 1.2 (review 22 pass B:
                                      # the PCB's routed corners need it), so the halves still butt together


STEP_RELIEF = 0.15                    # review 23 rev10-1: the split edge's steps (its segments along x) face opposite ways,
                                      # so at zero gap a part printed 0.05 mm large would lock the halves apart in y: the
                                      # case (not the PCB) is set back this far on those faces; the faces along y stay at 0


def step_relief(poly, pcb, outl, d):
    """set the split edge's segments along x back by d (the case outline only)"""
    n = len(outl)
    segs = [(outl[i], outl[(i + 1) % n]) for i in range(n) if is_split(pcb[i], pcb[(i + 1) % n])]
    bands = [box(min(a[0], b[0]) + SPLIT_OUT_R, a[1] - d, max(a[0], b[0]) - SPLIT_OUT_R, a[1] + d)   # the filleted corners
             for a, b in segs if abs(a[1] - b[1]) < 1e-6]                                          # already clear
    assert len(bands) >= 2, ('split steps', len(bands))
    out = poly.difference(unary_union(bands))
    assert isinstance(out, Polygon), 'step relief'
    return out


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
    """Eco2.User plate cut-outs.  Switches: the lines' bounding box (one square).  Stabilisers: the closed outlines the
    lines make (review 23: the body with its wire tab, so no longer a rectangle; rev10-5: one outline, both housings
    and the wire slot)."""
    if fp['lib'].startswith('STAB'):
        segs = [LineString([tuple(e['start']), tuple(e['end'])]) for e in fp['eco2']]
        out = sorted(polygonize(unary_union(segs)), key=lambda p: p.centroid.x + p.centroid.y)
        assert len(out) in (1, 2), (fp['ref'], 'stabiliser cut-outs', len(out))   # rev10-5 (Choc V2): one outline, the
        return out                                      # housings joined by the plate's wire slot
    pts = [tuple(e['start']) for e in fp['eco2']] + [tuple(e['end']) for e in fp['eco2']]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return [box(min(xs), min(ys), max(xs), max(ys))]


res = {}
for side in ('left', 'right'):
    f = F[side]; g = G[side]
    pcb = [tuple(p) for p in f['outline']]
    outl = offset(pcb, PLATE_OUT, PLATE_SPLIT)
    plate = round_corners(Polygon(outl), outer_corners(pcb, outl), CORNER_R)
    plate = split_corners(plate, pcb, outl)
    plate_pcb = plate                                    # the PCB outline below comes from this (unrelieved)
    plate = step_relief(plate, pcb, outl, STEP_RELIEF)   # the case outline
    holes = f['holes']
    fps = g['fps']
    ytop = max(p[1] for p in outl)                       # plate top edge (y = 1.3)
    notch = lambda x, w: box(x - w / 2, -0.01, x + w / 2, ytop + 1)

    # ---- top plate
    sw = [r for fp in fps if fp['lib'].startswith('KEY_Choc') for r in eco_rects(fp)]
    stabs = [r for fp in fps if fp['lib'].startswith('STAB') for r in eco_rects(fp)]
    for r in sw:
        x0, y0, x1, y1 = r.bounds
        assert abs((x1 - x0) - SW_CUT) < 0.02 and abs((y1 - y0) - SW_CUT) < 0.02, ('switch cut-out', side, r.bounds)
    top = plate.difference(unary_union(sw + stabs))   # no USB notch (the shell stops at the PCB's top face); screw holes: print_parts.py

    px0, px1, py0, py1 = f['pocket']
    # review 22 pass 4: a channel for the cell's leads from the pocket to J103 (soldered on its back pads from below)
    j = next(tuple(fp['pos']) for fp in fps if fp['ref'] == 'J103')
    yb = j[1] - LEAD_DY
    xa, xb = (px1 - 0.5, j[0] + 1.25) if j[0] > px1 else (j[0] - 1.25, px0 + 0.5)
    lead = unary_union([box(xa, yb - LEAD_W / 2, xb, yb + LEAD_W / 2),
                        box(j[0] - 1.25, yb - LEAD_W / 2, j[0] + 1.25, j[1] - 2.0)])
    assert lead.distance(unary_union([Point(x, y).buffer(NUT_HOLE / 2, 8) for x, y in holes.values()])) > 0.5, (side, 'lead channel hits a nut hole')
    print(side, 'lead channel', [round(v, 2) for v in lead.bounds])
    # solder window: SOLDER_CLR all round both J103 pads, above and below the PCB (the joint's top-side fillet too); it
    # overlaps the channel's end, so the leads run straight in
    jfp = next(fp for fp in fps if fp['ref'] == 'J103')
    jpads = unary_union([P(d) for pd in jfp['pads'] for d in pd['poly']]).convex_hull
    solder = jpads.buffer(SOLDER_CLR, 16)
    assert solder.intersects(lead), (side, 'solder window misses the lead channel')
    print(side, 'J103 solder window', [round(v, 2) for v in solder.bounds])
    # ---- floor outline (bottom part)
    bot = Polygon(plate)
    reset_hole = f['reset']
    boot_hole = f['boot']                  # review 26: the ESP32-S3's BOOT button, 2.9 mm below RESET

    def dump(geom):
        return [{'outer': [list(map(lambda v: round(v, 4), c)) for c in p.exterior.coords],
                 'holes': [[list(map(lambda v: round(v, 4), c)) for c in h.coords] for h in p.interiors]} for p in polys(geom)]
    res[side] = {
        'top_plate': dump(top), 'bottom_plate': dump(bot),
        'holes': {h: [x, y] for h, (x, y) in holes.items()},
        'reset_hole': {'at': reset_hole, 'd': RESET_HOLE}, 'boot_hole': {'at': boot_hole, 'd': RESET_HOLE}, 'stats': {
            'top_area': round(top.area, 1), 'bottom_area': round(bot.area, 1), 'plate_bbox': [round(v, 3) for v in plate.bounds]}}
    # keep-outs under the PCB, and over it, where only the switches, stabilisers, the battery (through the PCB's pocket),
    # J103's joints, through-hole parts (their top-side joints and legs) and parts in board cut-outs (the mid-mount
    # USB-C receptacles) need room; the flat test pads (SWD fallback) may be covered
    # the upper spacer grips the housing (14.0 cut-out + SW_GRIP each side), with a relief at the middle of
    # each side for the latch clips (Kailh's drawing: east and west, catching ~1.6 below the flange, so in the 1.0 spacer
    # they don't latch; the relief on north and south does no harm)
    above = []
    for r in sw:
        x0_, y0_, x1_, y1_ = r.bounds; xc, yc = (x0_ + x1_) / 2, (y0_ + y1_) / 2; h = SW_CUT / 2
        above.append(r.buffer(SW_GRIP, join_style=2))
        above.append(box(xc - CLIP_W / 2, yc - h - CLIP_D, xc + CLIP_W / 2, yc + h + CLIP_D))
        above.append(box(xc - h - CLIP_D, yc - CLIP_W / 2, xc + h + CLIP_D, yc + CLIP_W / 2))
    for fp in fps:
        if fp['lib'].startswith('STAB'):
            rr = eco_rects(fp) + [Polygon(d['outer']) for d in fp.get('cuts', [])]
            above.append(unary_union(rr).envelope.buffer(STAB_KEEP, join_style=2))
    # the battery pocket stops BATT_WALL short of the top edge (the user: 1.3 mm was fragile), and the
    # status LEDs need no edge notch (the clear case lets their light through); the power lever keeps its notch
    pocket_p = box(px0, py0, px1, min(py1, ytop - BATT_WALL))
    assert pocket_p.bounds[3] - pocket_p.bounds[1] >= BATT_W + 0.5, (side, 'battery pocket too narrow')
    sideops_p = notch(f['power'], PWR_W)
    above += [pocket_p, solder]
    for fp in fps:
        if fp['lib'].startswith(('KEY_', 'STAB', 'MountingHole', 'TestPoint', 'LocatingHole')):   # LocatingHole: the case's own pins
            continue
        tht = [P(d) for pd in fp['pads'] if pd['th'] for d in pd['poly']]
        if tht:
            above.append(unary_union(tht).buffer(0.5, 16))
        if fp['lib'].startswith('USB-C-SMD_TYPE-C-16P-CB1.6'):   # review 23: the shell's top is level with the PCB's top face
            continue                                    # and the legs end inside the board: only their pads (above), and
                                                        # print_parts.py's USB_CLR relief over the shell
        if tht or fp.get('cuts') or fp['side'] == 'F':
            shapes = [P(d) for d in fp['crt'].get(fp['side'], [])]
            if len(fp.get('fab', {}).get(fp['side'], [])) >= 3:
                shapes.append(MultiPoint(fp['fab'][fp['side']]).convex_hull)
            if shapes:
                above.append(unary_union(shapes).buffer(PART_M, join_style=2))
    # under the PCB a switch is only its pins and centre post (its courtyard is the housing, above the board)
    below_p, hard_p = [], []
    for fp in fps:
        if fp['lib'].startswith('STAB'):
            rr = eco_rects(fp) + [Polygon(d['outer']) for d in fp.get('cuts', [])]
            below_p.append(unary_union(rr).envelope.buffer(STAB_KEEP, join_style=2))
        if fp['side'] != 'B':
            continue
        if fp['lib'].startswith('SW_Kailh_Choc'):
            pads = unary_union([P(d) for pd in fp['pads'] for d in pd['poly']])
            below_p.append(pads.buffer(SW_PIN_M, 16)); hard_p.append(pads.buffer(0.3, 16))   # + the solder joints
            continue
        shapes = [P(d) for d in fp['crt'].get('B', [])]
        pads = [P(d) for pd in fp['pads'] for d in pd['poly']]
        if pads:
            shapes.append(unary_union(pads).convex_hull)
        if len(fp.get('fab', {}).get('B', [])) >= 3:
            shapes.append(MultiPoint(fp['fab']['B']).convex_hull)
        if shapes:
            below_p.append(unary_union(shapes).buffer(PART_M, join_style=2)); hard_p.append(unary_union(shapes))
    below_p += [pocket_p, lead, solder]
    mod = next(fp for fp in fps if fp['ref'] == 'U101')          # the radio module (review 26: ESP32-S3-MINI-1)
    mods = [P(d) for d in mod['crt'].get('B', [])] + [unary_union([P(d) for pd in mod['pads'] for d in pd['poly']]).convex_hull]
    if len(mod.get('fab', {}).get('B', [])) >= 3:
        mods.append(MultiPoint(mod['fab']['B']).convex_hull)
    deep = [unary_union(mods).buffer(PART_M, join_style=2), pocket_p, lead, solder]   # full depth (a FLOOR under it)
    res_print = {'keep_deep': dump(unary_union(deep)), 'battery_floor': dump(pocket_p.difference(lead).difference(solder)),   # rev10-12
                 'module_pocket': dump(unary_union(mods).buffer(PART_M, join_style=2)), 'plate': dump(plate), 'sideops': dump(sideops_p), 'keep_below': dump(unary_union(below_p)),
                 'keep_parts': dump(unary_union(hard_p)), 'keep_above': dump(unary_union(above)),
                 'usb_ports': {'x': f['usb'], 'face_y': ytop, 'hw': USB_HW, 'r': USB_R, 'clr': USB_CLR, 'slot_hw': USB_SLOT_HW, 'slot_l': USB_SLOT_L}}
    # the PCB's outline: the plate outline PCB_RECESS inside (review 23, the user's request), with the USB-C receptacle
    # slots open to the edge (the receptacle's face flush with the case face)
    mouths = unary_union([box(x - USB_SLOT_HW, ytop - USB_SLOT_L, x + USB_SLOT_HW, ytop + 1) for x in f['usb']])
    lobes = box(min(f['usb']) - USB_LOBE_X, ytop - PCB_RECESS - 0.5, max(f['usb']) + USB_LOBE_X, ytop - USB_LOBE_Y)
    pcb_flush = unary_union([plate_pcb.buffer(-PCB_RECESS, 16), lobes.intersection(plate_pcb)]).difference(mouths)
    # review 25: the battery notch (the pocket's x span and floor, open through the top edge, r POCKET_R at the floor)
    rr = POCKET_R
    notch_p = unary_union([box(px0, py0 + rr, px1, ytop + 1), box(px0 + rr, py0, px1 - rr, ytop + 1),
                           Point(px0 + rr, py0 + rr).buffer(rr, 16), Point(px1 - rr, py0 + rr).buffer(rr, 16)])
    assert not notch_p.intersects(mouths) and not notch_p.intersects(lobes), (side, 'battery notch meets a USB-C port')
    pcb_flush = pcb_flush.difference(notch_p)
    assert isinstance(pcb_flush, Polygon) and not pcb_flush.interiors, (side, 'recessed PCB outline')
    res_print['pcb_outline'] = dump(pcb_flush); res_print['pcb_lobes'] = dump(lobes)
    # port labels on the top part (review 22 pass 1: the link port is not a USB-C source)
    xsplit = min(p[0] for p in pcb) if side == 'right' else max(p[0] for p in pcb)
    near = min(f['usb'], key=lambda x: abs(x - xsplit))
    res[side]['ports'] = [[x, 'LINK' if x == near else 'USB'] for x in f['usb']]
    res[side]['pcb_outline'] = [[round(v, 4) for v in c] for c in pcb_flush.exterior.coords]
    res[side]['print'] = res_print
    print(side, json.dumps(res[side]['stats']))

json.dump(res, open(OUT, 'w'))

if PREV:
    from PIL import Image, ImageDraw
    os.makedirs(PREV, exist_ok=True)
    S = 5.0                                              # px per mm
    SIDES = ('left', 'right')
    xs = [c[0] for s in SIDES for c in res[s]['top_plate'][0]['outer']]; ys = [c[1] for s in SIDES for c in res[s]['top_plate'][0]['outer']]
    X0, X1, Y0, Y1 = min(xs) - 3, max(xs) + 3, min(ys) - 3, max(ys) + 3
    for layer in ('top_plate', 'bottom_plate'):
        im = Image.new('RGB', (int((X1 - X0) * S), int((Y1 - Y0) * S)), 'white'); dr = ImageDraw.Draw(im)
        T = lambda c: ((c[0] - X0) * S, (Y1 - c[1]) * S)
        for s in SIDES:
            # the PCB outline for reference
            dr.line([T(c) for c in F[s]['outline']] + [T(F[s]['outline'][0])], fill=(200, 60, 60), width=1)
            for p in res[s][layer]:
                dr.polygon([T(c) for c in p['outer']], fill=(60, 120, 60))
                for h in p['holes']:
                    dr.polygon([T(c) for c in h], fill='white')
            for x, y in res[s]['holes'].values():
                dr.ellipse([T((x - 0.6, y + 0.6)), T((x + 0.6, y - 0.6))], fill='red')
        im.save(os.path.join(PREV, layer + '.png'))
