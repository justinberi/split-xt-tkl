"""Copper keep-outs under the mounting-hole screw heads (review 11): a round rule area 'hole X Y' (no tracks, no vias;
pads and pour allowed) of radius R around every M2.5 hole H* that has none, so no signal runs under a 4.7 mm ISO 7380
head or a 5 mm standoff.  gen_tkl.add_holes uses add(); for a routed board, rip the nets inside and re-route.
KiCad python:  python3.11 hole_keepouts.py BOARD.kicad_pcb [R=2.75]"""
import sys, math
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I


def add(b, x, y, r=2.75):
    """rule area of radius r (mm) at board (x, y) mm; returns the zone (already added)"""
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True); z.SetZoneName('hole %g %g' % (round(x, 3), round(y, 3)))
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False); z.SetDoNotAllowZoneFills(False)
    for k in range(32):        # AppendCorner: SetOutline() of a python-owned SHAPE_POLY_SET crashes on save (this build)
        a = 2 * math.pi * k / 32
        z.AppendCorner(VECTOR2I(FromMM(x + r * math.cos(a)), FromMM(y + r * math.sin(a))), -1)
    b.Add(z)
    return z


if __name__ == '__main__':
    b = pcbnew.LoadBoard(sys.argv[1]); R = float(sys.argv[2]) if len(sys.argv) > 2 else 2.75
    zones = [z for z in list(b.Zones()) if z.GetIsRuleArea()]
    new = []
    for f in list(b.GetFootprints()):
        if not (f.GetReference().startswith('H') and f.GetReference()[1:].isdigit()):
            continue
        c = f.GetPosition()
        if any(z.Outline().Contains(c) for z in zones):
            continue
        new.append((f.GetReference(), ToMM(c.x), ToMM(c.y)))
    for ref, x, y in new:
        add(b, x, y, R)
    b.Save(sys.argv[1])
    print('hole_keepouts: added', [(r, round(x, 2), round(y, 2)) for r, x, y in new])
