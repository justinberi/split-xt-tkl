"""Split TKL review 9 ECO on a routed bar master: the LED-rail boost U112 (TPS61023) with L101, C114-C116, R122, R123.

KiCad python:  python3.11 eco_boost.py BOARD.kicad_pcb LIB.pretty CX CY      (CX, CY: bar mm of U112's centre)
* U103.5 and C108.1 move from LDO_IN to VBOOST; every LDO_IN track / via is removed (incroute re-routes LDO_IN,
  VBOOST and P0.03 afterwards; plan written to BOARD.boostplan.json).
* The boost cell is placed and its power loop hand-routed (datasheet 10.1 / figure 10-1): local frame (lx, ly) of
  the flipped part at 0 deg, board = C + (lx, ly).  Pins: VIN (-0.713, -0.5), EN (-0.713, 0), FB (-0.713, 0.5),
  GND (0.713, -0.5), SW (0.713, 0), VOUT (0.713, 0.5).
    L101 across the part above it (VIN side left, SW right), SW leaves pin 5 inwards under the body;
    C115 (out) right of the part on VOUT / GND; C114 (in) left of L101's VIN pad;
    R122 / C116 (VBOOST -> FB) and R123 (FB -> GND) on the left; GND vias at C115, C114 and R123.
* Copper of other nets inside the cell's box stops the ECO (GND stitching vias there are removed).
"""
import sys, os, json, uuid
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

path, lib, CX, CY = sys.argv[1], sys.argv[2], float(sys.argv[3]) + 20, float(sys.argv[4]) + 20
b = pcbnew.LoadBoard(path)
assert b.FindFootprintByReference('U112') is None, 'already applied'
NS = uuid.UUID('5b3c2a71-0f4e-4d8b-9a26-7c1e0d3f9b42')
P = lambda lx, ly: VECTOR2I(FromMM(CX + lx), FromMM(CY + ly))
net = lambda n: b.FindNet(n if n == 'GND' else '/core/' + n)
for n in ('VBOOST', 'BOOST_SW', 'BOOST_FB'):
    if b.FindNet('/core/' + n) is None:
        ni = pcbnew.NETINFO_ITEM(b, '/core/' + n); b.Add(ni)
GND, LDO, VB, SW, FB, EN = net('GND'), net('LDO_IN'), net('VBOOST'), net('BOOST_SW'), net('BOOST_FB'), net('P0.03')

# --- the box the cell occupies (local), cleared of GND stitching vias; anything else stops the ECO
BOX = (-6.9, -5.0, 4.1, 1.9)
x0, y0, x1, y1 = (FromMM(v) for v in (CX + BOX[0], CY + BOX[1], CX + BOX[2], CY + BOX[3]))
inbox = lambda p: x0 <= p.x <= x1 and y0 <= p.y <= y1
kill, block = [], []
for t in b.GetTracks():
    pts = [t.GetPosition()] if t.GetClass() == 'PCB_VIA' else [t.GetStart(), t.GetEnd()]
    if t.GetClass() == 'PCB_TRACK' and t.GetLayer() == pcbnew.F_Cu:
        continue                       # top-side tracks don't touch bottom parts (vias are checked below)
    seg_in = any(inbox(p) for p in pts) or (t.GetClass() == 'PCB_TRACK' and pcbnew.SEG(t.GetStart(), t.GetEnd()).Distance(VECTOR2I((x0 + x1) // 2, (y0 + y1) // 2)) < (x1 - x0) // 2 and
                                          any(inbox(VECTOR2I(int(t.GetStart().x + (t.GetEnd().x - t.GetStart().x) * k / 20), int(t.GetStart().y + (t.GetEnd().y - t.GetStart().y) * k / 20))) for k in range(21)))
    if not seg_in:
        continue
    if t.GetNetname() == 'GND' and t.GetClass() == 'PCB_VIA':
        kill.append(t)
    elif t.GetNetname().endswith('LDO_IN'):
        pass                           # removed with all LDO_IN copper below
    else:
        block.append((t.GetClass(), t.GetNetname(), round(ToMM(pts[0].x) - 20, 2), round(ToMM(pts[0].y) - 20, 2)))
for f in b.GetFootprints():
    if f.IsFlipped() and any(inbox(p.GetPosition()) for p in f.Pads()):
        block.append(('footprint', f.GetReference()))
if block:
    raise SystemExit('eco_boost: the cell box is not free: %s' % block[:12])
# (SWIG, this build: proxies returned after a Remove() lose their type, so every removal happens just before Save)
REMOVE = kill + [t for t in b.GetTracks() if t.GetNetname().endswith('LDO_IN')]
for r, pn in (('U103', '5'), ('C108', '1')):
    b.FindFootprintByReference(r).FindPadByNumber(pn).SetNet(VB)

sheet = b.FindFootprintByReference('U103').GetPath().AsString().rsplit('/', 1)[0]
src = b.FindFootprintByReference('U103')


def place(ref, fpname, value, lcsc, mpn, maker, pads, nets, datasheet=''):
    """pads: {pad number: (lx, ly)} for two of its pads; tries the four orientations of the flipped part"""
    f = pcbnew.FootprintLoad(lib, fpname)
    assert f is not None, fpname
    f.SetReference(ref); f.SetValue(value)
    for k, v in (('LCSC', lcsc), ('MPN', mpn), ('Manufacturer', maker), ('Datasheet', datasheet)):
        f.SetField(k, v)
    for fl in f.GetFields():
        if not (fl.IsReference() or fl.IsValue()):
            fl.SetVisible(False); fl.SetLayer(pcbnew.B_Fab)
    f.SetFPIDAsString('zx66core:' + fpname)
    b.Add(f)
    (n1, q1), (n2, q2) = list(pads.items())[:2]
    mid = VECTOR2I((P(*q1).x + P(*q2).x) // 2, (P(*q1).y + P(*q2).y) // 2)
    if ref == 'U112':
        mid = P(0, 0)
    f.SetPosition(mid)
    f.Flip(mid, pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    for ang in (0, 90, 180, 270):
        f.SetOrientationDegrees(ang)
        if all((f.FindPadByNumber(n).GetPosition() - P(*q)).EuclideanNorm() <= FromMM(0.03) for n, q in pads.items()):
            break
    else:
        raise SystemExit('%s: no orientation fits %s' % (ref, pads))
    for n, nt in nets.items():
        f.FindPadByNumber(n).SetNet(nt)
    f.SetPath(pcbnew.KIID_PATH('%s/%s' % (sheet, uuid.uuid5(NS, '%s|1' % ref))))
    f.SetSheetname(src.GetSheetname()); f.SetSheetfile(src.GetSheetfile())
    if ref.startswith(('C', 'R')):
        f.Reference().SetVisible(False)
    return f


place('U112', 'SOT-563', 'TPS61023DRLR', 'C919459', 'TPS61023DRLR', 'Texas Instruments',
      {'3': (-0.713, -0.5), '1': (-0.713, 0.5), '6': (0.713, 0.5)},
      {'1': FB, '2': EN, '3': LDO, '4': GND, '5': SW, '6': VB}, 'https://www.ti.com/lit/ds/symlink/tps61023.pdf')
LY_L = -3.2                                           # L101 centre (above the part)
place('L101', 'L_1008_2520Metric', '1uH', 'C370610', 'WPN252012E1R0MT', 'Sunlord',
      {'1': (-1.075, LY_L), '2': (1.075, LY_L)}, {'1': LDO, '2': SW})
CO = 2.35                                             # C115 x (right of the part, vertical)
place('C115', 'C_0805_2012Metric', '22uF 25V', 'C45783', 'CL21A226MAQNNNE', 'Samsung Electro-Mechanics',
      {'1': (CO, 0.95), '2': (CO, -0.95)}, {'1': VB, '2': GND})
CI = -3.05                                            # C114 x (left of L101, vertical)
place('C114', 'C_0805_2012Metric', '10uF', 'C15850', 'CL21A106KAYNNNE', 'Samsung Electro-Mechanics',
      {'1': (CI, LY_L + 0.95), '2': (CI, LY_L - 0.95)}, {'1': LDO, '2': GND})
RX, CX2 = -4.75, -5.95                                # R122 / R123 column, C116 column
place('R122', 'R0603', '510K', 'C23192', '0603WAF5103T5E', 'UNI-ROYAL(Uniroyal Elec)',
      {'2': (RX, 1.353), '1': (RX, -0.153)}, {'2': VB, '1': FB})
place('C116', 'C_0603_1608Metric', '330pF', 'C1664', 'CL10C331JB8NNNC', 'Samsung Electro-Mechanics',
      {'1': (CX2, 1.375), '2': (CX2, -0.175)}, {'1': VB, '2': FB})
place('R123', 'R0603', '82K', 'C23254', '0603WAF8202T5E', 'UNI-ROYAL(Uniroyal Elec)',
      {'2': (RX, -1.15), '1': (RX, -2.656)}, {'2': FB, '1': GND})


def trk(pts, w, n):
    for a, z in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*z)); t.SetWidth(FromMM(w)); t.SetLayer(pcbnew.B_Cu); t.SetNet(n); b.Add(t)


def via(lx, ly, n=GND):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(lx, ly)); v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3)); v.SetNet(n); b.Add(v)


# power loop
trk([(0.713, 0.0), (0.0, 0.0)], 0.25, SW)                      # SW: inwards under the body ...
trk([(0.0, 0.0), (0.0, -1.0)], 0.3, SW)
trk([(0.0, -1.0), (0.75, -1.75), (0.75, LY_L + 0.6)], 0.45, SW)  # ... up into L101 pad 2
trk([(-0.713, -0.5), (-0.95, -1.4), (-0.95, LY_L + 0.6)], 0.3, LDO)   # VIN -> L101 pad 1
trk([(CI, LY_L + 0.95), (-1.6, LY_L + 0.6)], 0.5, LDO)          # C114 -> L101 pad 1
trk([(0.713, 0.5), (1.4, 0.5)], 0.3, VB); trk([(1.4, 0.5), (CO, 0.95)], 0.5, VB)       # VOUT -> C115
trk([(0.713, -0.5), (1.4, -0.5)], 0.3, GND); trk([(1.4, -0.5), (CO, -0.95)], 0.5, GND)  # GND -> C115
via(CO + 1.3, -0.95); via(CO + 1.3, 0.1)                        # C115 / U112 GND to the plane
trk([(CO, -0.95), (CO + 1.3, -0.95)], 0.5, GND); trk([(CO + 1.3, -0.95), (CO + 1.3, 0.1)], 0.5, GND)
via(CI - 1.25, LY_L - 0.95); trk([(CI, LY_L - 0.95), (CI - 1.25, LY_L - 0.95)], 0.5, GND)   # C114 GND
via(RX, -3.45); trk([(RX, -2.656), (RX, -3.45)], 0.3, GND)      # R123 GND
# EN (P0.03): boxed in on B.Cu by VIN and FB -> escape via in the gap below C114 (the router joins it on F.Cu)
trk([(-0.713, 0.0), (-1.25, 0.0), (-1.75, -0.95)], 0.2, EN); via(-1.75, -0.95, EN)
# feedback
trk([(CO, 0.95), (CO, 1.35), (RX, 1.35)], 0.3, VB)               # VBOOST -> R122 top, across below the part
trk([(RX, 1.35), (CX2, 1.375)], 0.3, VB)                         # -> C116
trk([(-0.713, 0.5), (-1.3, 0.5), (-1.9, -0.15), (RX, -0.153)], 0.2, FB)   # FB pin -> R122 / R123 / C116
trk([(RX, -0.153), (CX2, -0.175)], 0.25, FB); trk([(RX, -0.153), (RX, -1.15)], 0.25, FB)
seen = set()
for t in REMOVE:
    if id(t) not in seen:
        seen.add(id(t)); b.Remove(t)
b.Save(path)
plan = {'route': ['/core/LDO_IN', '/core/VBOOST', '/core/P0.03'],
        'width': {'/core/LDO_IN': 0.5, '/core/VBOOST': 0.5, '/core/P0.03': 0.2}}
json.dump(plan, open(path + '.boostplan.json', 'w'))
print('eco_boost: U112 at bar (%.2f, %.2f); %d GND vias cleared; plan %s' % (CX - 20, CY - 20, len(kill), path + '.boostplan.json'))
