"""Core board rev B: replace the TRRS jack with a protected USB-C "link" port (wired split over UART).

KiCad python:  python3.11 core_usbc.py IN.kicad_pcb OUT.kicad_pcb CHOC_PRETTY KICAD_FP_DIR
 * board widened 7 mm to the right so the two USB-C receptacles are 14.2 mm apart (cable overmolds)
 * J2 USB-C (same part as the main port) on the top edge
 * CC1/CC2: 5.1k pull-downs (R11/R12) -> a charger plugged in by mistake only supplies 5 V (no PD, no sourcing)
 * LINK_DP/LINK_DN (both orientations tied) -> 1k series (R13/R14) -> P0.22 / P1.00 (UART, TX/RX swapped in firmware
   on the peripheral, so both halves use identical hardware)
 * USBLC6-2SC6 (U5) ESD clamp on LINK_DP/LINK_DN referenced to the 3.3 V rail
 * LINK_VBUS -> Schottky D58 -> VBUS rail; main USB VBUS (now USB_VBUS) -> Schottky D59 -> VBUS rail (diode-OR,
   no back-feed into either port); SMF5.0A TVS on both VBUS inputs (D60 link, D61 USB)
 * nRF VBUS (USB detect) now sees only the main port (USB_VBUS), so a charger on the link port never looks like a host
"""
import sys, os, uuid
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I, EDA_ANGLE, DEGREES_T

DX = 7.0           # board widening (mm)
XCUT = 40.0        # everything on Edge.Cuts right of this moves by DX


def V(x, y):
    return VECTOR2I(FromMM(x), FromMM(y))


def renew(fp):
    fp.ResetUuidDirect()
    for p in fp.Pads():
        p.ResetUuidDirect()
    for g in fp.GraphicalItems():
        g.ResetUuidDirect()
    for f in fp.GetFields():
        f.ResetUuidDirect()


def main(inp, out, choc_pretty, kicad_fp):
    b = pcbnew.LoadBoard(inp)
    nets = {}

    def net(name):
        if name is None:
            return None
        n = b.FindNet(name)
        if n is None or n.GetNetCode() <= 0:
            n = pcbnew.NETINFO_ITEM(b, name); b.Add(n)
        return n

    # 1) mounting hole of the widened corner
    fp = b.FindFootprintByReference('TP1')
    p = fp.GetPosition(); fp.SetPosition(VECTOR2I(p.x + FromMM(DX), p.y))
    # zones: stretch anything that ended at the old right edge
    for z in b.Zones():
        if z.GetIsRuleArea():
            continue                    # never move the antenna keep-out
        ol = z.Outline()
        for i in range(ol.TotalVertices()):
            v = ol.CVertex(i)
            if ToMM(v.x) > XCUT:
                ol.SetVertex(i, VECTOR2I(v.x + FromMM(DX), v.y))

    # 2) remove the TRRS jack
    cn1 = b.FindFootprintByReference('CN1')
    b.Remove(cn1)

    # 3) main USB VBUS -> USB_VBUS (and the nRF VBUS-detect pin)
    usb = b.FindFootprintByReference('USB')
    for p in usb.Pads():
        if p.GetNumber() in ('2', '11'):
            p.SetNet(net('USB_VBUS'))
    u1 = b.FindFootprintByReference('U1')
    for p in u1.Pads():
        if p.GetNumber() == '27':
            p.SetNet(net('USB_VBUS'))

    io = pcbnew.PCB_IO_KICAD_SEXPR()
    protos = {
        'USBC': usb,
        'R': b.FindFootprintByReference('R3'),
        'SCH': b.FindFootprintByReference('D57'),
        'TVS': io.FootprintLoad(choc_pretty, 'SOD-123F_L2.8-W1.8-LS3.7-RD'),
        'SOT6': io.FootprintLoad(os.path.join(kicad_fp, 'Package_TO_SOT_SMD.pretty'), 'SOT-23-6'),
    }
    # (ref, proto, x, y, rot, value, {pad: net}, fields)
    R0603 = {'MPN': '0603WAF5101T5E', 'LCSC': 'C23186', 'Manufacturer': 'UNI-ROYAL'}
    R1K = {'MPN': '0603WAF1001T5E', 'LCSC': 'C21190', 'Manufacturer': 'UNI-ROYAL'}
    SCHF = {k: protos['SCH'].GetFieldText(k) for k in ('LCSC', 'MPN', 'Manufacturer', 'Datasheet') if protos['SCH'].HasField(k)}
    USBF = {k: usb.GetFieldText(k) for k in ('LCSC', 'MPN', 'Manufacturer', 'Datasheet') if usb.HasField(k)}
    TVSF = {'MPN': 'SMF5.0A', 'Manufacturer': 'Littelfuse (or equiv. 5 V uni-directional TVS, SOD-123FL)'}
    ESDF = {'MPN': 'USBLC6-2SC6', 'LCSC': 'C7519', 'Manufacturer': 'STMicroelectronics'}
    J2N = {'1': 'GND', '12': 'GND', '13': 'GND', '14': 'GND', '2': 'LINK_VBUS', '11': 'LINK_VBUS',
           '4': 'LINK_CC1', '10': 'LINK_CC2', '6': 'LINK_DP', '8': 'LINK_DP', '5': 'LINK_DN', '7': 'LINK_DN'}
    parts = [
        ('J2', 'USBC', 30.0 + 14.2, 24.0, 180, 'TYPE-C 16PIN 2MD(073)', J2N, USBF),
        ('R11', 'R', 52.60, 33.60, 90, '5.1K', {'1': 'GND', '2': 'LINK_CC1'}, R0603),
        ('R12', 'R', 51.20, 33.60, 90, '5.1K', {'1': 'GND', '2': 'LINK_CC2'}, R0603),
        ('R13', 'R', 39.50, 28.80, 0, '1K', {'1': 'P0.22', '2': 'LINK_DP'}, R1K),
        ('R14', 'R', 42.50, 28.80, 0, '1K', {'1': 'P1.00', '2': 'LINK_DN'}, R1K),
        ('U5', 'SOT6', 52.30, 29.50, 0, 'USBLC6-2SC6', {'1': 'LINK_DP', '6': 'LINK_DP', '3': 'LINK_DN', '4': 'LINK_DN', '2': 'GND', '5': 'NRF_VDD'}, ESDF),
        ('D58', 'SCH', 55.30, 30.90, 90, '1N5819W', {'2': 'LINK_VBUS', '1': 'VBUS'}, SCHF),
        ('D59', 'SCH', 38.10, 23.40, 90, '1N5819W', {'2': 'USB_VBUS', '1': 'VBUS'}, SCHF),
        ('D60', 'TVS', 55.30, 26.20, 90, 'SMF5.0A', {'1': 'LINK_VBUS', '2': 'GND'}, TVSF),
        ('D61', 'TVS', 55.30, 35.60, 90, 'SMF5.0A', {'1': 'USB_VBUS', '2': 'GND'}, TVSF),
    ]
    for ref, pk, x, y, rot, val, pn, fields in parts:
        back = ref.endswith(':B')
        ref = ref.split(':')[0]
        fp = pcbnew.FOOTPRINT(protos[pk])
        renew(fp)
        if fp.IsFlipped():
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetReference(ref); fp.SetValue(val)
        b.Add(fp)                       # attach before flipping (flip needs the board's layer set)
        if back:
            fp.Flip(VECTOR2I(0, 0), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientation(EDA_ANGLE(float(rot), DEGREES_T))
        fp.SetPosition(V(x, y))
        fp.SetFPID(pcbnew.LIB_ID('zx66', str(fp.GetFPID().GetLibItemName())))
        for p in fp.Pads():
            p.SetNet(net(pn.get(p.GetNumber())) if pn.get(p.GetNumber()) else None)
        for k, v in fields.items():
            fp.SetField(k, v)
        for f in fp.GetFields():
            f.SetVisible(False)
            f.SetLayer(pcbnew.F_Fab)
        fp.SetPath(pcbnew.KIID_PATH())
    t = pcbnew.PCB_TEXT(b)
    t.SetText('LINK'); t.SetLayer(pcbnew.F_SilkS); t.SetTextSize(V(1.0, 1.0)); t.SetTextThickness(FromMM(0.15))
    t.SetPosition(V(44.2, 21.2))
    b.Add(t)
    t = pcbnew.PCB_TEXT(b)
    t.SetText('USB'); t.SetLayer(pcbnew.F_SilkS); t.SetTextSize(V(1.0, 1.0)); t.SetTextThickness(FromMM(0.15))
    t.SetPosition(V(30.0, 21.2))
    b.Add(t)
    # hand-made crossover for J2's interleaved data pins (8 D+, 7 D-, 6 D+, 5 D-; pads 0.3 x 1.1 at y=26.38):
    # D+ 8<->6 loop under the connector body + via to B.Cu, D- 7<->5 loop just below the pads.
    jx = 30.0 + 14.2
    def trk(pts, nname, layer=pcbnew.F_Cu, w=0.2):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(FromMM(w)); t.SetLayer(layer); t.SetNet(net(nname))
            b.Add(t)
    trk([(jx - 0.75, 26.38), (jx - 0.75, 25.2), (jx + 0.25, 25.2), (jx + 0.25, 26.38)], 'LINK_DP')
    trk([(jx - 0.75, 25.2), (jx - 1.45, 25.2)], 'LINK_DP')
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(V(jx - 1.45, 25.2)); v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3))
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(net('LINK_DP'))
    b.Add(v)
    trk([(jx - 0.25, 26.38), (jx - 0.25, 27.55), (jx + 0.75, 27.55), (jx + 0.75, 26.38)], 'LINK_DN')
    trk([(jx + 0.75, 27.55), (jx + 0.75, 28.25)], 'LINK_DN')
    gnd = net('GND')
    for (x, y) in ():
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(V(x, y)); v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3))
        v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(gnd)
        b.Add(v)
    # outline last (swig board lists get unreliable after Remove)
    # widen the top of the board only (L-shape): the E73 chip antenna keeps its original board edge (x=50)
    for d in list(b.GetDrawings()):
        if d.GetLayer() == pcbnew.Edge_Cuts and d.GetClass() == 'PCB_SHAPE':
            b.Remove(d)
    import math
    def eline(a, c):
        sh = pcbnew.PCB_SHAPE(b); sh.SetShape(pcbnew.SHAPE_T_SEGMENT)
        sh.SetStart(V(*a)); sh.SetEnd(V(*c)); sh.SetLayer(pcbnew.Edge_Cuts); sh.SetWidth(FromMM(0.1)); b.Add(sh)
    def earc(a, m, c):
        sh = pcbnew.PCB_SHAPE(b); sh.SetShape(pcbnew.SHAPE_T_ARC)
        sh.SetArcGeometry(V(*a), V(*m), V(*c)); sh.SetLayer(pcbnew.Edge_Cuts); sh.SetWidth(FromMM(0.1)); b.Add(sh)
    r2 = math.sqrt(0.5)
    W = 50.0 + DX
    eline((23, 20), (W - 3, 20))
    earc((W - 3, 20), (W - 3 + 3 * r2, 23 - 3 * r2), (W, 23))
    eline((W, 23), (W, 37))
    earc((W, 37), (W - 2 + 2 * r2, 37 + 2 * r2), (W - 2, 39))
    eline((W - 2, 39), (52, 39))
    earc((52, 39), (52 - 2 * r2, 41 - 2 * r2), (50, 41))
    eline((50, 41), (50, 62))
    earc((50, 62), (47 + 3 * r2, 62 + 3 * r2), (47, 65))
    eline((47, 65), (23, 65))
    earc((23, 65), (23 - 3 * r2, 62 + 3 * r2), (20, 62))
    eline((20, 62), (20, 23))
    earc((20, 23), (23 - 3 * r2, 23 - 3 * r2), (23, 20))
    b.Save(out)
    print('core rev B placed ->', out)


if __name__ == '__main__':
    main(*sys.argv[1:5])
