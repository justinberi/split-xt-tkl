"""Split TKL core bars: one placement per half, mirrored, so that on both halves the order from the inside edge
(the split) is J102 link USB-C, J101 main USB-C, E73 module, status LEDs, power switch, with the battery beyond.

KiCad python:  python3.11 bar_pcb.py left|right CORE-BAR.net OUT.kicad_pcb REVIEW12_BAR.kicad_pcb ZX66CORE_PRETTY

Starts from the routed review-12 bar (its footprints, 3D models and placement; tracks are not copied):
* right bar (inside edge = its left end): the two USB-C groups (x < 32) are mirrored as a block, so J102 comes first
  and J101 sits next to the module; everything else stays where review 12 put it.
* left bar: every review-12 group moves as a block (USB-C pair +60 mm: J102 ends up at the inside edge; module
  cluster +9 mm; charger / regulator group -28.5 mm); only the LED / switch group is mirrored (switch at the outer end).
Mirrored 2-pin parts (R, C, D) turn to 180 - angle, so each pin keeps facing the same neighbour as on the
routed review-12 bar; ICs, connectors, the switch and the side-view LEDs keep their rotation (the USB-C mouths,
the switch lever, the LED lenses and the antenna face the top edge).  New parts: Q103 (power P-FET) and R121 (its gate pull-up) next to the switch.
All parts on the back (B.Cu), as before; the SWD pads on top.  The bar is then routed by bar_build.sh.
"""
import os, sys, re, json, math
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, T)
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I
import netcmp

BX, BY = 20.0, 20.0
L, H = 92.0, 22.0
VIA_Y = 21.2
MODULE = {'U101', 'Y101', 'C106', 'C107', 'TP101', 'TP102', 'TP103', 'TP104'}
SHIFT = 41.5 - (L - 41.5)            # the module cluster moves by -SHIFT (= +9 mm) on the left bar
NEW = {'Q103': ('Q102', (83.0, 8.0, 0)), 'R121': ('R104', (79.4, 8.0, 90))}
IFACE_R = {'ROW0': 32.0, 'ROW1': 33.0, 'ROW2': 34.0, 'ROW3': 35.0, 'COL1': 36.0,
           'ROW5': 39.0, 'COL7': 40.0, 'P0.08': 41.0, 'COL6': 42.0,
           'COL5': 53.5, 'COL4': 54.5, 'COL3': 55.5, 'ROW4': 56.5, 'COL0': 57.5, 'COL2': 58.5,
           'VCC33': 59.6, 'RGB_OUT': 60.7, 'VCC_RGB': 61.9}
POWER_IFACE = {'VCC33', 'RGB_OUT', 'VCC_RGB'}       # from the charger / regulator group: mirrored with it
BIG_VIA = {'VCC_RGB'}
KEEPOUT_R = (34.0, -0.5, 49.0, 3.1)
WIDTH = {'/core/USB_VBUS_IN': 0.5, '/core/LINK_VBUS_IN': 0.5, '/core/USB_VBUS': 0.5, '/core/LINK_VBUS': 0.5,
         '/core/LINK_SRC': 0.5, '/core/VBUS': 0.5, 'VCC_RGB': 0.5, '/core/LDO_IN': 0.4, '/core/VBAT': 0.5,
         '/core/BAT_RAW': 0.5}
FIRST = ['/core/P0.00', '/core/P0.01',
         '/core/P0.20', '/core/P0.22', '/core/P1.00', '/core/SWD', '/core/SWC', '/core/P0.03',
         '/core/BATTERY_PIN', '/core/VBAT_DIV', '/core/LED_R', '/core/PWR_GATE',
         'ROW5', 'P0.08', 'COL7', 'COL6', 'ROW4', 'COL3', 'COL4', 'COL5', 'COL0', 'COL2',
         'COL1', 'ROW3', 'ROW2', 'ROW1', 'ROW0',
         '/core/D+', '/core/D-', '/core/LINK_DP', '/core/LINK_DN',
         '/core/USB_VBUS_IN', '/core/LINK_VBUS_IN', '/core/USB_VBUS', '/core/LINK_VBUS', '/core/LINK_SRC', '/core/VBUS',
         '/core/BAT_RAW', '/core/VBAT', '/core/LDO_IN', 'VCC33', 'VCC_RGB', 'RGB_OUT']
# left bar: shift of the charger / regulator group (review-12 x 32..68) towards the outer end; -28.5 leaves the strip
# left of the module free for ROW0-3 / COL1 (with -26 the LDO and its capacitors crowded it).
PWR_DX_L = -28.5
# left bar: the module's right-column signals drop to a 0.8 mm pitch via row just right of the crystal, instead of
# x + 9 (62.5-67.5), which would run them through the J101 / eFuse cluster (same order as on the right bar).
IFACE_L_OVERRIDE = {'COL5': 58.7, 'COL4': 59.5, 'COL3': 60.3, 'ROW4': 61.1, 'COL0': 61.9, 'COL2': 62.7}
# per-side placement overrides (bar x, y, angle).  Left: the battery divider in chain order BAT_RAW -R106- VBAT_DIV
# -R107- BATTERY_PIN -R108- GND, each link a straight hop (the review-12 order R107 R106 R108 made BATTERY_PIN squeeze
# between R106's pads).
OVERRIDE = {'left': {'R106': (52.3 + PWR_DX_L - 1.7, 3.2, 90), 'R107': (52.3 + PWR_DX_L, 3.2, 270),
                     'LED102': (19.0, 10.0, 0),
                     # SWD test pads beside the module (same 2.8 mm grid and pattern as on the right bar: VDD SWCLK /
                     # SWDIO GND): above the module they were boxed in by the USB corridors; here VDD is by the LDO
                     'TP101': (35.6, 3.0, 0), 'TP103': (38.4, 3.0, 0), 'TP102': (35.6, 5.8, 0), 'TP104': (38.4, 5.8, 0)},
            'right': {}}
# per-side nets routed early (override with BAR_EARLY=net,net,...)
EARLY = {'left': '', 'right': '/core/USB_VBUS'}
# hand corridors (net, bar-coordinate points on F.Cu with a via at each end, width, B.Cu stubs from module pads).
# Left bar: the module's USB pins (D+ 31, D- 29, VBUS sense 27) face the outer end while J101 / U106 are at the
# inside end, and the 5 V VBUS feed runs from the USB diodes to the charger / LDO group on the other side of the
# module, so these cross under the module (E73 on the back: F.Cu under it is free below the antenna keep-out).
# The module-side vias sit on the inner end of the pin pads (x 45.1, as the router does on the right bar), so the
# strip left of the module stays free for ROW0-3 / COL1 running down to their interface vias.  VBUS comes down at
# x 64.5, between D-'s via and the ESD chip U106, so U106's ground via stays on the main pour.
CORRIDORS = {
    'left': [('/core/D+', [(45.1, 11.57), (61.97, 11.57), (62.4, 12.0)], 0.25, '31'),
             ('/core/D-', [(45.1, 12.84), (63.44, 12.84), (63.6, 13.0)], 0.25, '29'),
             ('/core/USB_VBUS', [(45.1, 14.11), (60.4, 14.11), (61.4, 15.11), (61.4, 16.7)], 0.5, '27'),
             ('/core/VBUS', [(34.1, 10.0), (34.7, 10.6), (64.0, 10.6), (64.5, 11.1), (64.5, 16.75)], 0.5, None)],
    'right': []}
# hand GND stubs (ref, pad, dx, dy) as on the review-12 bar; dx flips for a mirrored (turned) 2-pin part
GND_STUBS = [('R109', '1', 0, 1.1), ('C105', '2', 1.0, 0), ('R117', '2', 0, -1.0), ('R118', '2', 0, -1.0),
             ('U101', '5', 1.3, 0), ('R104', '2', 0, 1.0), ('U101', '24', 0, -1.05), ('U101', '21', 0, -1.22)]
EDGE_PARTS = {'LED101', 'LED103', 'J103'}      # keep their rotation (lens towards the edge; pad marks)
USB_C_MODEL_DY = 1.3      # review 12: the GCT USB4105 model sat 1.3 mm behind the footprint's body outline


def V(x, y):
    return VECTOR2I(FromMM(BX + x), FromMM(BY + y))


class Side:
    """Where each review-12 part goes.  Groups (review-12 bar x): USB-C pair x < 32 | module cluster | power group
    32..68 | LED / switch group x >= 68 (+ the new Q103 / R121).
    right bar: the USB-C pair mirrored as a block (J102 first), the rest unchanged.
    left bar:  USB-C pair moved +60 mm as a block (J101 then J102 towards the right end = the inside edge), module
               +9 mm, power group -28.5 mm, LED / switch group mirrored (switch at the left end = the outer edge)."""
    def __init__(self, side):
        self.side = side

    def group(self, ref, x0):
        if ref in MODULE:
            return 'mod'
        if x0 < 32.0:
            return 'usb'
        return 'pwr' if x0 < 68.0 else 'led'

    def mirrored(self, ref, x0):
        g = self.group(ref, x0)
        return g == 'usb' if self.side == 'right' else g == 'led'

    def x(self, ref, x0):
        g = self.group(ref, x0)
        if self.side == 'right':
            return 32.0 - x0 if g == 'usb' else x0
        return {'usb': x0 + 60.0, 'mod': x0 - SHIFT, 'pwr': x0 + PWR_DX_L, 'led': L - x0}[g]

    def iface(self):
        if self.side == 'right':
            return dict(IFACE_R)
        out = {n: (x + PWR_DX_L if n in POWER_IFACE else x - SHIFT) for n, x in IFACE_R.items()}
        out.update(IFACE_L_OVERRIDE)
        return out

    def keepout(self):
        x1, y1, x2, y2 = KEEPOUT_R
        return (x1, y1, x2, y2) if self.side == 'right' else (x1 - SHIFT, y1, x2 - SHIFT, y2)


def comp_info(netfile):
    tree = netcmp.sexp_parse(open(netfile, encoding='utf-8').read())
    out = {}
    for node in tree:
        if isinstance(node, list) and node and node[0] == 'components':
            for c in node[1:]:
                d = {x[0]: x for x in c if isinstance(x, list)}
                ref = d['ref'][1]
                sp = [x for x in d['sheetpath'] if isinstance(x, list) and x[0] == 'tstamps'][0][1]
                fields = {}
                if 'fields' in d:
                    for fl in d['fields'][1:]:
                        if isinstance(fl, list) and fl and fl[0] == 'field':
                            nm = [x for x in fl if isinstance(x, list) and x[0] == 'name'][0][1]
                            val = fl[-1] if isinstance(fl[-1], str) else ''
                            fields[nm] = val
                out[ref] = dict(path=sp + d['tstamps'][1], value=d['value'][1], fields=fields,
                                footprint=d['footprint'][1] if 'footprint' in d else '')
    return out


def main(side, netfile, out, src_pcb, pretty):
    sd = Side(side)
    src = pcbnew.LoadBoard(src_pcb)
    b = pcbnew.BOARD()
    io = pcbnew.PCB_IO_KICAD_SEXPR()
    base = {}                      # ref -> (x, y, angle) on the review-12 bar
    protos = {}
    for fp in src.GetFootprints():
        r = fp.GetReference()
        p = fp.GetPosition()
        base[r] = (ToMM(p.x) - BX, ToMM(p.y) - BY, fp.GetOrientationDegrees())
        protos[r] = fp
    info = comp_info(netfile)
    nets = netcmp.kicad_net(netfile)
    pin2 = {p: n for n, ps in nets.items() for p in ps}
    ni = {}
    for n in nets:
        x = pcbnew.NETINFO_ITEM(b, n); b.Add(x); ni[n] = x
    place = {}
    fps = {}
    for r in sorted(info):
        if r in NEW:
            proto_ref, (x0, y0, a0) = NEW[r]
            fp = pcbnew.FOOTPRINT(protos[proto_ref])
        elif r in ('LED101', 'LED103'):          # the corrected side-view LED footprint from the library
            fp = io.FootprintLoad(pretty, 'LED_LiteOn_LTST-S270')
            fp.SetFPIDAsString('zx66core:LED_LiteOn_LTST-S270')
            x0, y0, a0 = base[r]
        else:
            fp = pcbnew.FOOTPRINT(protos[r])
            x0, y0, a0 = base[r]
        b.Add(fp)
        fp.SetReference(r)
        ci = info[r]
        fp.SetValue(ci['value'])
        for k, v in ci['fields'].items():
            if k in ('Footprint', 'Reference', 'Value', 'Description'):
                continue
            fp.SetField(k, v)
            fl = fp.GetField(k)
            if fl:
                fl.SetVisible(False)
        fp.SetPath(pcbnew.KIID_PATH(ci['path']))
        for p in fp.Pads():
            k = (r, p.GetNumber())
            if k in pin2:
                p.SetNet(ni[pin2[k]])
            else:
                p.SetNetCode(0)
        for m in fp.Models():
            m.m_Filename = m.m_Filename.replace('LTST-S270_box_1.65x1.15x1.2', 'LTST-S270_box_1.65x1.15x0.6')
            if 'USB_C_Receptacle_GCT_USB4105' in m.m_Filename:
                m.m_Offset = pcbnew.VECTOR3D(0, USB_C_MODEL_DY, 0)
            if 'HS_CPG135001S30' in m.m_Filename:
                m.m_Offset = pcbnew.VECTOR3D(m.m_Offset.x, m.m_Offset.y, 0)
        on_top = r.startswith('TP')
        if fp.IsFlipped() == on_top:
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        mir = sd.mirrored(r, x0)
        two_pin = (len({p.GetNumber() for p in fp.Pads() if p.GetNumber()}) == 2 and r not in EDGE_PARTS) or r in ('U107', 'U108')
        if mir and two_pin:         # 2-pin parts (and the eFuses) turn with the mirror: pins keep facing the same neighbours
            a0 = (180 - a0) % 360
        xn = sd.x(r, x0)
        if r in OVERRIDE[side]:
            xn, y0, a0 = OVERRIDE[side][r]
        fp.SetOrientationDegrees(a0)
        fp.SetPosition(V(xn, y0))
        place[r] = (xn, y0, mir and two_pin)
        fps[r] = fp
    missing = sorted(set(info) - set(fps))
    print('%s bar: %d footprints, missing %s' % (side, len(fps), missing))
    # side-view LEDs: lens (0.2 mm Fab line) towards the top edge; anode pad 1 on the LED_R / VBUS net
    for r in ('LED101', 'LED103'):
        f = fps[r]
        ly = [ToMM(g.GetStart().y) for g in f.GraphicalItems() if g.GetClass() == 'PCB_SHAPE' and g.GetWidth() == FromMM(0.2)]
        assert ly and ly[0] < ToMM(f.GetPosition().y), (r, 'lens not towards the top edge')
    # TP labels beside the 2 x 2 pad block
    tpx = sum(place['TP10%d' % i][0] for i in range(1, 5)) / 4
    for i in range(1, 5):
        f = fps['TP10%d' % i]; x, y = place['TP10%d' % i][:2]
        vt = f.Value(); left = x < tpx
        vt.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT if left else pcbnew.GR_TEXT_H_ALIGN_LEFT)
        vt.SetTextAngleDegrees(0)
        vt.SetPosition(V(x - 1.0 if left else x + 1.0, y))
    for r in ('LED101', 'LED103'):           # reference text under the resistor below each LED
        x = place[r][0]; other = place['LED101' if r == 'LED103' else 'LED103'][0]
        fps[r].Reference().SetPosition(V(x + (1.3 if x > other else -1.3), 5.0))
    outline(b)
    extras(b, ni, sd, fps, place)
    b.Save(out)
    return b, sd, fps


def outline(b, r=1.0):
    for lay in (pcbnew.Edge_Cuts, pcbnew.User_1):
        segs = [((r, 0), (L - r, 0)), ((L, r), (L, H - r)), ((L - r, H), (r, H)), ((0, H - r), (0, r))]
        for a, c in segs:
            s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(lay); s.SetWidth(FromMM(0.1))
            s.SetStart(V(*a)); s.SetEnd(V(*c)); b.Add(s)
        k = r * (1 - 1 / math.sqrt(2))
        for a, m, c in (((0, r), (k, k), (r, 0)), ((L - r, 0), (L - k, k), (L, r)),
                        ((L, H - r), (L - k, H - k), (L - r, H)), ((r, H), (k, H - k), (0, H - r))):
            s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetLayer(lay); s.SetWidth(FromMM(0.1))
            s.SetArcGeometry(V(*a), V(*m), V(*c)); b.Add(s)


def text(b, s, x, y, layer=pcbnew.B_SilkS, size=1.0, just=pcbnew.GR_TEXT_H_ALIGN_CENTER):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(layer)
    t.SetMirrored(layer == pcbnew.B_SilkS)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size))); t.SetTextThickness(FromMM(0.15))
    t.SetHorizJustify(just); t.SetPosition(V(x, y)); b.Add(t)
    return t


def extras(b, ni, sd, fps, place):
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    z.SetZoneName('ANTENNA')
    x1, y1, x2, y2 = sd.keepout()
    ol = z.Outline(); ol.NewOutline()
    for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
        ol.Append(FromMM(BX + x), FromMM(BY + y))
    b.Add(z)
    for net, x in sd.iface().items():
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(V(x, VIA_Y))
        d, dr = (0.8, 0.4) if net in BIG_VIA else (0.6, 0.3)
        v.SetWidth(FromMM(d)); v.SetDrill(FromMM(dr))
        v.SetNet(ni[net]); v.SetLocked(True)
        b.Add(v)
    gnd = ni['GND']

    def trk(a, c, n, w=0.25, layer=pcbnew.B_Cu):
        t = pcbnew.PCB_TRACK(b); t.SetStart(a); t.SetEnd(c); t.SetWidth(FromMM(w)); t.SetLayer(layer); t.SetNet(n); b.Add(t)
        return t

    def via(pos, n):
        v = pcbnew.PCB_VIA(b); v.SetPosition(pos); v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3)); v.SetNet(n); b.Add(v)
        return v

    for ref in ('U105', 'U106', 'U110', 'U102', 'U103', 'U109'):      # GND via in the body, stub from pin 2
        e = fps[ref]
        c, p2 = e.GetPosition(), e.FindPadByNumber('2').GetPosition()
        trk(p2, c, gnd); via(c, gnd)
    via(fps['TP104'].GetPosition(), gnd)      # GND test pad on top: via in the (test) pad
    u1 = fps['U101']
    for pn in ('19', '23', '17', '15'):
        pd = u1.FindPadByNumber(pn); pp = pd.GetPosition()
        q = VECTOR2I(pp.x, pp.y - FromMM(1.22))
        trk(pp, q, pd.GetNet()); via(q, pd.GetNet())
    for ref, pn, dx, dy in GND_STUBS:
        if place[ref][2]:
            dx = -dx
        pp = fps[ref].FindPadByNumber(pn).GetPosition()
        q = VECTOR2I(pp.x + FromMM(dx), pp.y + FromMM(dy))
        trk(pp, q, gnd); via(q, gnd)
    for ref in ('U107', 'U108'):
        e = fps[ref]
        c = e.GetPosition()
        for pn in ('1', '2', '4', '6'):
            pd = e.FindPadByNumber(pn); pp = pd.GetPosition()
            dx, dy = pp.x - c.x, pp.y - c.y
            u = (1 if dx > 0 else -1, 0) if abs(dx) >= abs(dy) else (0, 1 if dy > 0 else -1)
            ln = 0.55
            if pn in ('1', '6'):
                u = (0, 1 if dy > 0 else -1)
                ln = 0.8
            trk(pp, VECTOR2I(pp.x + FromMM(ln) * u[0], pp.y + FromMM(ln) * u[1]), pd.GetNet())
        trk(e.FindPadByNumber('5').GetPosition(), c, gnd); via(c, gnd)
    for ref, r in (('U107', 'R117'), ('U108', 'R118')):   # ILIM: straight to its resistor when they line up
        p2, p1 = fps[ref].FindPadByNumber('2').GetPosition(), fps[r].FindPadByNumber('1').GetPosition()
        c = fps[ref].GetPosition()
        facing = (p2.x - c.x) * (p1.x - p2.x) > 0          # pad 2 on the resistor's side of the eFuse
        if facing and abs(p2.y - p1.y) < FromMM(0.01) and abs(p2.x - p1.x) < FromMM(4.0):
            trk(p2, p1, fps[ref].FindPadByNumber('2').GetNet())
    for net, pts, w, pad in CORRIDORS[sd.side]:
        n_ = ni[net]
        made = [trk(V(*a_), V(*c_), n_, w, pcbnew.F_Cu) for a_, c_ in zip(pts, pts[1:])]
        made += [via(V(*pts[0]), n_), via(V(*pts[-1]), n_)]
        if pad:
            made.append(trk(fps['U101'].FindPadByNumber(pad).GetPosition(), V(*pts[0]), n_, min(w, 0.3)))
        for it in made:               # locked: repair passes rip only unlocked copper
            it.SetLocked(True)
    for ref in ('J101', 'J102'):
        j = fps[ref]
        pp = {n_: j.FindPadByNumber(n_).GetPosition() for n_ in ('5', '6', '7', '8')}
        up, dn = FromMM(1.18), FromMM(1.17)
        for a_, c_, dy in (('5', '7', -up), ('6', '8', dn)):
            A, C = pp[a_], pp[c_]
            A2, C2 = VECTOR2I(A.x, A.y + dy), VECTOR2I(C.x, C.y + dy)
            n_ = j.FindPadByNumber(a_).GetNet()
            trk(A, A2, n_, 0.2); trk(A2, C2, n_, 0.2); trk(C2, C, n_, 0.2)
            if dy < 0:
                trk(A, VECTOR2I(A.x, A.y + FromMM(1.65)), n_, 0.2)
        for sig, tab in (('1', '13'), ('12', '14')):
            sp = j.FindPadByNumber(sig).GetPosition()
            front = max([q.GetPosition() for q in j.Pads() if q.GetNumber() == tab], key=lambda q: q.y)
            trk(sp, front, gnd)
        for tab in ('13', '14'):     # front shell tab to rear tab (keeps the router's CC traces from fencing the
            ps = sorted([q.GetPosition() for q in j.Pads() if q.GetNumber() == tab], key=lambda q: q.y)  # GND pins in)
            if len(ps) >= 2:
                trk(ps[0], ps[-1], gnd, 0.5, pcbnew.F_Cu)
    for layer, name in ((pcbnew.F_Cu, 'GND_F'), (pcbnew.B_Cu, 'GND_B')):
        z = pcbnew.ZONE(b)
        ls = pcbnew.LSET(); ls.AddLayer(layer); z.SetLayerSet(ls)
        z.SetNet(gnd); z.SetZoneName(name)
        ol = z.Outline(); ol.NewOutline()
        for x, y in ((-0.5, -0.5), (L + 0.5, -0.5), (L + 0.5, H + 0.5), (-0.5, H + 0.5)):
            ol.Append(FromMM(BX + x), FromMM(BY + y))
        z.SetMinThickness(FromMM(0.2)); z.SetLocalClearance(FromMM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(FromMM(0.3)); z.SetThermalReliefSpokeWidth(FromMM(0.3))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        b.Add(z)
    # power switch: "ON" on the pin-1 side (C&K PCM12: actuator towards pin 1 = pins 1-2 closed = gate to GND)
    sw = fps['SW101']
    p1 = ToMM(sw.FindPadByNumber('1').GetPosition().x) - BX
    p3 = ToMM(sw.FindPadByNumber('3').GetPosition().x) - BX
    xs, ys = place['SW101'][:2]
    s = (1 if p1 > p3 else -1)
    # the text is mirrored (read from the back), where top-view +x is on the reader's left
    tx = xs + s * 2.6
    if abs(tx - (ToMM(fps['Q103'].GetPosition().x) - BX)) < 3.0:      # keep clear of the gate FET's silk / pads
        tx = xs
    text(b, ('< ON' if s > 0 else 'ON >'), tx, ys + 5.2, size=0.9)
    # pad 1 = BAT- (GND), pad 2 = BAT+; mirrored text: top-view -x is on the reader's right
    p1x, p2x = (ToMM(fps['J103'].FindPadByNumber(n).GetPosition().x) for n in ('1', '2'))
    if abs(p1x - p2x) > 0.1:            # side by side; stacked pads (J103 at 90 deg) carry the footprint's own marks
        text(b, 'BAT+ BAT-' if p1x < p2x else 'BAT- BAT+', place['J103'][0], place['J103'][1] + 3.4, size=0.8)


def plan(netfile, path, b, sd):
    allnets = netcmp.kicad_net(netfile)
    iface = sd.iface()
    nets = [n for n in allnets if n != 'GND' and len(allnets[n]) + (1 if n in iface else 0) >= 2]
    first = list(FIRST)
    early = [n for n in os.environ.get('BAR_EARLY', EARLY.get(sd.side, '')).split(',') if n]
    for n in reversed(early):     # nets that must cross a crowded area: routed right after the module's own nets
        first.remove(n); first.insert(first.index('/core/P0.03') + 1, n)
    order = [n for n in first if n in nets] + sorted(n for n in nets if n not in first)
    nogo = []
    for fp in b.GetFootprints():
        if 'WSON' in str(fp.GetFPID().GetLibItemName()):
            c = fp.GetPosition()
            nogo.append(['F.Cu', ToMM(c.x) - 1.15, ToMM(c.y) - 1.15, ToMM(c.x) + 1.15, ToMM(c.y) + 1.15])
            for pn in ('1', '3', '5', '6'):
                q = fp.FindPadByNumber(pn).GetPosition()
                sx = 1 if q.x > c.x else -1
                qx, qy = ToMM(q.x), ToMM(q.y)
                xa, xb = sorted((qx + sx * 0.22, qx + sx * 0.6))
                nogo.append(['B.Cu', xa, qy - 0.28, xb, qy + 0.28])
    x1, y1, x2, y2 = sd.keepout()
    for lay in ('F.Cu', 'B.Cu'):
        nogo.append([lay, BX + x1 - 0.3, BY + y1, BX + x2 + 0.3, BY + y2 + 0.3])
    json.dump({'rip': [], 'route': order, 'connect': {}, 'width': WIDTH, 'nogo': nogo}, open(path, 'w'), indent=1)

    def pad(ref, pn):
        return b.FindFootprintByReference(ref).FindPadByNumber(pn).m_Uuid.AsString()
    pairs = [['GND', pad('C107', '1'), pad('U101', '21')], ['GND', pad('C106', '1'), pad('C107', '1')]]
    json.dump({'rip': [], 'route': [], 'connect': {}, 'pairs': pairs, 'width': WIDTH, 'nogo': nogo},
              open(os.path.join(os.path.dirname(path), 'gnd_first.json'), 'w'), indent=1)
    return order


def overlaps(b):
    boxes = []
    for fp in b.GetFootprints():
        c = fp.GetCourtyard(pcbnew.F_CrtYd if fp.GetLayer() == pcbnew.F_Cu else pcbnew.B_CrtYd)
        bb = c.BBox() if not c.IsEmpty() else fp.GetBoundingBox(False)
        boxes.append((fp.GetReference() + ('@B' if fp.IsFlipped() else ''), ToMM(bb.GetLeft()) - BX, ToMM(bb.GetTop()) - BY,
                      ToMM(bb.GetRight()) - BX, ToMM(bb.GetBottom()) - BY))
    bad = []
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, c = boxes[i], boxes[j]
            if a[0].endswith('@B') != c[0].endswith('@B'):
                continue
            if a[1] < c[3] and c[1] < a[3] and a[2] < c[4] and c[2] < a[4]:
                bad.append((a[0], c[0]))
    out = [(r, round(x1, 2), round(y1, 2), round(x2, 2), round(y2, 2)) for r, x1, y1, x2, y2 in boxes
           if x1 < 0 or y1 < -1.3 or x2 > L or y2 > H]
    return bad, out


if __name__ == '__main__':
    side, netfile, out, src, pretty = sys.argv[1:6]
    b, sd, fps = main(side, netfile, out, src, pretty)
    print('route order:', len(plan(netfile, os.path.join(os.path.dirname(os.path.abspath(out)), 'plan.json'), b, sd)), 'nets')
    bad, outside = overlaps(b)
    print('courtyard overlaps:', bad)
    print('outside bar:', outside)
