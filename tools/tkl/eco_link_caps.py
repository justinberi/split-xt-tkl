"""Split TKL ECO 2 on U111 (LM66100, placed by eco_link_ideal.py): N/C (pin 4) moves from VBUS to GND, and
100 nF capacitors C112 (VIN = LINK_VBUS) and C113 (VOUT = VBUS) go next to the part.

KiCad python:  python3.11 eco_link_caps.py BOARD.kicad_pcb LIB.pretty
Works on a bar master or a half (everything is placed relative to U111 and its pads).  The datasheet (SLVSEZ8A,
pin table) says N/C "can be tied to GND or left floating", and 11.1: "the input and output capacitors must be
placed close to the device".  Local frame as in eco_link_ideal.py (x = cx + s * u, LINK side at u < 0).
 A (pin columns across u, the left bar)
    - removed: CE bridge 3 -> 4, VBUS loop leg (1.75, 0.65) -> 4
    - CE: 3 -> (-0.84, 2.15) -> (1.75, 2.15) -> (1.75, 0.65) (the feed point); 4 -> 5 and 4 -> GND via (0.55, 1.45)
    - C113 vertical at u 2.05: VBUS pad y -1.04 -> (1.75, -0.65), GND pad y -2.0 -> new via (2.75, -1.6)
    - C112 vertical at u -2.0: LINK pad y -1.45 -> the LINK track at y -1.45, GND pad y -0.49 -> GND via (-2.1, 0)
 B (pin rows across y, the right bar)
    - removed: bridge 3 -> 4, loop leg (0.65, 1.95) -> 4, 4 -> feed (1.4, 0.84)
    - VBUS: loop (0.65, 1.95) -> (1.4, 1.95) -> feed; CE 3 -> (1.4, -0.84) -> feed; 4 -> 5
    - C113 vertical at u -1.7: VBUS pad y 0.85 -> pin 6, GND pad y 1.81 -> GND via (-2.55, 1.45)
    - C112 horizontal at y -0.15: LINK pad u -1.67 -> the LINK track end (-1.3, -0.6), GND pad u -2.63 -> GND via
      (-2.55, 1.45)
 (all courtyards clear of U108 / U111, all pads >= 0.15 mm from other-net copper on B.Cu, new vias clear on F.Cu)
"""
import sys, uuid
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

path, lib = sys.argv[1:3]
b = pcbnew.LoadBoard(path)
u = b.FindFootprintByReference('U111')
assert u is not None, 'no U111'
assert b.FindFootprintByReference('C112') is None, 'already applied'
P = lambda n: u.FindPadByNumber(n).GetPosition()
c = u.GetPosition()
cx, cy = ToMM(c.x), ToMM(c.y)
p1, p3, p6 = P('1'), P('3'), P('6')
if abs(p1.y - p6.y) < FromMM(0.05):                 # pins 1 and 6 side by side across u
    pat, s = 'A', (1 if p6.x > p1.x else -1)
else:
    pat, s = 'B', (1 if p3.x > p1.x else -1)
W = lambda uu, yy: VECTOR2I(FromMM(cx + s * uu), FromMM(cy + yy))
VBUS, LINK, GND = b.FindNet('/core/VBUS'), b.FindNet('/core/LINK_VBUS'), b.FindNet('GND')
assert u.FindPadByNumber('4').GetNetCode() == VBUS.GetNetCode(), 'U111.4 is not on VBUS: not the first ECO layout'
close = lambda a, z, tol=0.03: (a - z).EuclideanNorm() <= FromMM(tol)


def drop(a, z):
    for t in list(b.GetTracks()):
        if t.GetClass() == 'PCB_TRACK' and ((close(t.GetStart(), a) and close(t.GetEnd(), z)) or (close(t.GetStart(), z) and close(t.GetEnd(), a))):
            b.Remove(t)
            return
    raise SystemExit('track %s -> %s not found' % ((ToMM(a.x), ToMM(a.y)), (ToMM(z.x), ToMM(z.y))))


def track(a, z, w, n):
    t = pcbnew.PCB_TRACK(b); t.SetStart(a); t.SetEnd(z); t.SetWidth(FromMM(w)); t.SetLayer(pcbnew.B_Cu); t.SetNet(n); b.Add(t)


def via(p):
    v = pcbnew.PCB_VIA(b); v.SetPosition(p); v.SetWidth(FromMM(0.6)); v.SetDrill(FromMM(0.3)); v.SetNet(GND); b.Add(v)


src = b.FindFootprintByReference('C108')               # 100 nF 0402 on the same bar: fields to copy
NS = uuid.UUID('5b3c2a71-0f4e-4d8b-9a26-7c1e0d3f9b42')  # core_sch.py uid(); clone() gives the symbol uid(ref, 1)
sheet = u.GetPath().AsString().rsplit('/', 1)[0]


def cap(ref, net, pnet, pgnd):
    f = pcbnew.FootprintLoad(lib, 'C_0402_1005Metric')
    f.SetReference(ref); f.SetValue(src.GetValue())
    for k in ('LCSC', 'MPN', 'Manufacturer', 'Datasheet'):
        if src.HasField(k):
            f.SetField(k, src.GetFieldText(k))
    for fl in f.GetFields():
        if not (fl.IsReference() or fl.IsValue()):
            fl.SetVisible(False)
    f.SetFPIDAsString('zx66core:C_0402_1005Metric')
    b.Add(f)
    mid = VECTOR2I((pnet.x + pgnd.x) // 2, (pnet.y + pgnd.y) // 2)
    f.SetPosition(mid)
    f.Flip(mid, pcbnew.FLIP_DIRECTION_TOP_BOTTOM if hasattr(pcbnew, 'FLIP_DIRECTION_TOP_BOTTOM') else False)
    for ang in (0, 90, 180, 270):
        f.SetOrientationDegrees(ang)
        if close(f.FindPadByNumber('1').GetPosition(), pnet, 0.05):
            break
    else:
        raise SystemExit('%s: no orientation puts pad 1 at the %s spot' % (ref, net.GetNetname()))
    f.FindPadByNumber('1').SetNet(net); f.FindPadByNumber('2').SetNet(GND)
    f.SetPath(pcbnew.KIID_PATH('%s/%s' % (sheet, uuid.uuid5(NS, '%s|1' % ref))))
    f.SetSheetname(u.GetSheetname()); f.SetSheetfile(u.GetSheetfile())
    f.Reference().SetVisible(False)
    return f


u.FindPadByNumber('4').SetNet(GND)
P4, P5 = P('4'), P('5')
if pat == 'A':
    feed, a6 = W(1.75, 0.65), W(1.75, -0.65)
    drop(p3, P4); drop(feed, P4)
    for a, z in ((p3, W(-0.84, 2.15)), (W(-0.84, 2.15), W(1.75, 2.15)), (W(1.75, 2.15), feed)):
        track(a, z, 0.25, VBUS)
    track(P4, P5, 0.25, GND); track(P4, W(0.55, 1.45), 0.25, GND)
    c113 = cap('C113', VBUS, W(2.05, -1.04), W(2.05, -2.0))
    track(W(2.05, -1.04), a6, 0.3, VBUS)
    via(W(2.75, -1.6)); track(W(2.05, -2.0), W(2.75, -1.6), 0.3, GND)
    c112 = cap('C112', LINK, W(-2.0, -1.45), W(-2.0, -0.49))
    # the LINK track from the module side reaches pin 1 diagonally; join it at y = -1.45
    hit = None
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_TRACK' and t.GetNetCode() == LINK.GetNetCode() and t.GetLayer() == pcbnew.B_Cu:
            a, z = t.GetStart(), t.GetEnd()
            ya = FromMM(cy - 1.45)
            if min(a.y, z.y) <= ya <= max(a.y, z.y) and a.y != z.y and t.GetWidth() >= FromMM(0.5):
                x = a.x + (z.x - a.x) * (ya - a.y) / (z.y - a.y)
                hit = VECTOR2I(int(x), ya)
    assert hit is not None, 'LINK track at y -1.45 not found'
    track(W(-2.0, -1.45), hit, 0.3, LINK)
    track(W(-2.0, -0.49), W(-2.1, 0.0), 0.3, GND)
else:
    feed = W(1.4, 0.8375)
    drop(p3, P4); drop(W(0.65, 1.95), P4); drop(P4, feed)
    for a, z in ((W(0.65, 1.95), W(1.4, 1.95)), (W(1.4, 1.95), feed)):
        track(a, z, 0.3, VBUS)
    for a, z in ((p3, W(1.4, -0.8375)), (W(1.4, -0.8375), feed)):
        track(a, z, 0.25, VBUS)
    track(P4, P5, 0.25, GND)
    c113 = cap('C113', VBUS, W(-1.7, 0.85), W(-1.7, 1.81))
    track(W(-1.7, 0.85), p6, 0.3, VBUS)
    track(W(-1.7, 1.81), W(-2.55, 1.45), 0.3, GND)
    c112 = cap('C112', LINK, W(-1.67, -0.15), W(-2.63, -0.15))
    track(W(-1.67, -0.15), W(-1.3, -0.6), 0.3, LINK)
    track(W(-2.63, -0.15), W(-2.55, 1.45), 0.3, GND)
b.Save(path)
print('eco_link_caps: pattern %s; U111.4 -> GND; C112 at (%.2f, %.2f), C113 at (%.2f, %.2f)'
      % (pat, ToMM(c112.GetPosition().x), ToMM(c112.GetPosition().y), ToMM(c113.GetPosition().x), ToMM(c113.GetPosition().y)))
