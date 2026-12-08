"""Split TKL review 23 (the user's request): LED102 (a WS2812B-B-V6 used as the RGB chain's level shifter) becomes a
buffer, U113 SN74LV1T34DBVR (SOT-23-5, LCSC C100024).

KiCad python:  python3.11 eco_led102_buffer.py BOARD.kicad_pcb L|R

Why: the key LEDs (SK6812MINI-E) need 0.7 x VDD = 2.9-3.1 V at VCC_RGB 4.12-4.48 V, more than the nRF's 3.3 V gives.
LED102 was there to re-drive the data at VCC_RGB level; a single-supply translating buffer is the usual part: the
LV1T34 runs at 1.6-5.5 V, its input switches at ~2.0 V even at 5 V (TI SCLS743), and its input takes 5.5 V.  It saves
the 5050's ~1 mA dark current, its 1.57 mm height and a pixel the firmware had to skip.
Pin mapping (the schematic symbol keeps LED102's pin places and identity): VDD -> 5 VCC, DOUT -> 4 Y, VSS -> 3 GND,
DIN -> 2 A, 1 NC.
Placement: at LED102's centre, on B, rows along x: pads 5 VCC and 4 Y face VCC_RGB and R116, pads 1 NC, 2 A, 3 GND
face away.  Layout L (left, core-bar-left) and R (right, core-bar-right) route LED102 differently; for each, the old
stubs into the 5050's pads are replaced by the routes below (relative to the part's centre, B.Cu), and the GND
stitching vias under the old body that the new pads would hit are removed (the pour keeps GND joined).  Zones refilled.
Idempotent: a board without LED102 is left alone.
"""
import sys
import pcbnew
from pcbnew import FromMM, ToMM

PCB, LAY = sys.argv[1:3]
b = pcbnew.LoadBoard(PCB)
old = b.FindFootprintByReference('LED102')


def tidy(b):
    """U113 like the board's other parts: fields hidden on B.Fab (no silk text over the pads), the NC pad on the net the
    schematic gives an unconnected pin (parity)."""
    f = b.FindFootprintByReference('U113')
    for fld in f.GetFields():
        if fld.GetName() not in ('Reference', 'Value'):
            fld.SetVisible(False)
        if fld.GetLayer() == pcbnew.B_SilkS:
            fld.SetLayer(pcbnew.B_Fab)
        fld.SetMirrored(True)
    nn = 'unconnected-(U113-NC-Pad1)'
    n = b.FindNet(nn)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, nn); b.Add(n)
    [p.SetNet(n) for p in f.Pads() if p.GetNumber() == '1']


if old is None:
    tidy(b); b.Save(PCB)
    print(PCB, 'U113 tidied'); sys.exit(0)
assert old.GetFPIDAsString().endswith('TC5050RGB') and old.GetLayer() == pcbnew.B_Cu and old.GetOrientationDegrees() == 0
O = old.GetPosition()
V = lambda x, y: pcbnew.VECTOR2I(O.x + FromMM(x), O.y + FromMM(y))
R = lambda v: (round(ToMM(v.x - O.x), 2), round(ToMM(v.y - O.y), 2))
net = {p.GetNumber(): p.GetNet() for p in old.Pads()}             # 1 VDD, 2 DOUT, 3 VSS, 4 DIN
NETS = {'5': net['1'], '4': net['2'], '3': net['3'], '2': net['4']}
assert [NETS[k].GetNetname() for k in '5432'] == ['VCC_RGB', '/core/LED102_DOUT', 'GND', '/core/P0.20'], [NETS[k].GetNetname() for k in '5432']
PLAN = {
    'L': {'delete': [('B.Cu', '/core/LED102_DOUT', (2.7, 3.58), (-1.8, -1.18)), ('B.Cu', '/core/P0.20', (2.5, 1.65), (3.62, 1.89))],
          'vias': [(0.45, -0.55)],
          'add': [('VCC_RGB', 0.6, [(-2.5, 1.65), (-0.95, 1.65)]), ('VCC_RGB', 0.6, [(-1.8, 2.14), (-1.8, 1.65)]),
                  ('/core/LED102_DOUT', 0.25, [(0.95, 1.65), (2.7, 3.4), (2.7, 3.58)]),
                  ('/core/P0.20', 0.25, [(3.62, 1.89), (2.2, 0.47), (2.2, -2.25), (0.0, -2.25), (0.0, -1.1375)])]},
    'R': {'delete': [('B.Cu', '/core/LED102_DOUT', (-1.74, 2.64), (-1.43, 2.33)), ('B.Cu', '/core/LED102_DOUT', (-1.43, 2.33), (-1.43, -0.17)),
                     ('B.Cu', '/core/LED102_DOUT', (-1.43, -0.17), (-2.42, -1.18)), ('B.Cu', '/core/P0.20', (2.5, 1.65), (2.23, 0.53))],
          'vias': [(1.45, -1.82), (-1.15, -1.82)],
          'add': [('VCC_RGB', 0.6, [(-2.5, 1.65), (-0.95, 1.65)]),
                  ('/core/LED102_DOUT', 0.25, [(0.95, 1.65), (0.95, 2.64), (-1.74, 2.64)]),
                  ('/core/P0.20', 0.25, [(2.23, 0.53), (2.23, -2.3), (0.0, -2.3), (0.0, -1.1375)])]}}[LAY]
tracks = list(b.GetTracks())
gone = []
for lay, nn, a, c in PLAN['delete']:
    hit = [t for t in tracks if t.Type() != pcbnew.PCB_VIA_T and t.GetLayerName() == lay and t.GetNetname() == nn
           and {R(t.GetStart()), R(t.GetEnd())} == {a, c}]
    assert len(hit) == 1, (PCB, 'track', nn, a, c, len(hit))
    gone.append(hit[0]); b.Remove(hit[0])
for xy in PLAN['vias']:
    hit = [t for t in tracks if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == 'GND' and R(t.GetPosition()) == xy]
    assert len(hit) == 1, (PCB, 'GND via', xy, len(hit))
    gone.append(hit[0]); b.Remove(hit[0])
# the buffer: from the library, on B, oriented so the pads land where the routes expect them
f = pcbnew.FootprintLoad(__import__('os').path.join(__import__('os').path.dirname(PCB), '..', 'lib', 'zx66core.pretty'), 'SOT-23-5')
f.SetFPID(pcbnew.LIB_ID('zx66core', 'SOT-23-5'))
f.SetPosition(O)
b.Add(f)                                                  # on the board first: Flip needs its layer stack
f.Flip(O, pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
want = {'5': (-0.95, 1.1375), '4': (0.95, 1.1375), '3': (0.95, -1.1375), '2': (0.0, -1.1375), '1': (-0.95, -1.1375)}
for a in (0, 90, 180, 270):
    f.SetOrientationDegrees(a)
    got = {p.GetNumber(): R(p.GetPosition()) for p in f.Pads()}
    if all(abs(got[k][0] - v[0]) < 0.01 and abs(got[k][1] - v[1]) < 0.01 for k, v in want.items()):
        break
else:
    raise SystemExit((PCB, 'no orientation puts the pads where the routes expect', got))
f.SetReference('U113'); f.SetValue('SN74LV1T34DBVR')
f.SetPath(old.GetPath()); f.SetSheetname(old.GetSheetname()); f.SetSheetfile(old.GetSheetfile())
f.SetAttributes(old.GetAttributes())
for k, v in (('LCSC', 'C100024'), ('MPN', 'SN74LV1T34DBVR'), ('Manufacturer', 'Texas Instruments'),
             ('Datasheet', 'https://www.ti.com/lit/ds/symlink/sn74lv1t34.pdf')):
    f.SetField(k, v)
for p in f.Pads():
    if p.GetNumber() in NETS:
        p.SetNet(NETS[p.GetNumber()])
gone.append(old); b.Remove(old)
for nn, w, pts in PLAN['add']:
    n = b.FindNet(nn)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetLayer(pcbnew.B_Cu); t.SetWidth(FromMM(w)); t.SetNet(n)
        t.SetStart(V(x0, y0)); t.SetEnd(V(x1, y1)); b.Add(t)
tidy(b)
b.BuildConnectivity()
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
print(PCB, 'LED102 -> U113 SN74LV1T34DBVR, orientation', a, 'layout', LAY)
