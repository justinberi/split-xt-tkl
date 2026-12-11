"""Panel of the two integrated halves for one JLC order (one design: Extended-part fees and setup paid once).

KiCad python:  python3.11 panelize.py LEFT.kicad_pcb RIGHT.kicad_pcb OUT.kicad_pcb

Layout: the left half as is; the right half turned 180 deg underneath it, so the two straight bottom edges face
each other across a GAP mm routed slot (the USB-C receptacles that overhang the top edges stay on the panel's
outside).  TABS breakaway tabs bridge the slot, each with a row of 0.5 mm mouse-bite holes along both board
edges, set inside the board edge so a snapped tab leaves the edge flush or slightly recessed.
The halves are not panelled in their joined (split-edge to split-edge) arrangement: a milled gap cannot follow the
interlocking steps without moving the split edges, which have to stay exactly on the half-pitch line.

Right-half references get the suffix "_R" and its nets the prefix "R/", so the panel BOM / position files
have unique designators and the two boards stay separate nets.
"""
import sys, os, math
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

GAP = 2.0
TAB_W = 5.0
TAB_NOTCH_MIN = 1.5                          # review 25: rail tab to the side of an edge notch / slot
HOLE_D, HOLE_PITCH, HOLE_IN = 0.5, 0.8, 0.15      # mouse bites: drill, pitch, centre offset into the board
TABS = int(os.environ.get("TABS", "3"))      # env TABS: 5 for the split-TKL halves (~180 mm common edge)


def V(x, y):
    return VECTOR2I(FromMM(x), FromMM(y))


def bottom_edge(b):
    """the longest horizontal Edge.Cuts segment at the board's bottom: (y, x1, x2, segment)"""
    bb = b.GetBoardEdgesBoundingBox()
    yb = bb.GetBottom()
    best = None
    for d in b.GetDrawings():
        if d.GetLayer() != pcbnew.Edge_Cuts or d.GetShape() != pcbnew.SHAPE_T_SEGMENT:
            continue
        s, e = d.GetStart(), d.GetEnd()
        if abs(s.y - e.y) < 10 and abs(s.y - yb) < FromMM(0.2):
            L = abs(s.x - e.x)
            if not best or L > best[0]:
                best = (L, d)
    d = best[1]
    s, e = d.GetStart(), d.GetEnd()
    return ToMM(s.y), ToMM(min(s.x, e.x)), ToMM(max(s.x, e.x)), d


def seg(b, a, c, layer=pcbnew.Edge_Cuts):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer); s.SetWidth(FromMM(0.1))
    s.SetStart(V(*a)); s.SetEnd(V(*c)); b.Add(s)


def npth(b, x, y, d=HOLE_D):
    fp = pcbnew.FOOTPRINT(b)
    fp.SetReference('MB'); fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
    fp.SetAttributes(pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_BOARD_ONLY)
    p = pcbnew.PAD(fp)
    p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    p.SetSize(V(d, d)); p.SetDrillSize(V(d, d))
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Mask); ls.AddLayer(pcbnew.B_Mask); p.SetLayerSet(ls)
    fp.Add(p)
    b.Add(fp)
    fp.SetPosition(V(x, y))


def keepout(b, x1, y1, x2, y2, name):
    """rule area: no copper pour (GND fill pulled back behind a breakaway tab, so no copper tears or is exposed
    when the tab stub is sanded flush; review 15)"""
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True); z.SetZoneName(name)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
    z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
        z.AppendCorner(V(x, y), -1)
    b.Add(z)


def fiducial(b, x, y, ref):
    """1 mm copper dot, 2 mm mask opening, on both sides (assembly is on B)"""
    fp = pcbnew.FOOTPRINT(b)
    fp.SetReference(ref); fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
    fp.SetAttributes(pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_BOARD_ONLY)
    for cu, mask in ((pcbnew.F_Cu, pcbnew.F_Mask), (pcbnew.B_Cu, pcbnew.B_Mask)):
        p = pcbnew.PAD(fp)
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE); p.SetSize(V(1.0, 1.0))
        ls = pcbnew.LSET(); ls.AddLayer(cu); ls.AddLayer(mask); p.SetLayerSet(ls)
        p.SetLocalSolderMaskMargin(FromMM(0.5))
        fp.Add(p)
    b.Add(fp)
    fp.SetPosition(V(x, y))


def edge_at(b, top, reach=1.5):
    """the horizontal Edge.Cuts segments within REACH mm of the panel's top (or bottom) line: that line's y and
    [(x1, x2, segment, y), ...] by x.  Review 21: the battery pocket and the USB-C cut-outs split each half's top edge
    into several runs.  Review 22: the battery rim stands 1.3 mm proud of the rest of the top edge, so tabs may also
    land on the runs just behind the line (their tabs are that much longer).  Review 25: the pocket is open to the top
    edge again (a notch), so no tab may fall in its mouth; the assert below finds a tab off the edge runs."""
    bb = b.GetBoardEdgesBoundingBox()
    yb = bb.GetTop() if top else bb.GetBottom()
    out = []
    for d in b.GetDrawings():
        if d.GetLayer() != pcbnew.Edge_Cuts or d.GetShape() != pcbnew.SHAPE_T_SEGMENT:
            continue
        s, e = d.GetStart(), d.GetEnd()
        if abs(s.y - e.y) < 10 and abs(s.y - yb) < FromMM(reach) and (s.y - yb) * (1 if top else -1) >= -FromMM(0.01):
            out.append((ToMM(min(s.x, e.x)), ToMM(max(s.x, e.x)), d, ToMM(s.y)))
    ys = [r[3] for r in out]
    return (min(ys) if top else max(ys)), sorted(out, key=lambda r: r[0])


def rails(b, xs_top, xs_bot):
    """Assembly rails (review 15): JLC needs straight conveyor edges on a customer panel, and SW101 and the E73
    overhang both long outer edges.  A RAIL_W rail RAIL_GAP outside each of them, held by mouse-bite tabs at the
    given x (panel mm, = left-half board mm; clear of the parts and copper at the edge), with 1.152 mm NPTH tooling
    holes near the rail ends and three 1 mm fiducials 3.85 mm from the outer edge (JLC's SMT rule).
    Review 21: env TONGUE_TOP = "X1,X2,YF" gives the top rail a tongue filling the left half's battery pocket
    (x X1..X2, floor at y YF), TONGUE_GAP mm (2) inside it, held by mouse-bite tabs on the pocket floor at the x of
    env TONGUE_TABS; the top edge itself has copper or the E73 / USB-C shells almost everywhere else."""
    W, G = float(os.environ.get('RAIL_W', '6')), float(os.environ.get('RAIL_GAP', '3'))
    bb = b.GetBoardEdgesBoundingBox()
    X0, X1 = ToMM(bb.GetLeft()), ToMM(bb.GetRight())
    for top, xs in ((True, xs_top), (False, xs_bot)):
        ye, runs = edge_at(b, top)
        s = -1 if top else 1                       # outward direction
        yi, yo = ye + s * G, ye + s * (G + W)      # rail inner / outer edge
        cuts = sorted((x - TAB_W / 2, x + TAB_W / 2) for x in xs)
        tab_y, tab_run = {}, {}
        for c1, c2 in cuts:                        # each tab on one straight run of the outer edge
            hit = sorted((abs(ey - ye), id(d), ey, d) for ex1, ex2, d, ey in runs if ex1 - 1e-6 <= c1 and c2 <= ex2 + 1e-6)
            assert hit, ('rail tab off the edge runs', c1, c2, [(r[0], r[1], r[3]) for r in runs])
            tab_y[(c1, c2)] = hit[0][2]; tab_run[(c1, c2)] = hit[0][3]    # the outermost run there (not a pocket side behind it)
            # review 25: keep TAB_NOTCH_MIN from any side of a notch or slot that leaves this run inward (the battery
            # notch's mouth, the USB-C slots), so snapping a tab doesn't load a corner post
            ey0 = hit[0][2]
            for d in b.GetDrawings():
                if d.GetLayer() != pcbnew.Edge_Cuts or d.GetShape() != pcbnew.SHAPE_T_SEGMENT:
                    continue
                (sx_, sy_), (ex_, ey_) = [(ToMM(p.x), ToMM(p.y)) for p in (d.GetStart(), d.GetEnd())]
                if abs(sx_ - ex_) < 1e-3 and abs(sy_ - ey_) > 3.0 and min(abs(sy_ - ey0), abs(ey_ - ey0)) < 1e-3:
                    gap = max(c1 - sx_, sx_ - c2)
                    assert gap >= TAB_NOTCH_MIN, ('rail tab %.2f..%.2f only %.2f mm from the edge cut-out side at x %.2f'
                                                  % (c1, c2, gap, sx_))
        def split(ya, xa, xb, cs):
            cur = xa
            for c1, c2 in cs:
                if c1 - cur > 1e-4:
                    seg(b, (cur, ya), (c1, ya))
                cur = c2
            if xb - cur > 1e-4:
                seg(b, (cur, ya), (xb, ya))
        for ex1, ex2, eseg, ey in runs:
            cs = [c for c in cuts if tab_run[c] is eseg]
            if cs:
                b.Remove(eseg); split(ey, ex1, ex2, cs)
        tongue = os.environ.get('TONGUE_TOP') if top else None
        if tongue:
            px1, px2, pyf = [float(v) for v in tongue.split(',')]
            TG = float(os.environ.get('TONGUE_GAP', '2'))
            tx1, tx2, yt = px1 + TG, px2 - TG, pyf - TG          # tongue sides / bottom
            tcuts = sorted((x - TAB_W / 2, x + TAB_W / 2) for x in (float(v) for v in os.environ['TONGUE_TABS'].split(',')))
            assert all(tx1 + 1 <= c1 and c2 <= tx2 - 1 for c1, c2 in tcuts), ('tongue tabs off the pocket floor', tcuts)
            assert all(not (c1 < x2 and x1 < c2) for c1, c2 in cuts for x1, x2 in ((tx1, tx2),)), 'edge tab inside the tongue'
            split(yi, X0, tx1, [c for c in cuts if c[1] <= tx1]); split(yi, tx2, X1, [c for c in cuts if c[0] >= tx2])
            seg(b, (tx1, yi), (tx1, yt)); seg(b, (tx2, yi), (tx2, yt)); split(yt, tx1, tx2, tcuts)
            floor = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_SEGMENT
                     and abs(ToMM(d.GetStart().y) - pyf) < 1e-3 and abs(ToMM(d.GetEnd().y) - pyf) < 1e-3
                     and px1 - 1e-3 <= min(ToMM(d.GetStart().x), ToMM(d.GetEnd().x)) and max(ToMM(d.GetStart().x), ToMM(d.GetEnd().x)) <= px2 + 1e-3]
            assert len(floor) == 1, ('pocket floor segment', len(floor))
            f0 = floor[0]; fx1, fx2 = sorted((ToMM(f0.GetStart().x), ToMM(f0.GetEnd().x)))
            b.Remove(f0); split(pyf, fx1, fx2, tcuts)
            n = int((TAB_W - 1.0) / HOLE_PITCH) + 1; w = (n - 1) * HOLE_PITCH
            for c1, c2 in tcuts:
                seg(b, (c1, yt), (c1, pyf)); seg(b, (c2, yt), (c2, pyf))
                for k in range(n):
                    x = (c1 + c2) / 2 - w / 2 + k * HOLE_PITCH
                    npth(b, x, pyf + HOLE_IN); npth(b, x, yt - HOLE_IN)
                keepout(b, c1 - 1, pyf, c2 + 1, pyf + 1.2, 'tongue tab %.1f' % ((c1 + c2) / 2))
            print('top rail tongue in the pocket x %.2f..%.2f, tabs %s' % (tx1, tx2, os.environ['TONGUE_TABS']))
        else:
            split(yi, X0, X1, cuts)
        seg(b, (X0, yi), (X0, yo)); seg(b, (X0, yo), (X1, yo)); seg(b, (X1, yo), (X1, yi))
        for c1, c2 in cuts:
            ey = tab_y[(c1, c2)]
            seg(b, (c1, ey), (c1, yi)); seg(b, (c2, ey), (c2, yi))
            n = int((TAB_W - 1.0) / HOLE_PITCH) + 1
            w = (n - 1) * HOLE_PITCH
            for k in range(n):
                x = (c1 + c2) / 2 - w / 2 + k * HOLE_PITCH
                npth(b, x, ey - s * HOLE_IN)
                npth(b, x, yi + s * HOLE_IN)
            keepout(b, c1 - 1, ey, c2 + 1, ey - s * 1.2, 'tab %.1f' % ((c1 + c2) / 2))
        ym = (yi + yo) / 2
        for x in (X0 + 5, X1 - 5):
            npth(b, x, ym, 1.152)
        yf = yo - s * 3.85
        for x in ((X0 + 12, X1 - 12) if top else (X0 + 12,)):
            fiducial(b, x, yf, 'FID_P%d' % len([f for f in b.GetFootprints() if f.GetReference().startswith('FID_P')]))
    print('rails: %g mm wide, %g mm slot, tabs top %s bottom %s' % (W, G, xs_top, xs_bot))


def main(left, right, out):
    b = pcbnew.LoadBoard(left)
    r = pcbnew.LoadBoard(right)
    yl, lx1, lx2, lseg = bottom_edge(b)
    yr, rx1, rx2, rseg = bottom_edge(r)
    # right half: rotate 180 about its bottom-edge midpoint, then put that edge GAP below the left one
    rc = V((rx1 + rx2) / 2, yr)
    ang = pcbnew.EDA_ANGLE(180, pcbnew.DEGREES_T)
    # facing span: both edges overlap in x; centre the right edge under the left edge
    cx = (lx1 + lx2) / 2
    move = V(cx, yl + GAP) - rc
    nets = {}

    def net(n):
        if not n:
            return None
        k = 'R/' + n
        if k not in nets:
            ni = pcbnew.NETINFO_ITEM(b, k); b.Add(ni); nets[k] = ni
        return nets[k]

    def place(item):
        item.Rotate(rc, ang)
        item.Move(move)

    for fp in r.GetFootprints():
        nf = pcbnew.FOOTPRINT(fp)
        b.Add(nf)
        for sp, dp in zip(fp.Pads(), nf.Pads()):
            n = net(sp.GetNetname())
            if n:
                dp.SetNet(n)
            else:
                dp.SetNetCode(0)
        # texts KiCad keeps upright would read upright on the panel and upside down on the snapped-off half:
        # draw them as they read in the half, turned with it (keep-upright off), on the turned spot of their box
        texts = [t for t in list(nf.GetFields()) + [g for g in nf.GraphicalItems() if g.GetClass() == 'PCB_TEXT']
                 if t.IsVisible() and t.IsKeepUpright()]
        before = [(t, t.GetDrawRotation().AsDegrees(), t.GetBoundingBox().Centre()) for t in texts]
        place(nf)
        for t, a0, c0 in before:
            t.SetKeepUpright(False)
            t.SetTextAngle(pcbnew.EDA_ANGLE(a0 + 180, pcbnew.DEGREES_T))
            want = VECTOR2I(2 * rc.x - c0.x + move.x, 2 * rc.y - c0.y + move.y)
            t.Move(want - t.GetBoundingBox().Centre())
        if fp.GetReference() and not fp.GetReference().startswith('REF'):
            f = nf.Reference()
            if f.IsVisible():
                # the silkscreen keeps the half's label (e.g. "SW101", not "SW101_R"): a plain text with the
                # field's look, centred where the field was drawn; the renamed field is hidden
                t = pcbnew.PCB_TEXT(b); t.SetText(f.GetText()); t.SetLayer(f.GetLayer())
                t.SetTextSize(f.GetTextSize()); t.SetTextThickness(f.GetTextThickness()); t.SetMirrored(f.IsMirrored())
                t.SetHorizJustify(f.GetHorizJustify()); t.SetVertJustify(f.GetVertJustify())
                t.SetTextAngle(f.GetDrawRotation()); t.SetPosition(f.GetPosition()); t.SetKeepUpright(False)
                t.Move(f.GetBoundingBox().Centre() - t.GetBoundingBox().Centre())
                b.Add(t)
                f.SetVisible(False)
            nf.SetReference(fp.GetReference() + '_R')
    for t in r.GetTracks():
        assert t.GetClass() in ('PCB_VIA', 'PCB_TRACK'), ('panelize copies straight tracks and vias only; an arc would become its chord', t.GetClass())
        if t.GetClass() == 'PCB_VIA':
            n = pcbnew.PCB_VIA(b); n.SetPosition(t.GetPosition()); n.SetWidth(t.GetWidth(pcbnew.F_Cu)); n.SetDrill(t.GetDrill())
        else:
            n = pcbnew.PCB_TRACK(b); n.SetStart(t.GetStart()); n.SetEnd(t.GetEnd()); n.SetWidth(t.GetWidth()); n.SetLayer(t.GetLayer())
        n.SetNet(net(t.GetNetname()))
        b.Add(n); place(n)
    for z in r.Zones():
        nz = pcbnew.ZONE(z)
        if not nz.GetIsRuleArea():
            nz.SetNet(net(z.GetNetname()))
        b.Add(nz); place(nz)
    rid = rseg.m_Uuid.AsString()          # (swig wrappers of the same item are not identical objects)
    for d in r.GetDrawings():
        if d.m_Uuid.AsString() == rid:
            continue
        nd = d.Duplicate(); b.Add(nd); place(nd)
    # facing edges, cut at the tabs
    ry = yl + GAP
    rxa, rxb = cx - (rx2 - rx1) / 2, cx + (rx2 - rx1) / 2
    x1, x2 = max(lx1, rxa) + 8, min(lx2, rxb) - 8           # tabs inside the common span
    xs = [x1 + (x2 - x1) * (i + 0.5) / TABS for i in range(TABS)]
    if os.environ.get('TABX'):            # explicit tab centres (left-half x, mm), e.g. to keep clear of fiducials
        xs = [float(v) for v in os.environ['TABX'].split(',')]
        assert all(x1 <= x <= x2 for x in xs), ('tabs must lie in', x1, x2)
    b.Remove(lseg)
    cuts = sorted((x - TAB_W / 2, x + TAB_W / 2) for x in xs)
    for (ya, xa, xb) in ((yl, lx1, lx2), (ry, rxa, rxb)):
        cur = xa
        for c1, c2 in cuts:
            seg(b, (cur, ya), (c1, ya)); cur = c2
        seg(b, (cur, ya), (xb, ya))
    for c1, c2 in cuts:
        seg(b, (c1, yl), (c1, ry)); seg(b, (c2, yl), (c2, ry))
        n = int((TAB_W - 1.0) / HOLE_PITCH) + 1
        w = (n - 1) * HOLE_PITCH
        for k in range(n):
            x = (c1 + c2) / 2 - w / 2 + k * HOLE_PITCH
            npth(b, x, yl - HOLE_IN)
            npth(b, x, ry + HOLE_IN)
        keepout(b, c1 - 1, yl, c2 + 1, yl - 1.2, 'tab L %.1f' % ((c1 + c2) / 2))
        keepout(b, c1 - 1, ry, c2 + 1, ry + 1.2, 'tab R %.1f' % ((c1 + c2) / 2))
    if os.environ.get('RAIL_TOP'):           # env RAIL_TOP / RAIL_BOT: rail tab centres on the two outer edges
        rails(b, [float(v) for v in os.environ['RAIL_TOP'].split(',')], [float(v) for v in os.environ['RAIL_BOT'].split(',')])
    b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(b.Zones())     # pull the GND pour back behind the tab keep-outs (the halves' fills ignore them)
    b.Save(out)
    bb = b.GetBoardEdgesBoundingBox()
    print('panel %.1f x %.1f mm, tabs at x=%s' % (ToMM(bb.GetWidth()), ToMM(bb.GetHeight()), [round(x, 1) for x in xs]))


if __name__ == '__main__':
    main(*sys.argv[1:4])
