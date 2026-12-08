"""Split TKL review 23, design review 1 fixes on a board.

KiCad python:  python3.11 eco_holes_pulldown.py BOARD.kicad_pcb L|R [keepouts]

1. R124 (100k 0402, U113 input pull-down: eco_u113_pulldown_sch.py) on B, 1.0 mm below U113's P0.20 route, pads in a
   column: pad 1 joins the route (the route's segment is split there), pad 2 lands in the GND pour.  Layout L / R as in
   eco_led102_buffer.py (left halves and core-bar-left / the right ones).
2. With 'keepouts' (the halves; the bars have no mounting holes of their own here): the 'hole X Y' copper keep-outs
   (hole_keepouts.py, no tracks or vias within 2.75 mm) follow the holes eco_fasteners.py moved: keep-outs with no
   H* hole at their centre are deleted, holes with none get one.  Prints every track or via now inside a keep-out
   (fix those by hand: see the review-23 notes).
Zones refilled.  Idempotent.
"""
import os
import sys
import uuid
import pcbnew
from pcbnew import FromMM, ToMM
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hole_keepouts

PCB, LAY = sys.argv[1:3]
KEEP = 'keepouts' in sys.argv[3:]
b = pcbnew.LoadBoard(PCB)
u = b.FindFootprintByReference('U113')
O = u.GetPosition()
V = lambda x, y: pcbnew.VECTOR2I(O.x + FromMM(x), O.y + FromMM(y))
R = lambda v: (round(ToMM(v.x - O.x), 2), round(ToMM(v.y - O.y), 2))
keep = []
if b.FindFootprintByReference('R124') is None:
    YR = {'L': -2.25, 'R': -2.3}[LAY]            # the P0.20 route's horizontal run under U113 (relative y)
    XR, YC = 1.1, YR - 1.0                        # R124 centre: pads at YC -/+ 0.51
    seg = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() == '/core/P0.20' and t.GetLayer() == pcbnew.B_Cu
           and R(t.GetStart())[1] == YR and R(t.GetEnd())[1] == YR and min(R(t.GetStart())[0], R(t.GetEnd())[0]) < XR < max(R(t.GetStart())[0], R(t.GetEnd())[0])]
    assert len(seg) == 1, (PCB, 'P0.20 run', len(seg))
    s = seg[0]
    a, c = pcbnew.VECTOR2I(s.GetStart()), pcbnew.VECTOR2I(s.GetEnd())   # copies: Get* return live references
    s.SetEnd(V(XR, YR))
    t2 = pcbnew.PCB_TRACK(b); t2.SetLayer(pcbnew.B_Cu); t2.SetWidth(s.GetWidth()); t2.SetNet(s.GetNet())
    t2.SetStart(V(XR, YR)); t2.SetEnd(c); b.Add(t2)
    f = pcbnew.FootprintLoad(os.path.join(os.path.dirname(PCB), '..', 'lib', 'zx66core.pretty'), 'R_0402_1005Metric')
    f.SetFPID(pcbnew.LIB_ID('zx66core', 'R_0402_1005Metric'))
    f.SetPosition(V(XR, YC)); b.Add(f); f.Flip(V(XR, YC), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for ang in (0, 90, 180, 270):
        f.SetOrientationDegrees(ang)
        p = {q.GetNumber(): R(q.GetPosition()) for q in f.Pads()}
        if abs(p['1'][0] - XR) < 0.01 and abs(p['1'][1] - (YC + 0.51)) < 0.01:
            break
    else:
        raise SystemExit((PCB, 'R124 orientation', p))
    f.SetReference('R124'); f.SetValue('100K')
    f.SetPath(pcbnew.KIID_PATH(u.GetPath().AsString().rsplit('/', 1)[0] + '/' + str(uuid.uuid5(uuid.NAMESPACE_URL, 'split-tkl/R124/sym'))))
    f.SetSheetname(u.GetSheetname()); f.SetSheetfile(u.GetSheetfile())
    for k, v in (('LCSC', 'C25741'), ('MPN', '0402WGF1003TCE'), ('Manufacturer', 'UNI-ROYAL(Uniroyal Elec)')):
        f.SetField(k, v)
    for fld in f.GetFields():
        if fld.GetName() not in ('Reference', 'Value'):
            fld.SetVisible(False)
        if fld.GetLayer() == pcbnew.B_SilkS:
            fld.SetLayer(pcbnew.B_Fab)
    for q in f.Pads():
        q.SetNet(b.FindNet('/core/P0.20' if q.GetNumber() == '1' else 'GND'))
    t3 = pcbnew.PCB_TRACK(b); t3.SetLayer(pcbnew.B_Cu); t3.SetWidth(s.GetWidth()); t3.SetNet(s.GetNet())
    t3.SetStart(V(XR, YR)); t3.SetEnd(V(XR, YC + 0.51)); b.Add(t3)
    print(PCB, 'R124 added, orientation', ang)
if KEEP:
    holes = {f.GetReference(): f.GetPosition() for f in b.GetFootprints()
             if f.GetReference()[:1] == 'H' and f.GetReference()[1:].isdigit()}
    areas = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName().startswith('hole ')]
    for z in areas:
        _, x, y = z.GetZoneName().split()
        c = pcbnew.VECTOR2I(FromMM(float(x)), FromMM(float(y)))
        if not any((h - c).EuclideanNorm() < FromMM(0.05) for h in holes.values()):
            keep.append(z); b.Remove(z); print('  keep-out removed', z.GetZoneName())
    areas = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName().startswith('hole ')]
    for ref, h in sorted(holes.items()):
        if not any(z.Outline().Contains(h) for z in areas):
            z = hole_keepouts.add(b, ToMM(h.x), ToMM(h.y)); print('  keep-out added', ref, z.GetZoneName())
    for ref, h in sorted(holes.items()):
        for t in b.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T:
                d = ToMM((t.GetPosition() - h).EuclideanNorm()) - ToMM(t.GetWidth(pcbnew.F_Cu)) / 2
            else:
                seg = pcbnew.SEG(t.GetStart(), t.GetEnd())
                d = ToMM(seg.Distance(h)) - ToMM(t.GetWidth()) / 2
            if d < 2.75:
                print('  INSIDE', ref, 'via' if t.Type() == pcbnew.PCB_VIA_T else t.GetLayerName(), t.GetNetname(),
                      'edge %.3f mm from the hole centre' % d, (round(ToMM(t.GetStart().x), 3), round(ToMM(t.GetStart().y), 3)), (round(ToMM(t.GetEnd().x), 3), round(ToMM(t.GetEnd().y), 3)))
b.BuildConnectivity()
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
print(PCB, 'saved')
