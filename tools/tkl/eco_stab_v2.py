"""ECO (rev10-5): the stabiliser footprint becomes the Choc V2 stabiliser's (Kailh CPG1353G24D01, keeb.io "Kailh Choc V2
stabilizers", the part the README orders); it had the Choc V1 (PG1350) stabiliser's cut-outs, whose PCB holes (5.3 x 5.5
mm + a wire slot) are too small for the V2 housing.

KiCad python:  python3.11 eco_stab_v2.py BOARD.kicad_pcb | --lib FOOTPRINT.kicad_mod   (one board per run)

- PCB (Edge.Cuts): one 6.5 x 9.5 mm cut-out per housing, x +/-8.75..15.25, y -4.75..4.75 (keebio/Keebio-Parts.pretty
  Kailh-Choc-V2-2u-Stabilizer-CPG1353G24D01-Cutout), corners r 0.5 (JLC's internal-corner tool); the old wire slots
  (x 10..14, y -9..-5.5) stay, room for the wire's arms (removed in review 25 by eco_stab_noslot.py: the V2 wire
  never reaches the PCB).
- Plate (Eco2.User): keebio/kb-plategen StabilizerCutout.ts ChocV2: per housing 5.95 x 7.95 centred 0.3441 from the
  stem line plus a 4.55 x 6.25 tab centred 6.7559 out, and a 1.4 mm wire slot from stem to stem centred 8.2809 out;
  turned 180 deg (plate-gen's 'reversed') so the tab keeps the side the old one had (-y, footprint frame).
- Tracks and vias closer than CLR to the new PCB cut-outs are deleted (the router puts them back).
Idempotent (a footprint whose Edge.Cuts already has the 6.5 mm cut-outs is left)."""
import sys, math
import pcbnew
from pcbnew import FromMM, ToMM

CLR = 0.3
HX0, HX1, HY = 8.75, 15.25, 4.75


def plate_outline():
    """the plate cut-out (both housings, tabs and the wire slot: one outline), footprint frame (y down, tab on -y).
    plate-gen (y up, tab at -y) turned 180 deg and flipped to y down: (x, y) -> (-x, y), and it is symmetric in x"""
    hx0, hx1 = 12 - 5.95 / 2, 12 + 5.95 / 2; hy0, hy1 = -0.3441 - 7.95 / 2, -0.3441 + 7.95 / 2      # housing
    tx0, tx1 = 12 - 4.55 / 2, 12 + 4.55 / 2; ty0 = -6.7559 - 6.25 / 2                                # tab (to hy0)
    wy0, wy1 = -8.2809 - 0.7, -8.2809 + 0.7                                                          # wire slot
    assert ty0 < wy0 < wy1 < hy0 < -6.7559 + 6.25 / 2
    r = [(hx0, hy1), (hx1, hy1), (hx1, hy0), (tx1, hy0), (tx1, ty0), (tx0, ty0), (tx0, wy0)]
    l = [(-tx0, wy0), (-tx0, ty0), (-tx1, ty0), (-tx1, hy0), (-hx1, hy0), (-hx1, hy1), (-hx0, hy1), (-hx0, hy0),
         (-tx0, hy0), (-tx0, wy1), (tx0, wy1), (tx0, hy0), (hx0, hy0)]
    return [(round(x, 4), round(y, 4)) for x, y in r + l]


def rrect(fp_or_none, x0, y0, x1, y1, r, layer, add):
    """lines + arcs of a rounded rectangle (footprint frame)"""
    def line(a, b):
        s = pcbnew.PCB_SHAPE(fp_or_none, pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer); s.SetWidth(FromMM(0.05))
        s.SetStart(pcbnew.VECTOR2I(FromMM(a[0]), FromMM(a[1]))); s.SetEnd(pcbnew.VECTOR2I(FromMM(b[0]), FromMM(b[1]))); add(s)
    def arc(c, a0):
        s = pcbnew.PCB_SHAPE(fp_or_none, pcbnew.SHAPE_T_ARC); s.SetLayer(layer); s.SetWidth(FromMM(0.05))
        st = (c[0] + r * math.cos(math.radians(a0)), c[1] + r * math.sin(math.radians(a0)))
        md = (c[0] + r * math.cos(math.radians(a0 + 45)), c[1] + r * math.sin(math.radians(a0 + 45)))
        en = (c[0] + r * math.cos(math.radians(a0 + 90)), c[1] + r * math.sin(math.radians(a0 + 90)))
        s.SetArcGeometry(*[pcbnew.VECTOR2I(FromMM(p[0]), FromMM(p[1])) for p in (st, md, en)]); add(s)
    line((x0 + r, y0), (x1 - r, y0)); line((x1, y0 + r), (x1, y1 - r)); line((x1 - r, y1), (x0 + r, y1)); line((x0, y1 - r), (x0, y0 + r))
    arc((x1 - r, y0 + r), 270); arc((x1 - r, y1 - r), 0); arc((x0 + r, y1 - r), 90); arc((x0 + r, y0 + r), 180)


def redo(fp, add, items):
    """replace the housing cut-outs (Edge.Cuts pieces that touch |x| 9.35..14.65, |y| <= 3.2) and the Eco2 outline"""
    for g in items:
        if g.GetLayer() == pcbnew.Eco2_User:
            g.GetParent().Remove(g) if fp is None else fp.Remove(g)
        elif g.GetLayer() == pcbnew.Edge_Cuts:
            ys = [ToMM(p.y) for p in (g.GetStart(), g.GetEnd())]
            if all(-3.21 <= y <= 2.31 for y in ys):            # the old housing holes (y -3.2..2.3); the slots are y -9..-5.5
                fp.Remove(g)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * HX0, sx * HX1))
        rrect(fp, x0, -HY, x1, HY, 0.5, pcbnew.Edge_Cuts, add)
    pts = plate_outline()
    for a, b_ in zip(pts, pts[1:] + pts[:1]):
        s = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Eco2_User); s.SetWidth(FromMM(0.05))
        s.SetStart(pcbnew.VECTOR2I(FromMM(a[0]), FromMM(a[1]))); s.SetEnd(pcbnew.VECTOR2I(FromMM(b_[0]), FromMM(b_[1]))); add(s)


DESCR = ('Low-profile plate-mount stabilizer, Kailh Choc V2 (CPG1353G24D01; rev10-5): PCB cut-outs 6.5 x 9.5 mm per housing '
         '(keebio Keebio-Parts.pretty) on Edge.Cuts, plus the wire-arm slots; plate cut-out on Eco2.User per keebio kb-plategen '
         'ChocV2 (housing 5.95 x 7.95, tab 4.55 x 6.25, 1.4 mm wire slot), tab on -y.')


def done(fp):
    """the footprint already has the 6.5 mm cut-outs (a vertical Edge.Cuts line at |x| = 15.25, footprint frame)"""
    px = ToMM(fp.GetPosition().x) if fp.GetParent() else 0.0
    return any(g.GetLayer() == pcbnew.Edge_Cuts and g.GetShape() == pcbnew.SHAPE_T_SEGMENT and
               abs(abs(ToMM(g.GetStart().x) - px) - HX1) < 1e-3 and abs(abs(ToMM(g.GetEnd().x) - px) - HX1) < 1e-3
               for g in fp.GraphicalItems())


if sys.argv[1] == '--lib':
    path = sys.argv[2]
    d, name = path.rsplit('/', 1); name = name[:-len('.kicad_mod')]
    fp = pcbnew.FootprintLoad(d, name)
    if not done(fp):
        # footprint-local coordinates: the library footprint sits at 0, 0 unrotated, so local == board coordinates
        redo(fp, fp.Add, list(fp.GraphicalItems()))
        fp.SetLibDescription(DESCR)
        pcbnew.FootprintSave(d, fp)
    print(path, 'done')
    sys.exit()

for path in sys.argv[1:2]:
    b = pcbnew.LoadBoard(path); n = 0; holes = []
    for fp in b.GetFootprints():
        if not fp.GetFPIDAsString().split(':')[-1].startswith('STAB_Choc'):
            continue
        assert fp.GetOrientationDegrees() % 360 == 0, (fp.GetReference(), 'turned stabiliser: check the copper sweep frame')
        if not done(fp):
            # work in footprint-local coordinates: build the graphics on an unplaced copy frame, then move with the fp
            pos, rot = fp.GetPosition(), fp.GetOrientation()
            fp.SetOrientationDegrees(0); fp.SetPosition(pcbnew.VECTOR2I(0, 0))
            redo(fp, fp.Add, list(fp.GraphicalItems()))
            fp.SetLibDescription(DESCR)
            fp.SetPosition(pos); fp.SetOrientation(rot); n += 1
        cuts = pcbnew.SHAPE_POLY_SET()
        for g in fp.GraphicalItems():
            if g.GetLayer() == pcbnew.Edge_Cuts:
                g.TransformShapeToPolygon(cuts, pcbnew.Edge_Cuts, 0, FromMM(0.01), pcbnew.ERROR_INSIDE)
        holes.append(fp)
    # delete copper that the new cut-outs reach (closer than CLR to the 6.5 x 9.5 boxes; stabilisers are unturned)
    boxes = []
    for fp in holes:
        px, py = ToMM(fp.GetPosition().x), ToMM(fp.GetPosition().y)
        boxes += [(px + x0, py - HY, px + x1, py + HY) for x0, x1 in ((-HX1, -HX0), (HX0, HX1))]

    def dist(x, y):
        return min(math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1)) for x0, y0, x1, y1 in boxes)
    gone = 0
    for t in list(b.GetTracks()):
        if t.GetClass() == 'PCB_VIA':
            pts = [(ToMM(t.GetPosition().x), ToMM(t.GetPosition().y))]; r = ToMM(t.GetWidth(pcbnew.F_Cu)) / 2
        else:
            (sx, sy), (ex, ey) = [(ToMM(p.x), ToMM(p.y)) for p in (t.GetStart(), t.GetEnd())]; r = ToMM(t.GetWidth()) / 2
            k = max(1, int(math.hypot(ex - sx, ey - sy) / 0.02))
            pts = [(sx + (ex - sx) * i / k, sy + (ey - sy) * i / k) for i in range(k + 1)]
        if min(dist(x, y) for x, y in pts) - r < CLR:
            b.Remove(t); gone += 1
    b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(path)
    print(path, 'stabilisers redone', n, 'tracks/vias removed', gone)
