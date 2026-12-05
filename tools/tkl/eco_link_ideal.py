"""Split TKL ECO: D102 (1N5819W, link-port VBUS diode) -> U111 LM66100 (SC-70-6 ideal diode) on a routed core bar.

KiCad python:  python3.11 eco_link_ideal.py BOARD.kicad_pcb LIB.pretty
Works on either bar (the left bar is the mirror image: LINK on the +x side) and on a half that carries one.
Local frame: u along the old diode from its LINK pad (u < 0) to its VBUS pad (u > 0), y as on the board.
A bottom-side SC-70-6 has one handedness, so the two mirrored bars need two pin patterns (the first that fits is used):
 A  pin columns across u     1 VIN/LINK (-0.84,-0.65)  2 GND (-0.84,0)  3 CE/VBUS (-0.84,0.65)
                             6 VOUT/VBUS (0.84,-0.65)  5 ST/GND (0.84,0)  4 NC/VBUS (0.84,0.65)
    VBUS: 6 -> (1.75,-0.65) -> (1.75,0.65) -> 4; CE bridge 3 -> 4 under the body; feed at (1.75,0.65)
    GND: bridge 2 -> 5; 2 -> new via (-2.1, 0)
 B  pin rows across y        1 VIN/LINK (-0.65,-0.84)  2 GND (0,-0.84)  3 CE/VBUS (0.65,-0.84)
                             6 VOUT/VBUS (-0.65,0.84)  5 ST/GND (0,0.84)  4 NC/VBUS (0.65,0.84)
    VBUS: 6 -> (-0.65,1.95) -> (0.65,1.95) -> 4; bridge 3 -> 4; feed at (1.4,0.84)
    GND: bridge 2 -> 5; 2 -> new via (-0.15,-1.9)
* LINK_VBUS: the 0.6 mm track that ended in the old anode pad is trimmed back until it clears the other pins, then a
  0.35 mm neck joins pin 1
* the old VBUS feed tracks are re-pointed to the feed point (<= 0.5 mm); stubs < 0.2 mm that only touched the old pad go
* GND stitching vias that the new pads or tracks hit are removed
"""
import sys
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

path, lib = sys.argv[1:3]
b = pcbnew.LoadBoard(path)
d = b.FindFootprintByReference('D102')
assert d is not None, 'no D102'
c = d.GetPosition()
pk = d.FindPadByNumber('2').GetPosition()          # anode = LINK_VBUS
s = 1 if pk.x < c.x else -1                         # x = cx + s * u: LINK at u < 0
cx, cy = ToMM(c.x), ToMM(c.y)
W = lambda u, y: VECTOR2I(FromMM(cx + s * u), FromMM(cy + y))
net = lambda n: b.FindNet(n)
LINK, VBUS, GND = net('/core/LINK_VBUS'), net('/core/VBUS'), net('GND')
assert LINK and VBUS and GND
old_pads = [(p.GetNumber(), p.GetBoundingBox()) for p in d.Pads()]
dpath, sheetname, sheetfile = d.GetPath(), d.GetSheetname(), d.GetSheetfile()

# tracks that ended in the old pads
in_old = lambda pt: any(bb.Contains(pt) for _, bb in old_pads)
link_trk, vbus_trk, drop = [], [], []
for t in list(b.GetTracks()):
    if t.GetClass() == 'PCB_VIA' or not t.IsOnLayer(pcbnew.B_Cu):
        continue
    for end, other in ((t.GetStart(), t.GetEnd()), (t.GetEnd(), t.GetStart())):
        if in_old(end):
            if t.GetNetCode() == LINK.GetNetCode():
                link_trk.append((t, end, other))
            elif t.GetNetCode() == VBUS.GetNetCode():
                (vbus_trk if not in_old(other) else drop).append((t, end, other))
            break
assert len(link_trk) == 1, link_trk
b.Remove(d)

# the new part
fp = pcbnew.FootprintLoad(lib, 'SOT-363_SC-70-6')
fp.SetReference('U111'); fp.SetValue('LM66100DCKR')
for k, v in (('LCSC', 'C2869734'), ('MPN', 'LM66100DCKR'), ('Manufacturer', 'Texas Instruments'),
             ('Datasheet', 'https://www.ti.com/lit/ds/symlink/lm66100.pdf')):
    fp.SetField(k, v)
for fl in fp.GetFields():
    if not (fl.IsReference() or fl.IsValue()):
        fl.SetVisible(False); fl.SetLayer(pcbnew.B_Fab)
fp.SetFPIDAsString('zx66core:SOT-363_SC-70-6')
b.Add(fp)
fp.SetPosition(c)
fp.Flip(c, pcbnew.FLIP_DIRECTION_TOP_BOTTOM if hasattr(pcbnew, 'FLIP_DIRECTION_TOP_BOTTOM') else False)
PAT = {'A': {'1': (-0.8375, -0.65), '6': (0.8375, -0.65), '3': (-0.8375, 0.65)},
       'B': {'1': (-0.65, -0.8375), '6': (-0.65, 0.8375), '3': (0.65, -0.8375)}}
pat = None
for pat_, want in PAT.items():
    for ang in (0, 90, 180, 270):
        fp.SetOrientationDegrees(ang)
        if all((fp.FindPadByNumber(n).GetPosition() - W(*uv)).EuclideanNorm() < 2000 for n, uv in want.items()):
            pat = pat_
            break
    if pat:
        break
else:
    raise SystemExit('no orientation fits either pin pattern')
p = dpath.AsString().rsplit('/', 1)[0]
import uuid
NS = uuid.UUID('5b3c2a71-0f4e-4d8b-9a26-7c1e0d3f9b42')            # core_sch.py uid()
fp.SetPath(pcbnew.KIID_PATH('%s/%s' % (p, uuid.uuid5(NS, 'U111'))))
fp.SetSheetname(sheetname); fp.SetSheetfile(sheetfile)
for n, nt in (('1', LINK), ('2', GND), ('3', VBUS), ('4', VBUS), ('5', GND), ('6', VBUS)):
    fp.FindPadByNumber(n).SetNet(nt)
fp.Reference().SetVisible(False)
pads = list(fp.Pads())


def track(a, z, w, n):
    t = pcbnew.PCB_TRACK(b); t.SetStart(a); t.SetEnd(z); t.SetWidth(FromMM(w)); t.SetLayer(pcbnew.B_Cu); t.SetNet(n); b.Add(t)
    return t


def clear(shape, nc, lim=0.17):
    for q in pads:
        if q.GetNetCode() != nc and q.GetEffectiveShape(pcbnew.B_Cu).Collide(shape, FromMM(lim)):
            return False
    return True


# LINK: trim back along the track until a 0.6 mm end clears the other pins, then neck into pin 1
t, end, other = link_trk[0]
L = (end - other).EuclideanNorm()
w0 = t.GetWidth()
for k in range(1, 200):
    f = max(0.0, 1 - k * FromMM(0.05) / L)
    e = VECTOR2I(int(other.x + (end.x - other.x) * f), int(other.y + (end.y - other.y) * f))
    neck = pcbnew.SHAPE_SEGMENT(e, fp.FindPadByNumber('1').GetPosition(), FromMM(0.35))
    if clear(pcbnew.SHAPE_SEGMENT(other, e, w0), LINK.GetNetCode()) and clear(neck, LINK.GetNetCode()):
        break
else:
    raise SystemExit('LINK track: no clear trim point')
if t.GetStart() == end:
    t.SetStart(e)
else:
    t.SetEnd(e)
track(e, fp.FindPadByNumber('1').GetPosition(), 0.35, LINK)

# VBUS loop, CE bridge, feed
stubs = [x for x in vbus_trk if (x[1] - x[2]).EuclideanNorm() < FromMM(0.2)]
vbus_trk = [x for x in vbus_trk if x not in stubs]
for tt, _, _ in drop + stubs:
    b.Remove(tt)
P = lambda n: fp.FindPadByNumber(n).GetPosition()
if pat == 'A':
    a6, a4 = W(1.75, -0.65), W(1.75, 0.65)
    loop = [(P('6'), a6), (a6, a4), (a4, P('4'))]
    gv = W(-2.1, 0.0)
else:
    a6, a5, a4 = W(-0.65, 1.95), W(0.65, 1.95), W(1.4, 0.8375)
    loop = [(P('6'), a6), (a6, a5), (a5, P('4')), (P('4'), a4)]
    gv = W(-0.15, -1.9)
for x, y in loop:
    track(x, y, 0.3, VBUS)
track(P('3'), P('4'), 0.25, VBUS)
for tt, end, other in vbus_trk:
    if tt.GetStart() == end:
        tt.SetStart(a4)
    else:
        tt.SetEnd(a4)
    tt.SetWidth(min(tt.GetWidth(), FromMM(0.5)))
# GND bridge and via
track(P('2'), P('5'), 0.25, GND)
track(P('2'), gv, 0.3, GND)
v = pcbnew.PCB_VIA(b); v.SetPosition(gv); v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3)); v.SetNet(GND); b.Add(v)
# stitching vias in the way
newcu = [q.GetEffectiveShape(pcbnew.B_Cu) for q in pads if q.GetNetCode() != GND.GetNetCode()]
newcu += [pcbnew.SHAPE_SEGMENT(x, y, FromMM(0.3)) for x, y in loop + [(P('3'), P('4'))]]
gone = []
for t in list(b.GetTracks()):
    if t.GetClass() == 'PCB_VIA' and t.GetNetCode() == GND.GetNetCode() and t is not v:
        sh = pcbnew.SHAPE_CIRCLE(t.GetPosition(), t.GetWidth(pcbnew.F_Cu) // 2)
        if any(x.Collide(sh, FromMM(0.17)) for x in newcu):
            gone.append((round(ToMM(t.GetPosition().x), 2), round(ToMM(t.GetPosition().y), 2))); b.Remove(t)
b.Save(path)
print('U111 pattern %s at (%.2f, %.2f) rot %d; LINK trimmed to (%.2f, %.2f); GND via (%.2f, %.2f); removed GND vias %s'
      % (pat, cx, cy, fp.GetOrientationDegrees(), ToMM(e.x), ToMM(e.y), ToMM(gv.x), ToMM(gv.y), gone))
