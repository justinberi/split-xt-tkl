"""Review 22: write the layer-cake case plates as KiCad boards (JLC makes them as bare FR4 boards from Gerbers).

KiCad python:  python3.11 build.py PLATES.json OUT_DIR
PLATES.json from plates.py.  Writes, per layer (top-plate 1.2 mm, spacer 1.0 mm, bottom-plate 1.0 mm):
  OUT_DIR/<layer>/<layer>-left.kicad_pcb, -right.kicad_pcb   one half each, in that half's PCB coordinates (so its STEP
                                                             lines up with the PCB's in the SolidCraft assembly)
  OUT_DIR/<layer>/<layer>-panel.kicad_pcb                    both halves as one JLC design (tabs + mouse bites)
Top plate: M2.5 holes 3.1 mm NPTH, countersunk 5.0 mm x 90 deg from the top (KiCad post-machining; KiCad 10.0.8 leaves it out of the Excellon file, so fab.sh ships the F.Fab drawing).
Bottom plate: an SMD pad (5.8 mm, F.Cu + mask, paste ring) under each SMT nut, no copper anywhere else (the antenna
sees only FR4); a 1.5 mm NPTH pin hole under the reset button.
Spacer, top plate: no copper.  The spacer is ordered twice at 1.0 mm and twice at 1.2 mm (the same Gerbers); for the 3D
assembly the 1.2 mm STEP comes from a copy of the spacer boards (tools/tkl/plates/check.sh).  Each design has a JLC order-number box ("JLCJLCJLCJLC") on a face hidden in the stack."""
import sys, os, json
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

PL, OUT = sys.argv[1:3]
R = json.load(open(PL))
SHIFT = {'left': -20.0, 'right': 166.7375, 'panel': -20.0}     # case x = KiCad x + SHIFT; case y = 20 - KiCad y
LAYERS = {'top_plate': ('top-plate', 1.2), 'spacer': ('spacer', 1.0), 'bottom_plate': ('bottom-plate', 1.0)}
NOTE = {
    'top_plate': 'split-xt-tkl case: TOP PLATE (switch plate), FR4 1.2 mm, no copper, black mask both sides. '
                 '12 x M2.5 holes 3.1 mm, countersunk 90 deg to 5.0 mm on the top face (F), 0.95 mm deep (0.25 mm of board left).',
    'spacer': 'split-xt-tkl case: SPACER, FR4, no copper. Per keyboard: 2 at 1.0 mm (above the PCB, at the bottom) '
              'and 2 at 1.2 mm (right under the PCB).',
    'bottom_plate': 'split-xt-tkl case: BOTTOM PLATE, FR4 1.0 mm, copper only on the 12 nut pads (top, F); keep it FR4 '
                    '(the E73 antenna radiates through it). Nuts: Sinhoo SMTSO2530CTJ, flat end down, hand-soldered. '
                    '1.5 mm hole: reset pin.',
}


def V(x, y):
    return VECTOR2I(FromMM(x), FromMM(y))


def K(side, x, y):
    return x - SHIFT[side], 20 - y


def edge_ring(b, side, ring):
    pts = [K(side, *p) for p in ring]
    for a, c in zip(pts, pts[1:] + pts[:1]):
        if abs(a[0] - c[0]) < 1e-6 and abs(a[1] - c[1]) < 1e-6:
            continue
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(FromMM(0.05))
        s.SetStart(V(*a)); s.SetEnd(V(*c)); b.Add(s)


def new_fp(b, ref, x, y):
    fp = pcbnew.FOOTPRINT(b)
    fp.SetReference(ref); fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
    fp.SetAttributes(pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_BOARD_ONLY)
    b.Add(fp); fp.SetPosition(V(x, y))
    return fp


def npth(b, ref, x, y, d, csk=None):
    fp = new_fp(b, ref, x, y)
    p = pcbnew.PAD(fp)
    p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    p.SetSize(V(d, d)); p.SetDrillSize(V(d, d))
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Mask); ls.AddLayer(pcbnew.B_Mask); p.SetLayerSet(ls)
    if csk:
        p.SetFrontPostMachiningMode(pcbnew.PAD_DRILL_POST_MACHINING_MODE_COUNTERSINK)
        p.SetFrontPostMachiningSize(FromMM(csk[0]))
        p.SetFrontPostMachiningAngle(int(csk[1] * 10))
        p.SetFrontPostMachiningDepth(FromMM((csk[0] - d) / 2))     # 90 deg: depth = (D - d) / 2
    fp.Add(p); p.SetPosition(V(x, y))
    if csk:
        c = pcbnew.PCB_SHAPE(fp); c.SetShape(pcbnew.SHAPE_T_CIRCLE); c.SetLayer(pcbnew.F_Fab); c.SetWidth(FromMM(0.1))
        c.SetCenter(V(x, y)); c.SetEnd(V(x + csk[0] / 2, y)); fp.Add(c)
    return fp


def nut_pad(b, ref, x, y, d):
    fp = new_fp(b, ref, x, y)
    p = pcbnew.PAD(fp)
    p.SetAttribute(pcbnew.PAD_ATTRIB_SMD); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE); p.SetSize(V(d, d))
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.F_Mask); p.SetLayerSet(ls)
    fp.Add(p); p.SetPosition(V(x, y)); p.SetNumber('1')
    # paste: a ring under the nut's flat end (5.56 mm, M2.5 bore ~2.5 mm), not into the thread
    r = pcbnew.PCB_SHAPE(fp); r.SetShape(pcbnew.SHAPE_T_CIRCLE); r.SetLayer(pcbnew.F_Paste); r.SetWidth(FromMM(1.1))
    r.SetFilled(False); r.SetCenter(V(x, y)); r.SetEnd(V(x + 2.2, y)); fp.Add(r)
    o = pcbnew.PCB_SHAPE(fp); o.SetShape(pcbnew.SHAPE_T_CIRCLE); o.SetLayer(pcbnew.F_Fab); o.SetWidth(FromMM(0.1))
    o.SetCenter(V(x, y)); o.SetEnd(V(x + 2.78, y)); fp.Add(o)
    return fp


PORT_LABEL_Y = -2.6                    # layout y of the USB / LINK labels (the plate edge is at +1.3)


def text(b, s, x, y, layer, size=1.0, mirror=False):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(layer); t.SetTextSize(V(size, size))
    t.SetTextThickness(FromMM(0.15)); t.SetPosition(V(x, y)); t.SetMirrored(mirror); b.Add(t)
    return t


def board(layer, side, thick):
    b = pcbnew.NewBoard(os.path.join(OUT, 'tmp.kicad_pcb'))
    ds = b.GetDesignSettings(); ds.SetBoardThickness(FromMM(thick)); b.SetCopperLayerCount(2)
    return b


for layer, (name, thick) in LAYERS.items():
    d = os.path.join(OUT, name); os.makedirs(d, exist_ok=True)
    for side in ('left', 'right', 'panel'):
        b = board(layer, side, thick)
        if side == 'panel':
            pn = R['panel']['layers'][layer]
            rings = [(p['outer'], p['holes']) for p in pn['geom']]
            holes = [('L' + h, xy) for h, xy in R['left']['holes'].items()] + [('R' + h, xy) for h, xy in R['panel']['holes_right'].items()]
        else:
            rings = [(p['outer'], p['holes']) for p in R[side][layer]]
            holes = [(h, xy) for h, xy in R[side]['holes'].items()]
        for outer, inner in rings:
            edge_ring(b, side, outer)
            for h in inner:
                edge_ring(b, side, h)
        for h, (x, y) in holes:
            kx, ky = K(side, x, y)
            if layer == 'top_plate':
                npth(b, h, kx, ky, R['left']['screw']['clearance'], (R['left']['screw']['countersink'], R['left']['screw']['angle']))
            elif layer == 'bottom_plate':
                nut_pad(b, h, kx, ky, R['left']['nut_pad'])
        if layer == 'bottom_plate':
            for s_, pre in ((('left', ''), ('right', '')) if side == 'panel' else ((side, ''),)):
                rh = R[s_]['reset_hole']; x, y = rh['at']
                if side == 'panel' and s_ == 'right':
                    t = R['panel']['right_xform']; x, y = 2 * t['cxr'] - x + t['cxl'] - t['cxr'], 2 * t['yb'] - y - t['gap']
                npth(b, 'RST' + ('_R' if s_ == 'right' and side == 'panel' else ''), *K(side, x, y), rh['d'])
        if side == 'panel':
            for i, (x, y) in enumerate(pn['mousebites']):
                npth(b, 'MB%d' % (i + 1), *K(side, x, y), R['panel']['mb_drill'])
        if layer == 'top_plate':                              # port labels on the visible face, over the bar strip
            for s_ in (('left', 'right') if side == 'panel' else (side,)):
                for x, lab in R[s_]['ports']:
                    y, rot = PORT_LABEL_Y, 0
                    if side == 'panel' and s_ == 'right':
                        t = R['panel']['right_xform']; x, y = 2 * t['cxr'] - x + t['cxl'] - t['cxr'], 2 * t['yb'] - y - t['gap']; rot = 180
                    tx = text(b, lab, *K(side, x, y), pcbnew.F_SilkS, 1.2)
                    tx.SetTextAngle(pcbnew.EDA_ANGLE(rot, pcbnew.DEGREES_T))
        lab_side = 'left' if side == 'panel' else side
        lx, ly = K(side, *R[lab_side]['label'][layer])
        # top plate: on its underside (B, mirrored); spacer / bottom plate: top face (F), hidden in the stack
        text(b, 'JLCJLCJLCJLC', lx, ly, pcbnew.B_SilkS if layer == 'top_plate' else pcbnew.F_SilkS, 1.0, layer == 'top_plate')
        bb = b.GetBoardEdgesBoundingBox()
        text(b, NOTE[layer] + ' (%s)' % side, ToMM(bb.GetLeft()), ToMM(bb.GetTop()) - 3, pcbnew.Cmts_User, 1.2)
        fn = os.path.join(d, '%s-%s.kicad_pcb' % (name, side))
        b.Save(fn)
        print(fn, '%.1f x %.1f mm' % (ToMM(bb.GetWidth()), ToMM(bb.GetHeight())))
for ext in ('kicad_pcb', 'kicad_pro'):                 # NewBoard's scratch board and the project it creates
    if os.path.exists(os.path.join(OUT, 'tmp.' + ext)):
        os.remove(os.path.join(OUT, 'tmp.' + ext))
