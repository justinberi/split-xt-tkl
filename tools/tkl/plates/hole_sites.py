"""Where an M2.5 case screw can go, per half (case frame): A = clear with today's copper, B = clear if the tracks and
vias in the way were moved (pads, courtyards, parts and the case still count).  A site needs: the 4.8 mm hole pad 0.3 mm
from copper and pads and 0.5 mm inside the PCB edge, 0.25 mm from courtyards; the nut recess (5.15 AF) 0.8 mm inside the
case face and BOSS from the parts under the PCB; the countersunk head (Ø5.0) WEB inside the top plate.

Usage (shapely + Pillow, .work/venv-geo):  python hole_sites.py GEO.json PLATES.json BOARD_FACTS.json OUT_DIR [WEB]
Writes OUT_DIR/sites.json (the regions as WKT) and OUT_DIR/map_{left,right}.png (green A, yellow B only, red: the
current holes)."""
import json, math, sys
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
from PIL import Image, ImageDraw
import os
GEO, PLATES, FACTS, OUT = sys.argv[1:5]
G = json.load(open(GEO)); PL = json.load(open(PLATES)); F = json.load(open(FACTS))
P = lambda d: Polygon(d['outer'], d['holes']).buffer(0)
U = lambda l: unary_union([P(d) for d in l])
PAD_R, CU_CLR, EDGE_M = 2.4, 0.3, 0.5
HEX_R, BOSS = 5.15 / math.sqrt(3), 0.6
HEAD_R, WEB = 2.5, float(sys.argv[5]) if len(sys.argv) > 5 else 0.8
SHAFT_R = 1.55
out = {}
for side in ('left', 'right'):
    g = G[side]; pp = PL[side]['print']
    board = U(g['outline'])
    others = [fp for fp in g['fps'] if not fp['ref'].startswith('H')]
    pads = unary_union([P(d) for fp in others for pd in fp['pads'] for d in pd['poly']])
    cu = U(g['copper'])
    hard = U(pp['keep_parts'])
    fcrt = unary_union([P(d) for fp in others if not fp['lib'].startswith(('KEY_', 'SW_Kailh')) for d in fp['crt'].get('F', [])])
    top = U(PL[side]['top_plate'])
    plate = U(pp['plate'])
    crt = unary_union([P(d) for fp in others for k in ('F', 'B') for d in fp['crt'].get(k, []) if not fp['lib'].startswith(('KEY_', 'STAB', 'LocatingHole'))])
    B = (board.buffer(-(PAD_R + EDGE_M)).intersection(plate.buffer(-(HEX_R + 0.8))).intersection(top.buffer(-(HEAD_R + WEB)))
         .difference(pads.buffer(PAD_R + CU_CLR)).difference(crt.buffer(PAD_R + 0.25))
         .difference(hard.buffer(HEX_R + BOSS)).difference(fcrt.buffer(SHAFT_R + 0.3)))
    A = B.difference(cu.buffer(PAD_R + CU_CLR))
    keys = [(fp['ref'], fp['pos']) for fp in g['fps'] if fp['lib'].startswith('KEY_')]
    out[side] = {'A': A.wkt, 'B': B.wkt, 'keys': keys, 'holes': F[side]['holes'], 'plate_bounds': plate.bounds}
    print(side, 'A area', round(A.area, 1), 'B area', round(B.area, 1))
    # picture, 6 px/mm
    S = 6; x0, y0, x1, y1 = plate.bounds; x0 -= 2; y0 -= 2; x1 += 2; y1 += 2
    im = Image.new('RGB', (int((x1 - x0) * S), int((y1 - y0) * S)), 'white'); dr = ImageDraw.Draw(im)
    T = lambda c: ((c[0] - x0) * S, (y1 - c[1]) * S)
    def fill(geom, col):
        for p in (geom.geoms if hasattr(geom, 'geoms') else [geom]):
            if p.is_empty: continue
            dr.polygon([T(c) for c in p.exterior.coords], fill=col)
            for h in p.interiors: dr.polygon([T(c) for c in h.coords], fill='white')
    fill(top, (225, 228, 235))
    fill(B, (250, 200, 60)); fill(A, (40, 170, 70))
    for h, (x, y) in F[side]['holes'].items():
        dr.ellipse([T((x - 2.5, y + 2.5)), T((x + 2.5, y - 2.5))], outline=(220, 0, 0), width=3); dr.text(T((x + 3, y + 2)), h, fill=(200, 0, 0))
    im.save(os.path.join(OUT, 'map_%s.png' % side))
json.dump(out, open(os.path.join(OUT, 'sites.json'), 'w'))
