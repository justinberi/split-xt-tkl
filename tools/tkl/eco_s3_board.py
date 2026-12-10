"""Split TKL review 26 board ECO on a core-bar master: U101 E73-2G4M08S1C -> ESP32-S3-MINI-1-N8 (schematic:
eco_s3_sch.py).

KiCad python:  python3.11 eco_s3_board.py BOARD.kicad_pcb left|right NETLIST.net
(NETLIST: kicad-cli sch export netlist of the bar project, after eco_s3_sch.py.)  Then incroute.py BOARD
BOARD.s3plan.json and bar_reroute.sh.

* The module: on B, antenna to the board's top edge, its top 0.5 mm inside the half's edge (half y 19.35; module
  y 19.85..40.35, courtyard 19.55..40.65), x centred where the E73 was (left 70.5, right 61.5 bar mm) so the gaps to
  the USB-C port and the interface-via row stay as they were.  It keeps U101's schematic link.
* Removed: E73, Y101, C106, C107; every track from an E73 pad back to the first junction, pad or locked (interface)
  via; the crystal nets; all copper of other nets on B.Cu or vias inside the module courtyard, and any copper in the
  new antenna keep-out; no_sliver_0 (a fill keep-out kill_strips.py made for the E73's routing).
* ANTENNA rule area (no tracks / vias / fill, both layers): the module's antenna (Espressif: 15.4 x 5.05 mm from its
  top end, no copper on any layer) plus 0.5 mm each side and down to 0.25 mm short of the top GND pad row, up past the
  board edge.  The footprint's own keep-out (the antenna outline) comes with it.
* New parts (cloned schematic symbols; footprints from the project library), bar mm:
    EN RC  R125 10K / C117 1uF beside pin 45 (EN), SW103 BOOT 2.9 mm below SW102 (a second pin hole in the case);
    3V3    C119 100nF at pin 3, C118 22uF (left: above it; right: lower, R104 is in the way);
    C120   100nF on BATTERY_PIN at pin 5 (IO1);
    R126 / R127  VBUS sense divider: left by pin 6 (IO2, near USB_VBUS); right by J101 / R115 (USB_VBUS), its
                 VBUS_SENSE runs to pin 6.
* Right bar: the test pads TP101-TP104 sat on F.Cu where the S3's antenna keep-out now ends: down 1.8 mm, under the
  module body (F.Cu there is ordinary copper).  Left: they're clear already.
Writes BOARD.s3plan.json (incroute: route every net that touches the module, the new parts or the moved pads).
"""
import sys, os, json, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I
import netcmp, renamenets

PCB, SIDE, NET = sys.argv[1:4]
LIB = os.path.join(os.path.dirname(os.path.abspath(PCB)), '..', 'lib', 'zx66core.pretty')
b = pcbnew.LoadBoard(PCB)
old = b.FindFootprintByReference('U101')
if old.GetFPIDAsString() == 'zx66core:ESP32-S3-MINI-1':
    print(PCB, 'already done'); sys.exit()
CX = {'left': 70.5, 'right': 61.5}[SIDE]
CY = 19.85 + 12.8                                         # module top 19.85; footprint origin 12.8 below it
sch = netcmp.kicad_net(NET)
pin2 = {p: n for n, ps in sch.items() for p in ps}
P = lambda x, y: VECTOR2I(FromMM(x), FromMM(y))
mm = lambda v: (ToMM(v.x), ToMM(v.y))


def net(name):
    n = b.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, name); b.Add(n)
    return n


# ---------------------------------------------------------------- 1. what goes
REMOVE = {}                                               # id -> item (SWIG: remove everything just before Save)
tracks = list(b.GetTracks())
def gone(t):
    REMOVE[t.m_Uuid.AsString()] = t
def alive(t):
    return t.m_Uuid.AsString() not in REMOVE


def chain_from(pad, keep_pads):
    """remove the copper from a pad back to the first junction / other pad / locked via"""
    n = pad.GetNetname()
    if not n or n == 'GND':
        return
    mine = [t for t in tracks if t.GetNetname() == n]
    def at(pt, t):
        if t.GetClass() == 'PCB_VIA':
            return (t.GetPosition() - pt).EuclideanNorm() < FromMM(0.01)
        return (t.GetStart() - pt).EuclideanNorm() < FromMM(0.01) or (t.GetEnd() - pt).EuclideanNorm() < FromMM(0.01)
    def on_other_pad(pt):
        return any(p.GetNetname() == n and p.HitTest(pt) for p in keep_pads)
    def mid_hit(pt, skip):
        for t in mine:
            if t is skip or not alive(t) or t.GetClass() == 'PCB_VIA':
                continue
            if not at(pt, t) and pcbnew.SEG(t.GetStart(), t.GetEnd()).Distance(pt) < t.GetWidth() // 2:
                return True
        return False
    def other(t, pt):
        return t.GetEnd() if (t.GetStart() - pt).EuclideanNorm() < FromMM(0.01) else t.GetStart()
    front = []
    for t in mine:
        if not alive(t):
            continue
        if t.GetClass() == 'PCB_VIA':
            if pad.HitTest(t.GetPosition()) and not t.IsLocked():
                gone(t); front.append((t.GetPosition(), t))
        else:
            for e in (t.GetStart(), t.GetEnd()):
                if pad.HitTest(e):
                    gone(t); front.append((other(t, e), t)); break
    while front:
        pt, came = front.pop()
        if on_other_pad(pt) or (pad.HitTest(pt) and came.GetClass() != "PCB_VIA") or mid_hit(pt, came):
            continue
        nxt = [t for t in mine if alive(t) and at(pt, t)]
        vias = [t for t in nxt if t.GetClass() == 'PCB_VIA']
        segs = [t for t in nxt if t.GetClass() != 'PCB_VIA']
        if any(v.IsLocked() for v in vias) or len(vias) > 1 or len(segs) > 1:
            continue                                       # interface via or junction: stop
        for v in vias:
            gone(v)
        for t in segs:
            gone(t); front.append((other(t, pt), t))

DEAD = ['U101', 'Y101', 'C106', 'C107']
dead_fps = [b.FindFootprintByReference(r) for r in DEAD]
keep_pads = [p for f in b.GetFootprints() if f.GetReference() not in DEAD for p in f.Pads()]
for f in dead_fps:
    for p in f.Pads():
        chain_from(p, keep_pads)
for t in tracks:                                          # the crystal nets: nothing else on them
    if t.GetNetname() in ('/core/P0.00', '/core/P0.01'):
        gone(t)
TPMOVE = {'right': 1.8}.get(SIDE, 0.0)
if TPMOVE:
    tps = [b.FindFootprintByReference('TP10%d' % k) for k in (1, 2, 3, 4)]
    tp_pads = [p for f in tps for p in f.Pads()]
    for f in tps:
        for p in f.Pads():
            if p.GetNetname() != 'GND':
                chain_from(p, [q for q in keep_pads if q not in tp_pads])
    for t in tracks:                                      # TP104's via in pad and GND stubs move / go with it
        if t.GetNetname() == 'GND' and any(p.HitTest(t.GetPosition() if t.GetClass() == 'PCB_VIA' else t.GetStart()) or
                                           (t.GetClass() != 'PCB_VIA' and p.HitTest(t.GetEnd())) for p in tp_pads):
            if t.GetClass() == 'PCB_VIA':
                t.SetPosition(t.GetPosition() + P(0, TPMOVE))
            else:
                gone(t)
    for f in tps:
        f.SetPosition(f.GetPosition() + P(0, TPMOVE))

# right bar: R104 (TP4054 PROG) stood where C119 now goes on pin 3's lane: 1.7 mm up and 0.3 mm out
MOVED = []
if SIDE == 'right':
    r104 = b.FindFootprintByReference('R104')
    for p in r104.Pads():
        chain_from(p, [q for q in keep_pads if q.GetParentFootprint().GetReference() != 'R104'])
    r104.SetPosition(r104.GetPosition() + P(0.3, -1.7))
    MOVED.append(r104)

# keep-out and courtyard boxes
KO = (CX - 8.2, 19.5, CX + 8.2, CY - 7.7 + 0.25)
CRT = (CX - 8.0, CY - 13.1, CX + 8.0, CY + 8.0)


def seg_in_box(a, e, box, pad=0.0):
    x0, y0, x1, y1 = box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad
    for k in range(41):
        x = ToMM(a.x) + (ToMM(e.x) - ToMM(a.x)) * k / 40; y = ToMM(a.y) + (ToMM(e.y) - ToMM(a.y)) * k / 40
        if x0 <= x <= x1 and y0 <= y <= y1:
            return True
    return False


def chain_via(v, keep_pads):
    """remove a (locked) via and its copper back to the first junction / pad / other locked via"""
    n = v.GetNetname()
    mine = [t for t in tracks if t.GetNetname() == n]
    near = lambda a, e: (a - e).EuclideanNorm() < FromMM(0.01)
    gone(v); front = [v.GetPosition()]
    while front:
        pt = front.pop()
        if any(p.GetNetname() == n and p.HitTest(pt) for p in keep_pads):
            continue
        nxt = [t for t in mine if alive(t) and (near(t.GetPosition(), pt) if t.GetClass() == 'PCB_VIA'
                                                 else near(t.GetStart(), pt) or near(t.GetEnd(), pt))]
        vias = [t for t in nxt if t.GetClass() == 'PCB_VIA']
        segs = [t for t in nxt if t.GetClass() != 'PCB_VIA']
        if vias or len(segs) > 1:
            continue
        for t in segs:
            gone(t); front.append(t.GetEnd() if near(t.GetStart(), pt) else t.GetStart())


cut = set()
# left bar: the E73's USB feed (D+, D-, USB_VBUS) ends in locked vias under the new module: rerouted to its pads
for t in tracks:
    if alive(t) and t.GetClass() == 'PCB_VIA' and t.IsLocked() and t.GetNetname() != 'GND' \
            and seg_in_box(t.GetPosition(), t.GetPosition(), CRT):
        chain_via(t, keep_pads)
        cut.add(t.GetNetname())
for t in tracks:
    if not alive(t) or t.IsLocked():
        continue
    if t.GetClass() == 'PCB_VIA':
        r = ToMM(t.GetWidth(pcbnew.F_Cu)) / 2 + 0.2
        hit = seg_in_box(t.GetPosition(), t.GetPosition(), KO, r) or seg_in_box(t.GetPosition(), t.GetPosition(), CRT, r - 0.2)
    else:
        w = ToMM(t.GetWidth()) / 2 + 0.2
        hit = seg_in_box(t.GetStart(), t.GetEnd(), KO, w) or (t.GetLayer() == pcbnew.B_Cu and seg_in_box(t.GetStart(), t.GetEnd(), CRT, w - 0.2))
    if hit:
        gone(t)
        if t.GetNetname() != 'GND':
            cut.add(t.GetNetname())

# ---------------------------------------------------------------- 2. the module
f = pcbnew.FootprintLoad(LIB, 'ESP32-S3-MINI-1')
f.SetFPID(pcbnew.LIB_ID('zx66core', 'ESP32-S3-MINI-1'))
f.SetPosition(P(CX, CY))
b.Add(f)
f.Flip(P(CX, CY), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
for ang in (0, 90, 180, 270):                             # pin 1 column on +x, the GND row (46-60) at the antenna end
    f.SetOrientationDegrees(ang)
    p1, p46 = mm(f.FindPadByNumber('1').GetPosition()), mm(f.FindPadByNumber('46').GetPosition())
    if abs(p1[0] - (CX + 7)) < 0.01 and abs(p1[1] - (CY - 5.95)) < 0.01 and abs(p46[1] - (CY - 7)) < 0.01:
        break
else:
    raise SystemExit('no orientation puts the antenna at the top edge')
f.SetReference('U101'); f.SetValue('ESP32-S3-MINI-1-N8')
f.SetPath(old.GetPath()); f.SetSheetname(old.GetSheetname()); f.SetSheetfile(old.GetSheetfile())
f.SetAttributes(old.GetAttributes())
for k, v in (('LCSC', 'C2913206'), ('MPN', 'ESP32-S3-MINI-1-N8'), ('Manufacturer', 'Espressif Systems'),
             ('Datasheet', 'https://www.espressif.com/sites/default/files/documentation/esp32-s3-mini-1_mini-1u_datasheet_en.pdf')):
    f.SetField(k, v)
for fl in f.GetFields():
    if not (fl.IsReference() or fl.IsValue()):
        fl.SetVisible(False)
    if fl.GetLayer() in (pcbnew.B_SilkS,):
        fl.SetLayer(pcbnew.B_Fab)
for p in f.Pads():
    p.SetNet(net(pin2[('U101', p.GetNumber())]))
sheet = old.GetPath().AsString().rsplit('/', 1)[0]
comp_uuid = {}
tree = netcmp.sexp_parse(open(NET, encoding='utf-8').read())
for node in tree:
    if isinstance(node, list) and node and node[0] == 'components':
        for c in node[1:]:
            ref = [x for x in c if isinstance(x, list) and x[0] == 'ref'][0][1]
            ts = [x for x in c if isinstance(x, list) and x[0] == 'tstamps']
            if ts:
                comp_uuid[ref] = ts[0][1]


def place(ref, fpname, value, lcsc, mpn, maker, pads):
    """pads: {pad number: (x, y)} bar mm for both pads; tries the four orientations of the flipped part"""
    g = pcbnew.FootprintLoad(LIB, fpname)
    assert g is not None, fpname
    g.SetFPID(pcbnew.LIB_ID('zx66core', fpname))
    g.SetReference(ref); g.SetValue(value)
    for k, v in (('LCSC', lcsc), ('MPN', mpn), ('Manufacturer', maker)):
        g.SetField(k, v)
    for fl in g.GetFields():
        if not (fl.IsReference() or fl.IsValue()):
            fl.SetVisible(False); fl.SetLayer(pcbnew.B_Fab)
    b.Add(g)
    (n1, q1), (n2, q2) = list(pads.items())
    mid = P((q1[0] + q2[0]) / 2, (q1[1] + q2[1]) / 2)
    g.SetPosition(mid)
    g.Flip(mid, pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    for ang in (0, 90, 180, 270):
        g.SetOrientationDegrees(ang)
        if all((g.FindPadByNumber(n).GetPosition() - P(*q)).EuclideanNorm() <= FromMM(0.03) for n, q in pads.items()):
            break
    else:
        raise SystemExit('%s: no orientation fits %s' % (ref, pads))
    for p in g.Pads():
        p.SetNet(net(pin2[(ref, p.GetNumber())]))
    g.SetPath(pcbnew.KIID_PATH('%s/%s' % (sheet, comp_uuid[ref])))
    g.SetSheetname(old.GetSheetname()); g.SetSheetfile(old.GetSheetfile())
    if ref.startswith(('C', 'R')):
        g.Reference().SetVisible(False)
    return g


R6, C6, C8, C4 = 0.753363, 0.775, 0.95, 0.48            # pad offsets: R0603, C0603, C0805, C0402
SWX = 1.650492
U = 'UNI-ROYAL(Uniroyal Elec)'
SAM = 'Samsung Electro-Mechanics'
# the module's side pads (0.4 wide at 0.85 pitch) leave no track between them: each signal leaves its pad straight
# outwards, so the parts beside a column sit on their own pad's lane (C119 on pin 3, C120 on pin 5) and nothing else
# stands within ~1.8 mm of the column (vias there).  Pin y: CY - 5.95 + 0.85 (n - 1) for pins 1-15.
PY_ = lambda n: CY - 5.95 + 0.85 * (n - 1)
XO = CX + 7.0 + 1.62 + C4                                # 0402 on a right-column lane: its pad 1 1.62 mm from the pad centre
if SIDE == 'left':
    XR = 61.3                                            # EN RC column (left of the module, by pin 45)
    SPOT = {'R125': {'1': (XR, 27.2 - R6), '2': (XR, 27.2 + R6)},
            'C117': {'1': (XR, 29.9 - C6), '2': (XR, 29.9 + C6)},
            'C118': {'1': (79.9, 26.0 + C8), '2': (79.9, 26.0 - C8)},
            'C119': {'1': (XO - C4, PY_(3)), '2': (XO + C4, PY_(3))},
            'C120': {'1': (XO - C4, PY_(5)), '2': (XO + C4, PY_(5))},
            # VBUS sense by the USB_VBUS parts (R115, D103): beside the module's pin column there is no room
            'R126': {'1': (84.6 - R6, 40.3), '2': (84.6 + R6, 40.3)},
            'R127': {'1': (87.2 - R6, 40.3), '2': (87.2 + R6, 40.3)},
            'SW103': {'1': (57.5 - SWX, 40.3), '2': (57.5 + SWX, 40.3)}}
else:
    XR = 52.3
    SPOT = {'R125': {'1': (XR, 27.2 - R6), '2': (XR, 27.2 + R6)},
            'C117': {'1': (XR, 29.9 - C6), '2': (XR, 29.9 + C6)},
            'R127': {'2': (XR, 32.6 - R6), '1': (XR, 32.6 + R6)},
            'R126': {'2': (XR, 35.2 - R6), '1': (XR, 35.2 + R6)},
            'C119': {'1': (XO - C4, PY_(3)), '2': (XO + C4, PY_(3))},
            'C120': {'1': (XO - C4, PY_(5)), '2': (XO + C4, PY_(5))},
            'C118': {'1': (71.1 - C8, 38.3), '2': (71.1 + C8, 38.3)},   # below the escape vias
            'SW103': {'1': (86.0 + SWX, 40.3), '2': (86.0 - SWX, 40.3)}}
PARTS = {'R125': ('R0603', '10K', 'C25804', '0603WAF1002T5E', U),
         'C117': ('C_0603_1608Metric', '1uF', 'C15849', 'CL10A105KB8NNNC', SAM),
         'C118': ('C_0805_2012Metric', '22uF 25V', 'C45783', 'CL21A226MAQNNNE', SAM),
         'C119': ('C_0402_1005Metric', '100nF', 'C1525', 'CL05B104KO5NNNC', SAM),
         'C120': ('C_0402_1005Metric', '100nF', 'C1525', 'CL05B104KO5NNNC', SAM),
         'R126': ('R0603', '300K', 'C23024', '0603WAF3003T5E', U),
         'R127': ('R0603', '510K', 'C23192', '0603WAF5103T5E', U),
         'SW103': ('SW-SMD_L3.0-W2.0-LS3.5', 'TS2306A 200gf 002', 'C5363482', 'TS2306A 200gf 002', 'Shenzhen Tianshilong')}
src_sw = b.FindFootprintByReference('SW102')
new = {}
for ref, pads in SPOT.items():
    fp, val, lcsc, mpn, mk = PARTS[ref]
    if ref == 'SW103':
        mk = src_sw.GetFieldText('Manufacturer') or mk
        mpn = src_sw.GetFieldText('MPN') or mpn
    new[ref] = place(ref, fp, val, lcsc, mpn, mk, pads)
# MPNs as the schematic clones have them (the BOM reads the schematic; keep the boards in step)
for ref, srcref in (('R125', 'R103'), ('C117', 'C105'), ('C118', 'C115'), ('C119', 'C108'), ('C120', 'C108'),
                    ('R126', 'R119'), ('R127', 'R122')):
    s = b.FindFootprintByReference(srcref)
    for k in ('MPN', 'Manufacturer', 'LCSC'):
        if s.GetFieldText(k):
            new[ref].SetField(k, s.GetFieldText(k))
    new[ref].SetValue(s.GetValue())

# copper of other nets under the new parts' pads (B.Cu tracks, vias): out
for g in new.values():
    for p in g.Pads():
        bb = p.GetBoundingBox(); bb.Inflate(FromMM(0.25))
        box = (ToMM(bb.GetX()), ToMM(bb.GetY()), ToMM(bb.GetRight()), ToMM(bb.GetBottom()))
        for t in tracks:
            if not alive(t) or t.IsLocked() or t.GetNetname() == p.GetNetname():
                continue
            if t.GetClass() == 'PCB_VIA':
                hit = seg_in_box(t.GetPosition(), t.GetPosition(), box, ToMM(t.GetWidth(pcbnew.F_Cu)) / 2)
            else:
                hit = t.GetLayer() == pcbnew.B_Cu and seg_in_box(t.GetStart(), t.GetEnd(), box, ToMM(t.GetWidth()) / 2)
            if hit:
                gone(t)
                if t.GetNetname() != 'GND':
                    cut.add(t.GetNetname())

# ---------------------------------------------------------------- 3. keep-outs
# B.Cu under the module stays ground (Espressif: solid GND under the module but for the antenna): no tracks inside the
# pad ring; the two bottom corner pads (63, 64), boxed in by signal pads, reach that ground with a diagonal stub; eight
# vias tie it to F.Cu.
def fpxy(x, y):                                           # footprint frame (as drawn, F side) -> board, for this placement
    return P(CX - x, CY + y)                              # flipped on B: x mirrored (pin 1 at CX + 7)
ka = pcbnew.ZONE(b); ka.SetIsRuleArea(True); ka.SetZoneName('S3_UNDER')
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.B_Cu); ka.SetLayerSet(ls)
ka.SetDoNotAllowTracks(True); ka.SetDoNotAllowVias(False); ka.SetDoNotAllowZoneFills(False)
ka.SetDoNotAllowPads(False); ka.SetDoNotAllowFootprints(False)
ol = ka.Outline(); ol.NewOutline()
for x, y in ((-5.8, -5.8), (5.8, -5.8), (5.8, 4.6), (4.6, 5.8), (-4.6, 5.8), (-5.8, 4.6)):   # bottom corners cut for the stubs
    ol.Append(fpxy(x, y).x, fpxy(x, y).y)
b.Add(ka)
gnd = b.FindNet('GND')
for cxp, cyp in ((-7, 7), (7, 7)):
    t = pcbnew.PCB_TRACK(b); t.SetLayer(pcbnew.B_Cu); t.SetWidth(FromMM(0.2)); t.SetNet(gnd)
    t.SetStart(fpxy(cxp, cyp)); t.SetEnd(fpxy(cxp * 5.6 / 7, cyp * 5.6 / 7)); b.Add(t)
def via_spot(z, nn):
    """a 0.6 mm via of net nn at z: False if a locked run or a pad of another net is in the way (pads of the new
    module included: they're placed); unlocked copper of other nets in the way is taken out and rerouted"""
    zx, zy = ToMM(z.x), ToMM(z.y)
    box = (zx, zy, zx, zy)
    def hit(t, m):
        if t.GetClass() == 'PCB_VIA':
            return seg_in_box(t.GetPosition(), t.GetPosition(), box, ToMM(t.GetWidth(pcbnew.F_Cu)) / 2 + 0.3 + m)
        return seg_in_box(t.GetStart(), t.GetEnd(), box, ToMM(t.GetWidth()) / 2 + 0.3 + m)
    dead = {g.m_Uuid.AsString() for g in dead_fps}
    for g in [g for g in b.GetFootprints() if g.m_Uuid.AsString() not in dead] + [f]:
        for p in g.Pads():
            if p.GetNetname() != nn:
                bb = p.GetBoundingBox()
                if seg_in_box(z, z, (ToMM(bb.GetX()), ToMM(bb.GetY()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())), 0.47):
                    return False
    if any(alive(t) and t.IsLocked() and t.GetNetname() != nn and hit(t, 0.17) for t in tracks):
        return False
    for t in tracks:
        if alive(t) and not t.IsLocked() and t.GetNetname() != nn and hit(t, 0.17):
            gone(t)
            if t.GetNetname() != 'GND':
                cut.add(t.GetNetname())
    return True


# escapes for the pin 1-15 column: each signal straight out on B.Cu to a via, the vias staggered 1.0 / 1.9 mm out
# (0.85 mm pitch takes no via row); pins 3 and 5 run into C119 / C120 on their lanes instead
for n in range(1, 16):
    pd = f.FindPadByNumber(str(n))
    nn = pd.GetNetname()
    if n in (3, 5) or not nn or nn == 'GND' or nn.startswith('unconnected'):
        continue
    dx = 1.0 if n % 2 == 0 else 1.9
    a, z = P(CX + 7.0, PY_(n)), P(CX + 7.0 + dx, PY_(n))
    if not via_spot(z, nn):
        continue                                          # a locked run (left VBUS) crosses the lane: the router's
    t = pcbnew.PCB_TRACK(b); t.SetLayer(pcbnew.B_Cu); t.SetWidth(FromMM(0.2)); t.SetNet(pd.GetNet())
    t.SetStart(a); t.SetEnd(z); b.Add(t)
    v = pcbnew.PCB_VIA(b); v.SetPosition(z); v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3)); v.SetNet(pd.GetNet())
    b.Add(v)
for vx, vy in ((-4.2, -4.2), (0, -4.2), (4.2, -4.2), (-4.2, 0), (4.2, 0), (-4.2, 4.2), (0, 4.2), (4.2, 4.2)):
    z = fpxy(vx, vy)
    if not via_spot(z, 'GND'):
        continue
    v = pcbnew.PCB_VIA(b); v.SetPosition(z); v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3)); v.SetNet(gnd)
    b.Add(v)
for z in list(b.Zones()):
    if z.GetIsRuleArea() and z.GetZoneName() == 'ANTENNA':
        ol = z.Outline(); ol.RemoveAllContours(); ol.NewOutline()
        for x, y in ((KO[0], KO[1]), (KO[2], KO[1]), (KO[2], KO[3]), (KO[0], KO[3])):
            ol.Append(FromMM(x), FromMM(y))
    if z.GetIsRuleArea() and z.GetZoneName() == 'no_sliver_0':
        REMOVE['zone-no_sliver_0'] = z

# ---------------------------------------------------------------- 4. save + plan
for g in dead_fps:                                        # (by object: the new module is U101 too)
    b.Remove(g)
for k, t in REMOVE.items():
    b.Remove(t)
mapping = renamenets.rename(b, NET)                         # the schematic's new net names (P0.03 -> POWER_PIN, ...)
route = {mapping.get(n, n) for n in cut}
for g in [f] + list(new.values()) + MOVED + ([b.FindFootprintByReference('TP10%d' % k) for k in (1, 2, 3, 4)] if TPMOVE else []):
    route |= {p.GetNetname() for p in g.Pads()}
route -= {'GND', ''}
route = sorted(n for n in route if not n.startswith('unconnected-'))
b.BuildConnectivity()
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
base = json.load(open(os.path.join(os.path.dirname(os.path.abspath(PCB)), 'plan.json')))
width = dict(base.get('width', {}))
width['/core/VDD_3V3'] = 0.4
order = sorted(route, key=lambda n: (0 if n in ('/core/D+', '/core/D-') else 1 if n.startswith(('COL', 'ROW')) else 2, n))
json.dump({'rip': [], 'route': order, 'connect': {}, 'width': width, 'nogo': base.get('nogo', [])},
          open(PCB + '.s3plan.json', 'w'), indent=1)
print('%s: U101 -> ESP32-S3-MINI-1 at (%.2f, %.2f); %d copper items removed; new %s; route %d nets: %s'
      % (PCB, CX, CY, len(REMOVE), sorted(new), len(order), order))
