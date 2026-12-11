"""Fit check of the Choc V2 stabiliser model (stab_choc_v2_model.py) at every stabiliser of both halves (review 25).

For each STAB_Choc footprint (geo.json from plates/extract.py: its position, Eco2 plate cut-out and Edge.Cuts holes, case
frame) the model's parts are placed (unturned: eco_stab_v2.py asserts it) and checked against:
  * the PCB (z -PCB_T .. 0) with the footprint's holes, and the nominal plate (z 1.0 .. 2.2) with its Eco2 cut-out:
    3D overlap volumes, and the 2D clearances at mid-plate / mid-board height;
  * the printed case parts as built (print_parts.py OUT_DIR/split-tkl-case-{top,bottom}-SIDE.stl): overlaps;
  * the model's own parts against each other.
Contact (zero volume: the flange on the plate, the clips under it) is fit, not a clash.

    python check_stab_fit.py MODEL_DIR GEO.json CASE_ASSEMBLED_DIR [BOARD_FACTS.json]   (manifold3d, shapely, numpy)
With BOARD_FACTS.json the case screws' countersunk heads (Ø5.0 + 0.3) must clear the stabiliser above the plate."""
import sys, os, json, itertools
import numpy as np
import manifold3d as m3
from shapely.geometry import Polygon, LineString, box, MultiPolygon
from shapely.ops import unary_union, polygonize

MD, GEO, CASE = sys.argv[1:4]
FACTS = sys.argv[4] if len(sys.argv) > 4 else None   # board_facts.json: the case screws (review 25, review 2)
HEAD_KEEP = (5.0 + 0.3) / 2                          # countersunk head Ø5.0 (print_parts CSK_D) + 0.3: the screw goes in last
PCB_T, PLATE_Z0, PLATE_Z1 = 1.6, 1.0, 2.2
TOL = 1e-3                                   # mm^3: below this an overlap is contact


def load_stl(path):
    d = open(path, 'rb').read()
    if d[:5] == b'solid' and b'facet' in d[:400]:
        v = [list(map(float, l.split()[1:4])) for l in d.decode().splitlines() if l.strip().startswith('vertex')]
        tri = np.array(v, dtype=np.float64).reshape(-1, 3, 3)
    else:
        n = int(np.frombuffer(d[80:84], '<u4')[0])
        rec = np.frombuffer(d[84:84 + 50 * n], dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
        tri = rec['v'].astype(np.float64)
    pts = tri.reshape(-1, 3)
    key = np.round(pts / 1e-5).astype(np.int64)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    verts = np.zeros((len(uniq), 3)); verts[inv.ravel()] = pts
    faces = inv.reshape(-1, 3)
    faces = faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])]
    man = m3.Manifold(m3.Mesh(vert_properties=verts.astype(np.float32), tri_verts=faces.astype(np.uint32)))
    assert man.status() == m3.Error.NoError, (path, man.status())
    return man


def cs(geom):
    polys = list(geom.geoms) if isinstance(geom, MultiPolygon) else [geom]
    loops = []
    for p in polys:
        loops.append(list(p.exterior.coords)[:-1])
        loops += [list(i.coords)[:-1] for i in p.interiors]
    return m3.CrossSection(loops, m3.FillRule.EvenOdd)


def slab(geom, z0, z1):
    return m3.Manifold.extrude(cs(geom), z1 - z0).translate((0, 0, z0))


def section(man, z):
    """the slice at z, even-odd (holes stay holes)"""
    out = Polygon()
    for l in man.slice(z).to_polygons():
        if len(l) >= 3:
            out = out.symmetric_difference(Polygon(l).buffer(0))
    return out


parts = {os.path.splitext(f)[0]: load_stl(os.path.join(MD, 'parts', f)) for f in sorted(os.listdir(os.path.join(MD, 'parts')))}
rep = {'self': {}, 'stabs': {}}
HOLES = json.load(open(FACTS)) if FACTS else None
for a, b in itertools.combinations(parts, 2):
    v = (parts[a] ^ parts[b]).volume()
    rep['self']['%s/%s' % (a, b)] = round(v, 4)
G = json.load(open(GEO))
bad = [k for k, v in rep['self'].items() if v > TOL]
for side in ('left', 'right'):
    top = load_stl(os.path.join(CASE, 'split-tkl-case-top-%s.stl' % side))
    bot = load_stl(os.path.join(CASE, 'split-tkl-case-bottom-%s.stl' % side))
    for fp in G[side]['fps']:
        if not fp['lib'].startswith('STAB'):
            continue
        X, Y = fp['pos']
        segs = [LineString([tuple(e['start']), tuple(e['end'])]) for e in fp['eco2']]
        cut_plate = unary_union(list(polygonize(unary_union(segs))))
        cut_pcb = unary_union([Polygon(d['outer']).buffer(0) for d in fp['cuts']])
        area = box(X - 22, Y - 22, X + 22, Y + 22)   # symmetric, so a turned stabiliser is covered too
        plate = slab(area.difference(cut_plate), PLATE_Z0, PLATE_Z1)
        pcb = slab(area.difference(cut_pcb), -PCB_T, 0.0)
        r = {'pcb_holes': len(fp['cuts']), 'overlap_mm3': {}, 'clear_mm': {}}
        rot = fp.get('rot')
        assert rot is not None, 'geo.json without footprint angles: re-run extract.py'
        placed = {n: m.rotate((0, 0, rot)).translate((X, Y, 0)) for n, m in parts.items()}   # turned with the footprint
        for n, m in placed.items():
            for wn, w in (('pcb', pcb), ('plate', plate), ('case_top', top), ('case_bottom', bot)):
                v = (m ^ w).volume()
                if v > TOL:
                    r['overlap_mm3']['%s/%s' % (n, wn)] = round(v, 4); bad.append((side, fp['ref'], n, wn, round(v, 4)))
        allm = None
        for m in placed.values():
            allm = m if allm is None else allm + m
        sp = section(allm, (PLATE_Z0 + PLATE_Z1) / 2)
        sb = section(allm, -PCB_T / 2)
        r['clear_mm']['plate_mid'] = round(sp.distance(area.difference(cut_plate)), 3)
        r['clear_mm']['pcb_mid'] = round(sb.distance(area.difference(cut_pcb)), 3) if not sb.is_empty else None
        wire_sec = section(placed['wire'], (PLATE_Z0 + PLATE_Z1) / 2)
        r['clear_mm']['wire_in_plate_slot'] = round(wire_sec.distance(area.difference(cut_plate)), 3)
        # the lowest point of the model over solid PCB (outside its holes), and its lowest point overall
        mesh = allm.to_mesh(); vp = np.asarray(mesh.vert_properties)[:, :3]
        from shapely import contains_xy
        solid = area.difference(cut_pcb)
        over = contains_xy(solid, vp[:, 0], vp[:, 1])
        r['clear_mm']['over_pcb_min_z'] = round(float(vp[over, 2].min()), 3)
        r['model_min_z'] = round(float(vp[:, 2].min()), 3)
        # the case screws: each head (fitted last, from the top) must clear everything of the stabiliser above the plate
        if HOLES:
            above = unary_union([section(allm, z) for z in (PLATE_Z1 + 0.05, PLATE_Z1 + 0.5, PLATE_Z1 + 0.9, PLATE_Z1 + 2.0, PLATE_Z1 + 2.9)])
            from shapely.geometry import Point
            d = {h: round(above.distance(Point(x, y)) - HEAD_KEEP, 3) for h, (x, y) in HOLES[side]['holes'].items()}
            h = min(d, key=d.get)
            r['clear_mm']['nearest_screw_head'] = [h, d[h]]
            if d[h] < 0:
                bad.append((side, fp['ref'], 'screw head', h, d[h]))
        rep['stabs']['%s %s' % (side, fp['ref'])] = r
rep['clashes'] = bad
print(json.dumps(rep, indent=1))
