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
    R126 / R127  VBUS sense divider (300K over 510K): left in a row under D103 / R115 (USB_VBUS), 3.0 mm apart,
                 VBUS_SENSE on B.Cu up to pin 6; right R126 in the EN column (USB_VBUS end up), R127 by pin 6's
                 escape via.
* Left bar: C110 (U107's input capacitor) moves beside U107; its old spot sat between the USB pair's runs to J101,
  its ground pad walled off.
* Pre-routes the router keeps (locked): the bottom-row lanes, the BUS / USB / UART / VBUS runs, the VBUS_SENSE
  divider, EN, and ground ties for pads the new routing pockets off (left C110 -> U107 pin 5, pins 42/43 -> pad 46;
  right C102 -> C103 / C104 across VCC33's trunk on F.Cu, C108 -> C102 and R109).
* Right bar: the test pads TP101-TP104 sat on F.Cu where the S3's antenna keep-out now ends: down 1.8 mm, under the
  module body (F.Cu there is ordinary copper).  Left: they're clear already.
* The master's own copper left hanging off the E73's pads goes after the save (eco_s3_prune.py, one pass: pcbnew's
  proxies don't survive removals mid-script).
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
ORIG = sorted({t.m_Uuid.AsString() for t in tracks})       # (for eco_s3_prune.py)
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

# right bar: R104 (TP4054 PROG) stood where C119 now goes on pin 3's lane: turned across, above it (pad 1 by U102)
MOVED = []
if SIDE == 'right':
    r104 = b.FindFootprintByReference('R104')
    for p in r104.Pads():
        chain_from(p, [q for q in keep_pads if q.GetParentFootprint().GetReference() != 'R104'])
    for ang in (0, 90, 180, 270):
        r104.SetOrientationDegrees(ang); r104.SetPosition(P(71.9, 26.0))
        p1, p2 = r104.FindPadByNumber('1').GetPosition(), r104.FindPadByNumber('2').GetPosition()
        if p1.x - p2.x > FromMM(1.0):
            break
    assert p1.x - p2.x > FromMM(1.0)
    MOVED.append(r104)

# left bar: C110 (USB_VBUS_IN decoupling) stood between the USB pair's runs up to J101, its ground pad walled off: moved
# beside U107 (the TPS25200 it serves), upright between R119 and U107, pad 1 on the USB_VBUS_IN run into U107 pin 6
if SIDE == 'left':
    c110 = b.FindFootprintByReference('C110')
    for p in c110.Pads():
        chain_from(p, [q for q in keep_pads if q.GetParentFootprint().GetReference() != 'C110'])
    for ang in (0, 90, 180, 270):
        c110.SetOrientationDegrees(ang); c110.SetPosition(P(86.1, 34.41))
        p1, p2 = c110.FindPadByNumber('1').GetPosition(), c110.FindPadByNumber('2').GetPosition()
        if p2.y - p1.y > FromMM(0.5):
            break
    assert p2.y - p1.y > FromMM(0.5)
    MOVED.append(c110)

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
        hit = seg_in_box(t.GetStart(), t.GetEnd(), KO, w) or ((t.GetLayer() == pcbnew.B_Cu or t.GetNetname() != '/core/VBUS')
                                                             and seg_in_box(t.GetStart(), t.GetEnd(), CRT, w - 0.2))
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
XO = CX + 7.0 + 1.90 + C4                                # 0402 on a right-column lane, pad 1 1.90 mm from the module pad's centre:
                                                         # the lane's escape via sits between them (pad 2 clear of R101's silk)
X127 = 84.2                                              # (left) 3.0 mm from R126: their silk outlines apart
if SIDE == 'left':
    XR = 61.3                                            # EN RC column (left of the module, by pin 45)
    SPOT = {'R125': {'1': (XR, 27.2 - R6), '2': (XR, 27.2 + R6)},
            'C117': {'1': (XR, 29.9 - C6), '2': (XR, 29.9 + C6)},
            'C118': {'1': (79.9, 26.0 + C8), '2': (79.9, 26.0 - C8)},
            'C119': {'1': (XO - C4, PY_(3)), '2': (XO + C4, PY_(3))},
            'C120': {'1': (XO - C4, PY_(5)), '2': (XO + C4, PY_(5))},
            # VBUS sense by the USB_VBUS parts (R115, D103): beside the module's pin column there is no room
            'R127': {'2': (X127 - R6, 40.3), '1': (X127 + R6, 40.3)},     # GND end left, the sense node in the middle,
            'R126': {'2': (87.2 - R6, 40.3), '1': (87.2 + R6, 40.3)},     # USB_VBUS end right (D103 pad 2 above it)
            'SW103': {'1': (57.5 - SWX, 40.3), '2': (57.5 + SWX, 40.3)}}
else:
    XR = 52.3
    SPOT = {'R125': {'1': (XR, 27.2 - R6), '2': (XR, 27.2 + R6)},
            'C117': {'1': (XR, 29.9 - C6), '2': (XR, 29.9 + C6)},
            'R126': {'1': (XR, 32.6 - R6), '2': (XR, 32.6 + R6)},   # USB_VBUS end up (out above the VBUS riser)
            'R127': {'1': (71.6 - R6, 31.6), '2': (71.6 + R6, 31.6)},   # by pin 6's escape via (the GND end needs the pour)
            'C119': {'1': (XO - C4, PY_(3)), '2': (XO + C4, PY_(3))},
            'C120': {'1': (XO - C4, PY_(5)), '2': (XO + C4, PY_(5))},
            'C118': {'1': (71.5 - C8, 38.3), '2': (71.5 + C8, 38.3)},   # below the escape vias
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

# locked fan-out (from the interface vias) left hanging where an E73 pad was: marked gone back to the first junction,
# via or pad now, so the new runs below can use the room (the rest of the hanging copper: eco_s3_prune.py at the end)
kp = {}
for p in keep_pads + list(f.Pads()):
    kp.setdefault(p.GetNetname(), []).append(p)
def hangs(t):
    def held(e):
        for o in tracks:
            if o is t or not alive(o) or o.GetNetname() != t.GetNetname():
                continue
            if o.GetClass() == 'PCB_VIA':
                if (o.GetPosition() - e).EuclideanNorm() <= o.GetWidth(pcbnew.F_Cu) // 2:
                    return True
            elif o.GetLayer() == t.GetLayer():
                ends = (o.GetStart(), o.GetEnd())
                if any((q - e).EuclideanNorm() < FromMM(0.01) for q in ends):
                    return True
                if not any((q - r).EuclideanNorm() < FromMM(0.01) for q in ends for r in (t.GetStart(), t.GetEnd())) \
                        and pcbnew.SEG(*ends).Distance(e) <= o.GetWidth() // 2:
                    return True
        return any(p.IsOnLayer(t.GetLayer()) and p.HitTest(e) for p in kp.get(t.GetNetname(), []))
    return not (held(t.GetStart()) and held(t.GetEnd()))
while True:
    hang = [t for t in tracks if alive(t) and t.IsLocked() and t.GetClass() == 'PCB_TRACK' and t.GetNetname()
            and t.GetNetname() != 'GND' and hangs(t)]
    if not hang:
        break
    for t in hang:
        gone(t)

# left bar: the E73's USB_VBUS feed left R115 through a locked via at (81.4, 36.7), where the USB pair now climbs
if SIDE == 'left':
    for t in tracks:
        if alive(t) and t.GetClass() == 'PCB_VIA' and t.GetNetname() == '/core/USB_VBUS' and \
                (t.GetPosition() - P(81.4, 36.7)).EuclideanNorm() < FromMM(0.05):
            chain_via(t, keep_pads)
# the E73's ground stubs below its pads (between the new module's bottom edge and the interface vias, unlocked) and
# their vias: islands now, the pour can't reach between the interface vias
GB = (CX - 8.2, CY + 7.55, CX + 8.2, CY + 9.05)
for t in tracks:
    if alive(t) and not t.IsLocked() and t.GetNetname() == 'GND':
        ends = [t.GetPosition()] if t.GetClass() == 'PCB_VIA' else [t.GetStart(), t.GetEnd()]
        if all(GB[0] <= ToMM(e.x) <= GB[2] and GB[1] <= ToMM(e.y) <= GB[3] for e in ends):
            gone(t)

# ---------------------------------------------------------------- 3. keep-outs
# B.Cu under the module stays ground (Espressif: solid GND under the module but for the antenna): no tracks inside the
# pad ring; the two bottom corner pads (63, 64), boxed in by signal pads, reach that ground with a diagonal stub; eight
# vias tie it to F.Cu.
def fpxy(x, y):                                           # footprint frame (as drawn, F side) -> board, for this placement
    return P(CX - x, CY + y)                              # flipped on B: x mirrored (pin 1 at CX + 7)
S3_UNDER = os.environ.get('S3_UNDER', '0') == '1'      # no-track area inside the pad ring (off: B.Cu routes may pass
if S3_UNDER:                                              # under the module, between its ground pad and the pad ring)
    ka = pcbnew.ZONE(b); ka.SetIsRuleArea(True); ka.SetZoneName('S3_UNDER')
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.B_Cu); ka.SetLayerSet(ls)
    ka.SetDoNotAllowTracks(True); ka.SetDoNotAllowVias(False); ka.SetDoNotAllowZoneFills(False)
    ka.SetDoNotAllowPads(False); ka.SetDoNotAllowFootprints(False)
    ol = ka.Outline(); ol.NewOutline()
    for x, y in ((-5.8, -5.8), (5.8, -5.8), (5.8, 4.6), (4.6, 5.8), (-4.6, 5.8), (-5.8, 4.6)):   # bottom corners cut for the stubs
        ol.Append(fpxy(x, y).x, fpxy(x, y).y)
    b.Add(ka)
gnd = b.FindNet('GND')
for cxp, cyp in ((-7, 7),):                               # (the pin-31 corner's pad meets the pour itself: ROW3's
    t = pcbnew.PCB_TRACK(b); t.SetLayer(pcbnew.B_Cu); t.SetWidth(FromMM(0.2)); t.SetNet(gnd)   # via sits there)
    k = 5.6 / 7
    t.SetStart(fpxy(cxp, cyp)); t.SetEnd(fpxy(cxp * k, cyp * k)); t.SetLocked(True); b.Add(t)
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


def rip_along(a, z, w, nn, layer=None):
    """unlocked copper of other nets within reach of a new track a-z (width w): rerouted.  layer: only tracks on it
    (and vias) go; without it, tracks on either layer"""
    for t in tracks:
        if not alive(t) or t.IsLocked() or t.GetNetname() == nn:
            continue
        if layer is not None and t.GetClass() != 'PCB_VIA' and t.GetLayer() != layer:
            continue
        r = w / 2 + 0.17 + (ToMM(t.GetWidth(pcbnew.F_Cu)) / 2 if t.GetClass() == 'PCB_VIA' else ToMM(t.GetWidth()) / 2)
        ta, tz = (t.GetPosition(), t.GetPosition()) if t.GetClass() == 'PCB_VIA' else (t.GetStart(), t.GetEnd())
        if pcbnew.SEG(a, z).Distance(pcbnew.SEG(ta, tz)) < FromMM(r):
            gone(t)
            if t.GetNetname() != 'GND':
                cut.add(t.GetNetname())


def path(layer, pts, w, net, lock=True, own_layer=False):
    pts = [q for i, q in enumerate(pts) if i == 0 or (abs(q[0] - pts[i - 1][0]) > 1e-4 or abs(q[1] - pts[i - 1][1]) > 1e-4)]
    for a, z in zip(pts, pts[1:]):
        rip_along(P(*a), P(*z), w, net.GetNetname(), layer if own_layer else None)
        t = pcbnew.PCB_TRACK(b); t.SetLayer(layer); t.SetWidth(FromMM(w)); t.SetNet(net); t.SetStart(P(*a))
        t.SetEnd(P(*z)); t.SetLocked(lock); b.Add(t)
def via(z, net, checked=False):
    """checked: the spot was measured by hand (via_spot's test is a square: a via diagonally off another's
    corner fails it with room to spare); DRC has the last word"""
    if not checked and not via_spot(P(*z), net.GetNetname()):   # say what is in the way
        q = P(*z)
        for g in list(b.GetFootprints()) + [f]:
            for p in g.Pads():
                bb = p.GetBoundingBox()
                if p.GetNetname() != net.GetNetname() and seg_in_box(q, q, (ToMM(bb.GetX()), ToMM(bb.GetY()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())), 0.47):
                    print('  near pad', g.GetReference(), p.GetNumber(), p.GetNetname())
        for t in tracks:
            if alive(t) and t.IsLocked() and t.GetNetname() != net.GetNetname():
                a_, e_ = (t.GetPosition(), t.GetPosition()) if t.GetClass() == 'PCB_VIA' else (t.GetStart(), t.GetEnd())
                if pcbnew.SEG(a_, e_).Distance(q) < FromMM(0.81):
                    print('  near locked', t.GetClass(), t.GetNetname(), ToMM(a_.x), ToMM(a_.y), ToMM(e_.x), ToMM(e_.y))
        raise AssertionError((net.GetNetname(), z))
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(*z)); v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3)); v.SetNet(net)
    v.SetLocked(True); b.Add(v)


# escapes for the pin 1-15 column: each signal straight out on B.Cu to a via, the vias staggered 1.0 / 1.9 mm out
# (0.85 mm pitch takes no via row); pins 3 and 5 go on past their via into C119 / C120.  Under the module F.Cu is the
# only way across: signals whose parts lie on the far side get a straight F.Cu lane across (BUS), one pin pitch apart,
# ending just past the other pad column; VBUS crosses on pin 7's lane (IO3, unused).
DX = {3: 1.0, 4: 1.9, 5: 1.0}
BUS = {'left': (3, 4, 5, 8, 9, 10), 'right': (11, 12)}[SIDE]
XL = CX - 7.7 - 0.3
def trk(layer, a, z, w, net, lock=True):
    t = pcbnew.PCB_TRACK(b); t.SetLayer(layer); t.SetWidth(FromMM(w)); t.SetNet(net); t.SetStart(a); t.SetEnd(z)
    t.SetLocked(lock); b.Add(t)
vb = b.FindNet('/core/VBUS')
YV = PY_(7)
if SIDE == 'left':                                        # the locked run from the via by U110 to J101: down to pin 7's lane
    for t in tracks:
        if alive(t) and t.GetNetname() == '/core/VBUS' and t.GetClass() != 'PCB_VIA' and t.GetLayer() == pcbnew.F_Cu:
            ends = {(round(ToMM(t.GetStart().x), 2), round(ToMM(t.GetStart().y), 2)), (round(ToMM(t.GetEnd().x), 2), round(ToMM(t.GetEnd().y), 2))}
            if ends in ({(54.1, 30.0), (54.7, 30.6)}, {(54.7, 30.6), (84.0, 30.6)}):
                gone(t)
    pts = [(54.1, 30.0), (54.1 + YV - 30.0, YV), (80.5, YV), (80.5 + YV - 30.6, 30.6), (84.0, 30.6)]
else:
    # rerouted across: the run from J101 (F.Cu along y 38.5) stops at x 50 (its old way on under the E73 is ripped),
    # goes down a via and up B.Cu just left of the EN / VBUS-sense column, then on F.Cu over that column to pin 7's lane
    # and across to the via by U102.  The module's bottom-left corner stays free for ROW0-3 (pins 31-34 down to their
    # interface vias) and the LINK / USB lanes (F.Cu, below y 35) don't cross it.
    for t in tracks:
        if not alive(t) or t.GetNetname() != '/core/VBUS' or t.GetClass() == 'PCB_VIA':
            continue
        xs = (ToMM(t.GetStart().x), ToMM(t.GetEnd().x)); ys = (ToMM(t.GetStart().y), ToMM(t.GetEnd().y))
        if (not t.IsLocked() and min(xs) > 50.5 and max(xs) < 74.0 and min(ys) > 24.5) or \
                (t.GetLayer() == pcbnew.F_Cu and min(xs) >= 50.0 and max(xs) < 53.0 and min(ys) > 38.0):
            gone(t)
    XV = XR - 1.2                                         # 51.1: 0.47 mm from R126 / R127, 0.4 from R115
    path(pcbnew.F_Cu, [(50.0125, 38.5125), (XV, 38.5125)], 0.5, vb)
    via((XV, 38.5125), vb)
    path(pcbnew.B_Cu, [(XV, 38.5125), (XV, 32.6)], 0.6, vb)
    via((XV, 32.6), vb)
    pts = [(XV, 32.6), (CX - 8.07, 32.6), (CX - 8.07 + 32.6 - YV, YV), (74.1375 - 0.0875, YV), (74.1375, 31.8875)]
path(pcbnew.F_Cu, pts, 0.5 if SIDE == 'left' else 0.6, vb)
BUS_NETS = {f.FindPadByNumber(str(k)).GetNetname() for k in BUS}
for n in range(1, 16):
    pd = f.FindPadByNumber(str(n))
    nn = pd.GetNetname()
    if not nn or nn == 'GND' or nn.startswith('unconnected'):
        continue
    dx = DX.get(n, 1.0 if n % 2 == 0 else 1.9)
    a, z = P(CX + 7.0, PY_(n)), P(CX + 7.0 + dx, PY_(n))
    if not via_spot(z, nn):
        continue                                          # something locked in the lane: the router's
    trk(pcbnew.B_Cu, a, z, 0.2, pd.GetNet())
    v = pcbnew.PCB_VIA(b); v.SetPosition(z); v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3)); v.SetNet(pd.GetNet())
    v.SetLocked(True); b.Add(v)
    if n in (3, 5):                                       # on to the decoupling / ADC capacitor
        trk(pcbnew.B_Cu, z, P(XO - C4, PY_(n)), 0.2 if n == 5 else 0.4, pd.GetNet())
    if n in BUS:
        trk(pcbnew.F_Cu, z, P(XL, PY_(n)), 0.4 if nn in ('VCC33', '/core/VDD_3V3') else 0.254, pd.GetNet())
sn = f.FindPadByNumber('6').GetNet()                       # VBUS_SENSE (pin 6) to the R126 / R127 divider
v6 = (CX + 8.0, PY_(6))
if SIDE == 'right':                                       # F.Cu between the test-pad rows, down B.Cu beside the column
    path(pcbnew.F_Cu, [v6, (CX + 7.15, PY_(5)), (CX + 7.15, 29.0), (CX - 8.1, 29.0)], 0.254, sn)
    via((CX - 8.1, 29.0), sn)
    path(pcbnew.B_Cu, [(CX - 8.1, 29.0), (CX - 8.1, 32.6 + R6), (XR, 32.6 + R6)], 0.254, sn)
    path(pcbnew.B_Cu, [v6, (v6[0] + 0.65, 31.6), (71.6 - R6, 31.6)], 0.254, sn)
else:                                                     # B.Cu outside the escape vias, down to the divider by D103
    path(pcbnew.B_Cu, [v6, (CX + 9.85, PY_(6)), (CX + 9.85, PY_(15)), (CX + 10.4, PY_(15) + 0.55),
                       (X127 + R6 - 0.55, PY_(15) + 0.55), (X127 + R6, PY_(15) + 1.1), (X127 + R6, 40.3)], 0.254, sn)
    path(pcbnew.B_Cu, [(X127 + R6, 40.3), (87.2 - R6, 40.3)], 0.254, sn)
# bottom row (eco_s3_pins.py put the matrix in the interface vias' order): the USB pair and the matrix pins whose
# vias lie off to one side go up through a via just inside the pad row (y 38.75, 0.2 mm from the pads) onto F.Cu
# lanes, stacked so that the pin furthest out takes the highest lane and the furthest via (no two cross); one per side
# takes the B.Cu channel under the pad row instead (y 40.48, between the pads and the interface vias).
def padxy(n):
    q = f.FindPadByNumber(str(n)).GetPosition()
    return ToMM(q.x), ToMM(q.y)
def ivia(nn):
    for t in tracks:
        if alive(t) and t.GetClass() == 'PCB_VIA' and t.IsLocked() and t.GetNetname() == nn and abs(ToMM(t.GetPosition().y) - 41.2) < 0.05:
            return ToMM(t.GetPosition().x), ToMM(t.GetPosition().y)
    raise KeyError(nn)
YIN, YCH = padxy(16)[1] - 0.9, 40.48
def inner(n, w=0.2):
    """pad n -> its inner via; returns (x, net)"""
    x, y = padxy(n)
    net = f.FindPadByNumber(str(n)).GetNet()
    assert via_spot(P(x, YIN), net.GetNetname()), n
    path(pcbnew.B_Cu, [(x, y), (x, YIN)], w, net)
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, YIN)); v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3)); v.SetNet(net)
    v.SetLocked(True); b.Add(v)
    return x, net
LANES = (YIN, YIN + 0.55, YIN + 0.9, YIN + 1.25, YIN + 1.6)
# right of the USB pair: pins 17..21 on F.Cu lanes (17 highest), 16 (by the corner pad, whose ground stub leaves no
# room for a via beside it) in the channel
for k, n in enumerate((17, 18, 19, 20, 21)):
    x, net = inner(n)
    tx, ty = ivia(net.GetNetname())
    path(pcbnew.F_Cu, [(x, YIN), (x, LANES[k]), (tx, LANES[k]), (tx, ty)], 0.2, net)
for n, lanes in (((26, 27, 28), LANES[1:4]),):              # left of it: 26..28 on F.Cu under the USB pair's vias
    for n_, ly in zip(n, lanes):
        x, net = inner(n_)
        tx, ty = ivia(net.GetNetname())
        path(pcbnew.F_Cu, [(x, YIN), (x, ly), (tx, ly), (tx, ty)], 0.2, net)
for n in (16, 29):                                         # the channel, one each side
    x, y = padxy(n); net = f.FindPadByNumber(str(n)).GetNet(); tx, ty = ivia(net.GetNetname())
    path(pcbnew.B_Cu, [(x, y), (x, YCH), (tx - 0.0, YCH), (tx, ty)], 0.2, net)
# ROW3 (pin 31, at the foot of the left column, over the corner pad): ROW0-2 come down outside it to the vias left of
# the corner, so it goes in, through a via beside its pad and down on F.Cu to its via right of the corner
net = f.FindPadByNumber('31').GetNet(); tx, ty = ivia(net.GetNetname())
x, y = CX - 7.0, CY - 5.95 + 0.85 * 14
path(pcbnew.B_Cu, [(x, y), (CX - 6.05, y - 0.2)], 0.2, net)
via((CX - 6.05, y - 0.2), net)
path(pcbnew.F_Cu, [(CX - 6.05, y - 0.2), (CX - 6.05, ty - 0.45), (tx, ty)], 0.2, net)
x, y = padxy(30); net = f.FindPadByNumber('30').GetNet(); tx, ty = ivia(net.GetNetname())   # COL1: straight down
path(pcbnew.B_Cu, [(x, y), (x, ty - 0.8), (tx, ty - 0.3), (tx, ty)], 0.2, net)
# the USB pair: up through their vias, then out under the module on pin 13 / 14's free lanes towards J101
xe = CX + 10.5 if SIDE == 'left' else CX - 10.0          # left: past the VBUS-sense riser (B.Cu, x CX + 9.85)
x23, n23 = inner(23, 0.25); x24, n24 = inner(24, 0.25)
hi, lo = ((x24, n24), (x23, n23)) if SIDE == 'left' else ((x23, n23), (x24, n24))   # the inner one goes higher
path(pcbnew.F_Cu, [(hi[0], YIN), (hi[0], PY_(13)), (xe, PY_(13))], 0.25, hi[1])
path(pcbnew.F_Cu, [(lo[0], YIN), (lo[0], PY_(14)), (xe, PY_(14))], 0.25, lo[1])
if SIDE == 'left':
    # on up to J101's pair, whose runs end in the vias at (82.4, 32.0) (D+) and (84.1, 31.8) (D-): D+ down a via and up
    # B.Cu just past the VBUS-sense riser, D- on along F.Cu and up inside the VBUS run, so the LINK pair (east from
    # pins 11 / 12) can cross between them, F.Cu over D+ then B.Cu under D-
    assert hi[1].GetNetname() == '/core/D+'
    via((xe, PY_(13)), hi[1])
    path(pcbnew.B_Cu, [(xe, PY_(13)), (xe + 0.2, PY_(13) - 0.2), (xe + 0.2, 32.6), (81.8, 32.0), (82.4, 32.0)], 0.25, hi[1])
    path(pcbnew.F_Cu, [(xe, PY_(14)), (82.6, PY_(14)), (83.7, PY_(14) - 1.1), (83.7, 32.2), (84.1, 31.8)], 0.25, lo[1])
# UART0 (pins 39 TXD / 40 RXD, left column): in along B.Cu under the module (between the pad column and its ground
# pads), up to vias in the top rows, then F.Cu to the test pads: on the left bar out over the column to TP102 / TP103
# beside the module, on the right bar to TP102 / TP103 over it (TXD between the VBUS-sense and VBUS lanes, RXD above
# the test pads).
tx, rx = f.FindPadByNumber('39').GetNet(), f.FindPadByNumber('40').GetNet()
XRX, XTX = CX - 5.65, CX - 5.1                            # (pin 43's ground link runs up inside them)
if SIDE == 'left':
    path(pcbnew.B_Cu, [(CX - 7.0, 30.95), (XRX, 30.95), (XRX, 27.0)], 0.2, rx)
    via((XRX, 27.0), rx)
    path(pcbnew.F_Cu, [(XRX, 27.0), (XRX - 0.5, 26.5), (60.4, 26.5), (60.4, 23.0), (58.4, 23.0)], 0.2, rx)
    path(pcbnew.B_Cu, [(CX - 7.0, 31.8), (XTX, 31.8), (XTX, 27.75)], 0.2, tx)
    via((XTX, 27.75), tx)
    path(pcbnew.F_Cu, [(XTX, 27.75), (55.6, 27.75), (55.6, 25.8)], 0.2, tx)
else:
    path(pcbnew.B_Cu, [(CX - 7.0, 30.95), (XRX, 30.95), (XRX, 27.0)], 0.2, rx)
    via((XRX, 27.0), rx)
    path(pcbnew.F_Cu, [(XRX, 27.0), (XRX + 0.8, 26.2), (65.6, 26.2), (66.0, 26.6), (66.0, 27.6)], 0.2, rx)
    path(pcbnew.B_Cu, [(CX - 7.0, 31.8), (CX - 6.0, 31.8), (XTX, 30.9), (XTX, 30.4)], 0.2, tx)
    via((XTX, 30.4), tx)
    path(pcbnew.F_Cu, [(XTX, 30.4), (63.2, 30.4)], 0.2, tx)
# pins 42 / 43 (GND) are walled off from the pour by the UART runs: tied together and up inside the column to the top
# row's ground pad 46
path(pcbnew.B_Cu, [(CX - 7.0, CY - 5.95 + 0.85 * 3), (CX - 7.0, CY - 5.95 + 0.85 * 2)], 0.25, gnd)
path(pcbnew.B_Cu, [(CX - 7.0, CY - 5.95 + 0.85 * 2), (CX - 6.3, CY - 5.95 + 0.85 * 2), (CX - 6.3, CY - 6.35),
                   (CX - 5.95, CY - 6.7)], 0.25, gnd)
def gnd_tie(pad, cands):
    """a ground pad walled off from the B.Cu pour: a short stub to the first free spot for a via"""
    q = pad.GetPosition()
    for c in cands:
        if via_spot(P(*c), 'GND'):
            path(pcbnew.B_Cu, [(ToMM(q.x), ToMM(q.y)), c], 0.3, gnd)
            via(c, gnd)
            return
    raise AssertionError(('no ground via for', pad.GetParentFootprint().GetReference()))
c117 = new['C117'] if 'C117' in new else b.FindFootprintByReference('C117')
gx, gy = XR, 29.9 + C6
gnd_tie(c117.FindPadByNumber('2'), [(gx - 1.1, gy), (gx - 1.1, gy + 0.6), (gx, gy + 1.1)] if SIDE == 'left' else
        [(gx - 1.1, gy), (gx - 1.1, gy - 0.6)])
if SIDE == 'left':                                        # C110 (moved by U107): its ground pad to U107's
    q5 = b.FindFootprintByReference('U107').FindPadByNumber('5')   # (pin 5, GND) beside it
    q2 = b.FindFootprintByReference('C110').FindPadByNumber('2')
    assert q5.GetNetname() == 'GND' and q2.GetNetname() == 'GND'
    x2, y2, x5, y5 = ToMM(q2.GetPosition().x), ToMM(q2.GetPosition().y), ToMM(q5.GetPosition().x), ToMM(q5.GetPosition().y)
    path(pcbnew.B_Cu, [(x2, y2), (x2 + (y2 - y5), y5), (x5, y5)], 0.25, gnd)
else:                                                     # C102 (VBUS): its ground pad reached the via beside it
    c102 = b.FindFootprintByReference('C102').FindPadByNumber('2')   # through the pour, which the rerouted BOOT /
    c104 = b.FindFootprintByReference('C104').FindPadByNumber('2')   # POWER_PIN / RGB_DIN runs close in: a track east,
    assert c102.GetNetname() == 'GND' and c104.GetNetname() == 'GND'  # between C103 and C104, to their ground pads
    xa, ya = ToMM(c102.GetPosition().x), ToMM(c102.GetPosition().y)
    xb, yb = ToMM(c104.GetPosition().x), ToMM(c104.GetPosition().y)
    path(pcbnew.B_Cu, [(xa, ya), (xa, 33.45), (xa + 0.4, 33.05), (83.1, 33.05), (83.4, 32.75)], 0.25, gnd, own_layer=True)
    via((83.4, 32.75), gnd)                               # over VCC33's trunk (B.Cu, up between C103's pads) on F.Cu,
    path(pcbnew.F_Cu, [(83.4, 32.75), (83.7, 33.05), (xb - 0.3, 33.05), (xb, 32.75)], 0.25, gnd, own_layer=True)
    via((xb, 32.75), gnd)                                 # vias clear of POWER_PIN's run along y 33.5 and LDO_IN's via
    path(pcbnew.B_Cu, [(xb, 32.75), (xb, yb)], 0.25, gnd, own_layer=True)
    c108 = b.FindFootprintByReference('C108').FindPadByNumber('2')   # C108 (VBOOST) likewise: pocketed by VCC_RGB,
    r109 = b.FindFootprintByReference('R109').FindPadByNumber('1')   # VBOOST and BOOT; to R109's ground pad, between
    assert c108.GetNetname() == 'GND' and r109.GetNetname() == 'GND'  # R109's POWER_PIN pad and VBOOST's via
    xc, yc = ToMM(c108.GetPosition().x), ToMM(c108.GetPosition().y)
    xr, yr = ToMM(r109.GetPosition().x), ToMM(r109.GetPosition().y)
    path(pcbnew.B_Cu, [(xc, yc), (80.25, yc), (80.25, 36.85), (xr, yr)], 0.25, gnd, own_layer=True)
    path(pcbnew.B_Cu, [(80.8, 34.0), (80.8, yc)], 0.25, gnd, own_layer=True)   # and up to C102's: BOOT walled them apart
# EN: pin 45 to R125 pad 2 and C117 pad 1, beside it
rnet = f.FindPadByNumber('45').GetNet()
for a, z in (((CX - 7.0, PY_(1)), (CX - 8.0, PY_(1))), ((CX - 8.0, PY_(1)), (CX - 8.0, 27.2 + R6)),
             ((CX - 8.0, 27.2 + R6), (XR, 27.2 + R6)), ((XR, 27.2 + R6), (XR, 29.9 - C6))):
    trk(pcbnew.B_Cu, P(*a), P(*z), 0.254, rnet)
# ground vias under the module: in the rows no lane uses (pins 1-2; the USB pair crosses at pins 13-14)
for vx, vy in ((-4.2, -5.55), (0, -5.55), (4.2, -5.55)):
    z = fpxy(vx, vy)
    if not via_spot(z, 'GND'):
        continue
    v = pcbnew.PCB_VIA(b); v.SetPosition(z); v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3)); v.SetNet(gnd)
    v.SetLocked(True); b.Add(v)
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
# every unlocked run of a rerouted signal net goes, not just the piece by the module: half-cut leftovers wall the
# module in.  Power nets (plan widths, hand-widened since) and VCC33 keep their copper; locked copper and the lanes
# above (locked) stay.
POWER = set(json.load(open(os.path.join(os.path.dirname(os.path.abspath(PCB)), 'plan.json'))).get('width', {})) | {'VCC33', '/core/VBUS'}
def near(t):                                               # within reach of the module: far-off runs (POWER_PIN's
    ends = [t.GetPosition()] if t.GetClass() == 'PCB_VIA' else [t.GetStart(), t.GetEnd()]   # U103-U112 link) stay
    return any(abs(ToMM(e.x) - CX) < 16.0 for e in ends)
for t in list(b.GetTracks()):
    if not t.IsLocked() and t.GetNetname() in route and t.GetNetname() not in POWER and near(t):
        b.Remove(t)
# the master's own copper left hanging where an E73 pad was is pruned by eco_s3_prune.py, run on the saved board
# below (in its own process: pcbnew's proxies of this board go bad after renamenets)
route = sorted(n for n in route if not n.startswith('unconnected-'))
b.BuildConnectivity()
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
import subprocess
keep = {'/core/D+', '/core/D-'}                            # J101's USB pair runs: kept, the router takes them on
json.dump({'orig': ORIG, 'route': sorted(set(route) - keep)}, open(PCB + '.s3prune.json', 'w'))
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'eco_s3_prune.py'), PCB,
                PCB + '.s3prune.json'], check=True)
os.remove(PCB + '.s3prune.json')
base = json.load(open(os.path.join(os.path.dirname(os.path.abspath(PCB)), 'plan.json')))
width = dict(base.get('width', {}))
width['/core/VDD_3V3'] = 0.4
# the module's laned nets first (their lanes end at the far pad column; a matrix run along that column would wall
# them in), then the USB pair, the matrix and the rest
first = {mapping.get(n, n) for n in BUS_NETS} | {'/core/LINK_TX', '/core/LINK_RX', '/core/USB_VBUS', '/core/RESET'}
order = sorted(route, key=lambda n: (0 if n in first else 1 if n in ('/core/D+', '/core/D-') else 2 if n.startswith(('COL', 'ROW')) else 3, n))
json.dump({'rip': [], 'route': order, 'connect': {}, 'width': width, 'nogo': base.get('nogo', [])},
          open(PCB + '.s3plan.json', 'w'), indent=1)
print('%s: U101 -> ESP32-S3-MINI-1 at (%.2f, %.2f); %d copper items removed; new %s; route %d nets: %s'
      % (PCB, CX, CY, len(REMOVE), sorted(new), len(order), order))
