"""Review 21: USB-C J101 / J102 from the top-mount TYPE-C 16PIN 2MD(073) to the mid-mount TYPE-C 16P CB1.6 073.

KiCad python:  python3.11 eco_usbc_mid.py BOARD.kicad_pcb LIB.pretty [--notch-only] [REF ...]   (default refs J101 J102)
--notch-only: a half whose bar was swapped from the master (swap_bar.py): cut the outline only.
For each receptacle (on B.Cu, front at the board's top edge):
  - the footprint is replaced by USB-C-SMD_TYPE-C-16P-CB1.6-073 at the same position (same reference, fields that
    the schematic sets, sheet link, pad nets by number);
  - the board outline gets the maker's cut-out: a notch 9.24 mm wide, 6.70 mm deep, in the top edge;
  - the port's ESD array (J101: U106, J102: U105) moves ESD_DY further from the edge and to x = port + ESD_X, out of the way of
  - a fixed, locked join of the duplicated data pads (the old layout joined D- in front of the pads, where the
    cut-out is now): D+ (pads 6, 8) by a U on B.Cu behind the pads, D- (pads 5, 7) by two vias and an F.Cu bridge
    across it;
  - a locked fan-out of every port net to the ESD, CC resistors and TVS (fanout());
  - all unlocked copper inside the box x +-BOX_X, y edge-0.5 .. edge+BOX_Y (every net) is removed, tracks that
    cross the box edge cut at it, so incroute.py re-routes only the gap.
Refill the zones and route afterwards.  Prints what it changed."""
import sys
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

NEW = 'USB-C-SMD_TYPE-C-16P-CB1.6-073'
FRONT = 4.0                 # footprint y of the receptacle front (= board edge)
CUT_W, CUT_D = 9.24, 6.70
BOX_X, BOX_Y = 7.4, 13.2    # rip box half-width, depth from the edge (the first part row, stops short of the second)
ESD = {'J101': 'U106', 'J102': 'U105'}
ESD_DY = 0.9                # courtyard then ends at edge + 13.24, the next row starts at edge + 13.30
ESD_X = 0.85                # ESD centre from the port centre: its pin channel lines up with the D+ junction's arm
PARTS = {'J101': dict(rn='R102', rf='R101', tvs='D105', efuse='U107'),      # CC resistors: on the CC2 / CC1 pads
         'J102': dict(rn='R112', rf='R111', tvs='D104', efuse='U108')}
PAD_END = 7.9               # SMD pads end this far from the edge
JW, VIA_D, VIA_DRILL = 0.18, 0.6, 0.3

NOTCH_ONLY = '--notch-only' in sys.argv      # a half after swap_bar.py: the bar is the master's, only the outline is cut
args = [a for a in sys.argv[1:] if a != '--notch-only']
path, lib = args[0], args[1]
refs = args[2:] or ['J101', 'J102']
b = pcbnew.LoadBoard(path)
KEEP, REMOVE, ADD = [], [], []

edges = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]


def notch(cx, ey):
    """split the horizontal top-edge segment through (cx, ey) and add the three sides of the cut-out"""
    x0, x1 = cx - CUT_W / 2, cx + CUT_W / 2
    hit = [d for d in edges if d.GetShape() == pcbnew.SHAPE_T_SEGMENT and abs(ToMM(d.GetStart().y) - ey) < 1e-3
           and abs(ToMM(d.GetEnd().y) - ey) < 1e-3 and min(ToMM(d.GetStart().x), ToMM(d.GetEnd().x)) < x0
           and max(ToMM(d.GetStart().x), ToMM(d.GetEnd().x)) > x1]
    assert len(hit) == 1, ('top edge segment not found at', cx, ey, len(hit))
    d = hit[0]
    a, c = sorted((ToMM(d.GetStart().x), ToMM(d.GetEnd().x)))
    w = d.GetWidth()
    b.Remove(d); KEEP.append(d); edges.remove(d)

    def seg(p, q):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(w)
        s.SetStart(VECTOR2I(FromMM(p[0]), FromMM(p[1]))); s.SetEnd(VECTOR2I(FromMM(q[0]), FromMM(q[1])))
        b.Add(s); KEEP.append(s); edges.append(s)
    seg((a, ey), (x0, ey)); seg((x0, ey), (x0, ey + CUT_D)); seg((x0, ey + CUT_D), (x1, ey + CUT_D))
    seg((x1, ey + CUT_D), (x1, ey)); seg((x1, ey), (c, ey))


def rip(x0, y0, x1, y1):
    inside = lambda x, y: x0 < x < x1 and y0 < y < y1

    def clip(ax, ay, bx, by):
        t0, t1 = 0.0, 1.0
        dx, dy = bx - ax, by - ay
        for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
            if p == 0:
                if q < 0:
                    return None
            else:
                r = q / p
                t0, t1 = (max(t0, r), t1) if p < 0 else (t0, min(t1, r))
        return (t0, t1) if t0 < t1 else None
    n = 0
    for t in list(b.GetTracks()):
        if t.IsLocked() or t in REMOVE:
            continue
        if t.GetClass() == 'PCB_VIA':
            if inside(ToMM(t.GetPosition().x), ToMM(t.GetPosition().y)):
                REMOVE.append(t); n += 1
            continue
        if t.GetClass() != 'PCB_TRACK':
            continue
        ax, ay, bx, by = ToMM(t.GetStart().x), ToMM(t.GetStart().y), ToMM(t.GetEnd().x), ToMM(t.GetEnd().y)
        c = clip(ax, ay, bx, by)
        if not c:
            continue
        P = lambda s: VECTOR2I(FromMM(ax + (bx - ax) * s), FromMM(ay + (by - ay) * s))
        for s0, s1 in ((0.0, c[0]), (c[1], 1.0)):
            if ((bx - ax) ** 2 + (by - ay) ** 2) ** .5 * (s1 - s0) > 0.01:
                k = pcbnew.PCB_TRACK(b); k.SetStart(P(s0)); k.SetEnd(P(s1)); k.SetWidth(t.GetWidth())
                k.SetLayer(t.GetLayer()); k.SetNet(t.GetNet()); ADD.append(k)
        REMOVE.append(t); n += 1
    for t in REMOVE:                   # apply now: the next port's box may hold the stubs cut here
        if t.GetParent() is not None:
            b.Remove(t)
    for t in ADD:
        b.Add(t)
    KEEP.extend(REMOVE); KEEP.extend(ADD); del REMOVE[:]; del ADD[:]
    return n


def junction(cx, ey):
    """Pads 5 (x-0.75, D-), 6 (x-0.25, D+), 7 (x+0.25, D-), 8 (x+0.75, D+), 0.5 mm pitch, ending at ye.
    D+: a U on B.Cu, its arms jogged out to x-0.35 / x+0.85 so a 0.6 mm via fits inside with >= 0.2 mm clearance.
    D-: pad 7 vias inside the U, pad 5 runs down outside it to a via below the U's corner, F.Cu bridge between.
    Every gap >= 0.21 mm (rule 0.15)."""
    f = b.FindFootprintByReference(cur)
    net = {p.GetNumber(): p.GetNet() for p in f.Pads()}
    assert net['6'].GetNetCode() == net['8'].GetNetCode() and net['5'].GetNetCode() == net['7'].GetNetCode()
    yp, ye = ey + PAD_END - 0.5, ey + PAD_END        # pad centre, pad end
    P = lambda x, y: VECTOR2I(FromMM(cx + x), FromMM(y))

    def path(pts, n, layer=pcbnew.B_Cu):
        for a, c in zip(pts, pts[1:]):
            k = pcbnew.PCB_TRACK(b); k.SetStart(P(*a)); k.SetEnd(P(*c)); k.SetWidth(FromMM(JW)); k.SetLayer(layer)
            k.SetNet(n); k.SetLocked(True); b.Add(k); KEEP.append(k)

    def via(x, y, n):
        v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(FromMM(VIA_D)); v.SetDrill(FromMM(VIA_DRILL))
        v.SetNet(n); v.SetLocked(True); b.Add(v); KEEP.append(v)
    yu, yv, yw = ye + 1.25, ye + 0.6, ye + 1.9
    path([(-0.25, yp), (-0.25, ye + 0.15), (-0.35, ye + 0.25), (-0.35, yu), (0.85, yu), (0.85, ye + 0.25),
          (0.75, ye + 0.15), (0.75, yp)], net['6'])
    path([(0.25, yp), (0.25, yv)], net['7']); via(0.25, yv, net['7'])
    path([(-0.75, yp), (-0.75, ye + 1.75), (-0.6, yw)], net['5']); via(-0.6, yw, net['5'])
    path([(0.25, yv), (-0.6, yw)], net['5'], pcbnew.F_Cu)



def fanout(cx, ey, ref):
    """Locked fan-out of the port (x from the port centre, y from the pad end ye).  s = +1: the CC resistors are
    on the +x side (right bar), -1: on the -x side (left bar); the TVS is on the other side.  Clearances >= 0.16 mm.
      D+   junction arm (0.85) straight down the ESD channel to the pin 1 - pin 6 bar
      D-   outer junction via -> pin 3; inner via -> F.Cu -> via above pin 4 -> pin 4
      GND  via beside ESD pin 2
      VBUS the pad on the TVS side runs on B.Cu to the TVS; the other dives at once and comes round on F.Cu under the
           ESD (lane y ye+4.6, clear of the copper below the rip box) to a via on the TVS feed, 1.2 mm inboard of the
           TVS; the eFuse input is left to the router
      CC   the pad whose resistor is on its own side stays on B.Cu; the other crosses on an F.Cu lane just behind
           the pads (ye-0.05 / ye-0.3)"""
    f = b.FindFootprintByReference(ref)
    net = {p.GetNumber(): p.GetNet() for p in f.Pads()}
    pt = PARTS[ref]
    rel = lambda r: ToMM(b.FindFootprintByReference(r).GetPosition().x) - cx
    s = 1 if rel(pt['rn']) > 0 else -1
    Rn, Rf, Tx = rel(pt['rn']), rel(pt['rf']), rel(pt['tvs'])
    ye = ey + PAD_END
    P = lambda x, y: VECTOR2I(FromMM(cx + x), FromMM(ye + y))
    B, Fc = pcbnew.B_Cu, pcbnew.F_Cu

    def path(pts, n, w, layer=B):
        for a, c in zip(pts, pts[1:]):
            k = pcbnew.PCB_TRACK(b); k.SetStart(P(*a)); k.SetEnd(P(*c)); k.SetWidth(FromMM(w)); k.SetLayer(layer)
            k.SetNet(n); k.SetLocked(True); b.Add(k); KEEP.append(k)

    def via(x, y, n):
        v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(FromMM(VIA_D)); v.SetDrill(FromMM(VIA_DRILL))
        v.SetNet(n); v.SetLocked(True); b.Add(v); KEEP.append(v)
    e = b.FindFootprintByReference(ESD[ref])
    en = {p.GetNumber(): p.GetNet() for p in e.Pads()}
    gnd = en['2']
    x3, x4 = ESD_X - 1.14, ESD_X + 1.14
    # D+ / D- / GND (same on both bars)
    path([(0.85, 1.25), (0.85, 4.55)], net['6'], 0.2)
    path([(x3, 4.55), (x4, 4.55)], net['6'], 0.25)
    path([(-0.6, 1.9), (x3, 2.21), (x3, 2.65)], net['5'], 0.2)
    path([(0.25, 0.6), (2.0, 1.95)], net['5'], 0.2, Fc); via(2.0, 1.95, net['5']); path([(2.0, 1.95), (x4, 2.65)], net['5'], 0.2)
    via(-1.55, 3.6, gnd); path([(-1.55, 3.6), (x3, 3.6)], gnd, 0.25)
    vb, cc1, cc2 = net['2'], net['4'], net['10']
    if s > 0:
        path([(1.75, -0.5), (1.75, 1.1), (1.95, 1.3), (Rn - 0.45, 1.3), (Rn, 1.75)], cc2, 0.25)
        path([(2.4, -0.5), (2.4, 0.0), (2.55, 0.7)], vb, 0.3); via(2.55, 0.7, vb)
        path([(2.55, 0.7), (3.05, 1.2), (3.05, 4.6), (Tx + 1.2, 4.6), (Tx + 1.2, 4.25)], vb, 0.4, Fc); via(Tx + 1.2, 4.25, vb)
        path([(-2.4, -0.5), (-2.4, 0.4), (-3.6, 1.6), (-3.6, 3.7), (-4.15, 4.25), (Tx, 4.25)], vb, 0.4)
        path([(-1.25, -0.5), (-1.25, 0.0), (-1.3, 0.7)], cc1, 0.25); via(-1.3, 0.7, cc1)
        path([(-1.3, 0.7), (-1.3, -0.05), (Rf, -0.05), (Rf, 0.65)], cc1, 0.25, Fc); via(Rf, 0.65, cc1)
        path([(Rf, 0.65), (Rf, 1.75)], cc1, 0.25)
    else:
        path([(-2.4, -0.5), (-2.4, 0.35)], vb, 0.3); via(-2.4, 0.35, vb)
        path([(-2.4, 0.35), (-2.4, 4.6), (Tx - 1.2, 4.6), (Tx - 1.2, 4.25)], vb, 0.4, Fc); via(Tx - 1.2, 4.25, vb)
        path([(2.4, -0.5), (2.4, 0.4), (3.6, 1.6), (3.6, 3.7), (4.15, 4.25), (Tx, 4.25)], vb, 0.4)
        path([(-1.25, -0.5), (-1.25, 0.9), (-1.35, 1.0), (Rf + 0.3, 1.0), (Rf, 1.3), (Rf, 1.75)], cc1, 0.25)
        path([(1.75, -0.5), (1.75, 0.0), (1.7, 0.7)], cc2, 0.25); via(1.7, 0.7, cc2)
        path([(1.7, 0.7), (1.7, -0.3), (-3.75, -0.3), (-3.75, 1.75)], cc2, 0.25, Fc); via(-3.75, 1.75, cc2)
        path([(-3.75, 1.75), (Rn, 1.75)], cc2, 0.25)
    assert net['11'].GetNetCode() == vb.GetNetCode()
    return s


if NOTCH_ONLY:
    for ref in refs:
        f = b.FindFootprintByReference(ref)
        assert str(f.GetFPID().GetLibItemName()) == NEW, (ref, 'swap the bar in first')
        cx, ey = ToMM(f.GetPosition().x), ToMM(f.GetPosition().y) - FRONT
        x0 = cx - CUT_W / 2
        if any(abs(ToMM(d.GetStart().x) - x0) < 1e-3 and abs(ToMM(d.GetEnd().x) - x0) < 1e-3 for d in edges
               if d.GetShape() == pcbnew.SHAPE_T_SEGMENT):
            print('%s: already notched' % ref)
            continue
        notch(cx, ey)
        print('%s: notch x %.2f..%.2f y %.2f..%.2f' % (ref, cx - CUT_W / 2, cx + CUT_W / 2, ey, ey + CUT_D))
    b.Save(path)
    sys.exit(0)
for ref in refs:
    cur = ref
    old = b.FindFootprintByReference(ref)
    assert old is not None, ref
    assert old.GetLayer() == pcbnew.B_Cu and abs(old.GetOrientationDegrees()) < 0.01, (ref, 'expected on B.Cu at 0 deg')
    pos = old.GetPosition()
    new = pcbnew.FootprintLoad(lib, NEW)
    assert new is not None, NEW
    b.Add(new); KEEP.append(new)        # flipping a footprint that isn't on a board crashes this KiCad
    new.SetPosition(pos)
    new.Flip(pos, pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    new.SetReference(ref)
    new.SetFPID(pcbnew.LIB_ID('zx66core', NEW))       # FootprintLoad leaves the library nickname empty
    new.SetField('Description', old.GetFieldText('Description'))    # the schematic's text
    new.SetPath(old.GetPath())
    new.SetSheetname(old.GetSheetname()); new.SetSheetfile(old.GetSheetfile())
    new.Reference().SetVisible(old.Reference().IsVisible())
    new.Reference().SetPosition(old.Reference().GetPosition())
    nets = {}
    for p in old.Pads():
        nets.setdefault(p.GetNumber(), p.GetNet())
    for p in new.Pads():
        p.SetNet(nets[p.GetNumber()])
    if old.IsLocked():
        new.SetLocked(True)
    # the front must land on the edge
    cx, ey = ToMM(pos.x), ToMM(pos.y) - FRONT
    b.Remove(old); KEEP.append(old)
    notch(cx, ey)
    e = b.FindFootprintByReference(ESD[ref])
    e.SetPosition(VECTOR2I(FromMM(cx + ESD_X), e.GetPosition().y + FromMM(ESD_DY)))
    n = rip(cx - BOX_X, ey - 0.5, cx + BOX_X, ey + BOX_Y)
    junction(cx, ey)
    side = fanout(cx, ey, ref)
    print('%s: %s at (%.3f, %.3f), notch x %.2f..%.2f y %.2f..%.2f, %s moved %.1f mm, %d copper items cleared, '
          'data-pad join placed' % (ref, NEW, cx, ToMM(pos.y), cx - CUT_W / 2, cx + CUT_W / 2, ey, ey + CUT_D,
                                    ESD[ref], ESD_DY, n))
b.Save(path)
