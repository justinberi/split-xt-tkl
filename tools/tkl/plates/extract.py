"""Dump each half's geometry for the case generators (plates.py, print_parts.py), in the case frame
(layout mm, X right, Y up, the halves joined; the same frame as Hardware/case).
KiCad python:  python3.11 extract.py SPLIT_TKL_DIR OUT.json
Per half: board outline (outer + holes), every footprint's courtyards (F/B), pads (side, polygon), Eco2.User
graphics (plate cut-outs of the switch and stabiliser footprints), mounting holes, rule-area keep-outs, and the
tracks and vias (both copper layers merged; for the printed case's locating-hole scan, locate_scan.py)."""
import sys, json
import pcbnew
from pcbnew import ToMM
D, OUT = sys.argv[1:3]
SHIFT = {'left': -20.0, 'right': 166.7375}          # case x = KiCad x + SHIFT, case y = 20 - KiCad y


def poly_pts(chain, dx):
    return [[round(ToMM(chain.CPoint(i).x) + dx, 4), round(20 - ToMM(chain.CPoint(i).y), 4)] for i in range(chain.PointCount())]


def sps(ps, dx):
    out = []
    for k in range(ps.OutlineCount()):
        out.append({'outer': poly_pts(ps.Outline(k), dx), 'holes': [poly_pts(ps.Hole(k, h), dx) for h in range(ps.HoleCount(k))]})
    return out


res = {}
for side, dx in SHIFT.items():
    b = pcbnew.LoadBoard('%s/%s/%s.kicad_pcb' % (D, side, side))
    ol = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ol, False)
    fps = []
    for f in b.GetFootprints():
        e = {'ref': f.GetReference(), 'lib': str(f.GetFPID().GetLibItemName()), 'side': 'B' if f.IsFlipped() else 'F',
             'pos': [round(ToMM(f.GetPosition().x) + dx, 4), round(20 - ToMM(f.GetPosition().y), 4)],
             'rot': round(f.GetOrientationDegrees() % 360, 3),   # KiCad angle: counter-clockwise on screen, the same sense in the y-up case frame
             'crt': {}, 'pads': [], 'eco2': []}
        for name, lay in (('F', pcbnew.F_CrtYd), ('B', pcbnew.B_CrtYd)):
            c = f.GetCourtyard(lay)
            if c.OutlineCount():
                e['crt'][name] = sps(c, dx)
        for p in f.Pads():
            ps = pcbnew.SHAPE_POLY_SET()
            lay = pcbnew.B_Cu if p.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu
            p.TransformShapeToPolygon(ps, lay, 0, pcbnew.FromMM(0.01), pcbnew.ERROR_INSIDE)
            e['pads'].append({'F': p.IsOnLayer(pcbnew.F_Cu), 'B': p.IsOnLayer(pcbnew.B_Cu), 'th': p.HasHole(),
                              'drill': round(ToMM(p.GetDrillSize().x), 3), 'poly': sps(ps, dx)})
        # review 22 pass A: part bodies (F/B.Fab outline points, for a convex hull) and the footprint's own board
        # cut-outs (Edge.Cuts, e.g. the stabilisers' wire holes): courtyards and pads alone missed the E73's antenna end
        fab = {'F': pcbnew.SHAPE_POLY_SET(), 'B': pcbnew.SHAPE_POLY_SET()}; cuts = pcbnew.SHAPE_POLY_SET()
        for g in f.GraphicalItems():
            if g.GetClass() not in ('MGRAPHIC', 'PCB_SHAPE'):
                continue
            lay = g.GetLayer()
            for name, fl in (('F', pcbnew.F_Fab), ('B', pcbnew.B_Fab)):
                if lay == fl:
                    g.TransformShapeToPolygon(fab[name], fl, 0, pcbnew.FromMM(0.01), pcbnew.ERROR_INSIDE)
            if lay == pcbnew.Edge_Cuts:
                g.TransformShapeToPolygon(cuts, pcbnew.Edge_Cuts, 0, pcbnew.FromMM(0.01), pcbnew.ERROR_INSIDE)
        e['fab'] = {k: [pt for o in sps(v, dx) for pt in o['outer']] for k, v in fab.items() if v.OutlineCount()}
        cuts.Simplify()
        e['cuts'] = sps(cuts, dx) if cuts.OutlineCount() else []
        for g in f.GraphicalItems():
            if g.GetLayer() == pcbnew.Eco2_User and g.GetClass() in ('MGRAPHIC', 'PCB_SHAPE'):
                ps = pcbnew.SHAPE_POLY_SET()
                g.TransformShapeToPolygon(ps, pcbnew.Eco2_User, 0, pcbnew.FromMM(0.01), pcbnew.ERROR_INSIDE)
                st = g.GetStart(); en = g.GetEnd()
                e['eco2'].append({'shape': g.GetShapeStr(), 'start': [round(ToMM(st.x) + dx, 4), round(20 - ToMM(st.y), 4)],
                                  'end': [round(ToMM(en.x) + dx, 4), round(20 - ToMM(en.y), 4)]})
        fps.append(e)
    zones = []
    for z in b.Zones():
        if z.GetIsRuleArea():
            zones.append({'name': z.GetZoneName(), 'layers': [b.GetLayerName(l) for l in z.GetLayerSet().Seq()], 'poly': sps(z.Outline(), dx)})
    cu = pcbnew.SHAPE_POLY_SET()
    for t in b.GetTracks():                              # tracks, arcs and vias: their copper on F or B
        for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
            if t.IsOnLayer(lay):
                t.TransformShapeToPolygon(cu, lay, 0, pcbnew.FromMM(0.01), pcbnew.ERROR_OUTSIDE)
    cu.Simplify()
    res[side] = {'outline': sps(ol, dx), 'fps': fps, 'zones': zones, 'copper': sps(cu, dx)}
    print(side, len(fps), 'footprints', len(zones), 'rule areas', ol.OutlineCount(), 'outline(s)', ol.HoleCount(0), 'holes')
json.dump(res, open(OUT, 'w'))
