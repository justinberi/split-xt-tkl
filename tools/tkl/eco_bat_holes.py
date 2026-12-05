"""Split TKL review 9 ECO on a bar master: battery pads J103 turned 90 degrees (pads stacked vertically, easier to
reach from the battery and to strain-relieve), and keep-outs for the mounting holes the halves place in the bar.

KiCad python:  python3.11 eco_bat_holes.py BOARD.kicad_pcb SIDE        (bar mm = board mm - 20)
* J103: BAT_RAW (pad 2) on top, GND (pad 1) below, 3 mm pitch; its BAT_RAW stub is re-drawn to the old joint.
* Holes (layout_tkl_split.HOLES_BAR, bar mm): GND stitching vias within KEEP + 0.3 mm are removed and a round rule
  area (no tracks, no vias; pads and pour allowed) of radius KEEP is added; place_bar copies it into the halves,
  where gen_tkl.add_holes puts the M2.5 hole.  Tracks of a low-speed signal net (CC / LINK_CC) in the way: all of
  that net's copper is removed and the net is listed in BOARD.holeplan.json for incroute (the keep-out is an
  obstacle there).  Other copper in the way stops the ECO.
"""
import sys, os, math, json
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import layout_tkl_split as LY

path, side = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(path)
P = lambda x, y: VECTOR2I(FromMM(x + 20), FromMM(y + 20))
KEEP = 3.0
J = {'left': {'c': (7.6, 12.5), 'old': (5.95, 11.512, 8.2, 9.262), 'new': [(7.6, 11.0), (7.6, 9.862), (8.2, 9.262)]},
     'right': {'c': (88.5, 12.5), 'old': (89.013, 11.512, 86.7, 9.2), 'new': [(88.5, 11.0), (86.7, 9.2)]}}[side]

f = b.FindFootprintByReference('J103')
if abs(ToMM(f.GetPosition().x) - 20 - J['c'][0]) > 0.01 or f.GetOrientationDegrees() == 0:
    old = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and
           max(abs(ToMM(v) - 20 - w) for v, w in zip((t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y), J['old'])) < 0.01]
    assert len(old) == 1, ('BAT_RAW stub', len(old))
    w, lay, net = old[0].GetWidth(), old[0].GetLayer(), old[0].GetNet()
    b.Remove(old[0])
    f.SetPosition(P(*J['c']))
    for ang in (90, 270, -90):
        f.SetOrientationDegrees(ang)
        if ToMM(f.FindPadByNumber('2').GetPosition().y) < ToMM(f.FindPadByNumber('1').GetPosition().y):
            break
    p2 = f.FindPadByNumber('2').GetPosition()
    assert abs(ToMM(p2.x) - 20 - J['new'][0][0]) < 0.02 and abs(ToMM(p2.y) - 20 - J['new'][0][1]) < 0.02, (ToMM(p2.x) - 20, ToMM(p2.y) - 20)
    for a, z in zip(J['new'], J['new'][1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*z)); t.SetWidth(w); t.SetLayer(lay); t.SetNet(net); b.Add(t)
    print('J103 -> bar (%.2f, %.2f) at %g deg' % (J['c'][0], J['c'][1], f.GetOrientationDegrees()))

RIPPABLE = {'CC1', 'CC2', 'LINK_CC1', 'LINK_CC2'}
ripped = set()
TR = list(b.GetTracks())   # SWIG (this build): removing items mid-loop breaks the proxies; remove / add at the end
REMOVE, ZONES = [], []
have = {z.GetZoneName() for z in list(b.Zones()) if z.GetIsRuleArea()}
for hole in LY.HOLES_BAR[side]:
    hx, hy = hole[:2]; KEEP = hole[2] if len(hole) > 2 else 3.0
    c = P(hx, hy)
    if 'hole %g %g' % (hx, hy) in have:
        continue
    kill, block = [], []
    for t in TR:
        if t.GetClass() == 'PCB_VIA':
            d = ToMM((t.GetPosition() - c).EuclideanNorm()) - ToMM(t.GetWidth(pcbnew.F_Cu)) / 2
            if d < KEEP + 0.3:
                (kill if t.GetNetname() == 'GND' else block).append(t)
        elif ToMM(pcbnew.SEG(t.GetStart(), t.GetEnd()).Distance(c)) - ToMM(t.GetWidth()) / 2 < KEEP:
            block.append(t)
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() != 'GND' and ToMM((p.GetPosition() - c).EuclideanNorm()) < KEEP + 1.0:
                block.append(p)
    rip = {x.GetNetname() for x in block if x.GetClass() in ('PCB_TRACK', 'PCB_ARC', 'PCB_VIA')
           and x.GetNetname().rsplit('/', 1)[-1] in RIPPABLE}
    if rip and all(x.GetNetname() in rip for x in block):
        REMOVE.extend(t for t in TR if t.GetNetname() in rip)
        ripped |= rip
        block = []
        kill = [t for t in kill if t.GetNetname() == 'GND']
    if block:
        raise SystemExit('hole (%g, %g): in the way %s' % (hx, hy, [(x.GetClass(), x.GetNetname()) for x in block]))
    REMOVE.extend(kill)
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True); z.SetZoneName('hole %g %g' % (hx, hy))
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False); z.SetDoNotAllowZoneFills(False)
    for k in range(32):         # (SetOutline() takes ownership of a python-owned SHAPE_POLY_SET: crash on save)
        a = 2 * math.pi * k / 32
        z.AppendCorner(VECTOR2I(FromMM(hx + 20 + KEEP * math.cos(a)), FromMM(hy + 20 + KEEP * math.sin(a))), -1)
    ZONES.append(z)
    print('hole keep-out at bar (%g, %g): %d GND vias removed' % (hx, hy, len(kill)))
want = {'hole %g %g' % tuple(h[:2]) for h in LY.HOLES_BAR[side]}
stale = [z for z in list(b.Zones()) if z.GetIsRuleArea() and z.GetZoneName().startswith('hole ') and z.GetZoneName() not in want]
for z in stale:
    print('stale keep-out removed:', z.GetZoneName())
REMOVE.extend(stale)
seen = set()
for t in REMOVE:
    if id(t) not in seen:
        seen.add(id(t)); b.Remove(t)
for z in ZONES:
    b.Add(z)
b.Save(path)
if ripped:
    json.dump({'route': sorted(ripped), 'width': {}}, open(path + '.holeplan.json', 'w'))
    print('ripped for re-routing:', sorted(ripped), '->', path + '.holeplan.json')
