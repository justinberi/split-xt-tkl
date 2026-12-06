"""List what a regenerated half changes: footprints whose position / orientation / footprint differ between two
generated boards, plus Edge.Cuts and rule-area differences.   KiCad python: gen_diff.py OLD.kicad_pcb NEW.kicad_pcb"""
import sys, pcbnew
from pcbnew import ToMM
def fps(p):
    b = pcbnew.LoadBoard(p)
    d = {f.GetReference(): (round(ToMM(f.GetPosition().x), 3), round(ToMM(f.GetPosition().y), 3),
                            round(f.GetOrientationDegrees(), 1), str(f.GetFPID().GetLibItemName()), f.GetValue()) for f in b.GetFootprints()}
    e = sorted((round(ToMM(s.GetStart().x), 2), round(ToMM(s.GetStart().y), 2), round(ToMM(s.GetEnd().x), 2), round(ToMM(s.GetEnd().y), 2))
               for s in b.GetDrawings() if s.GetLayer() == pcbnew.Edge_Cuts)
    z = sorted(z.GetZoneName() for z in b.Zones() if z.GetIsRuleArea())
    return d, e, z
(a, ea, za), (b, eb, zb) = fps(sys.argv[1]), fps(sys.argv[2])
for r in sorted(set(a) | set(b)):
    if a.get(r) != b.get(r):
        print(r, a.get(r), '->', b.get(r))
print('Edge.Cuts: -%d +%d' % (len(set(ea) - set(eb)), len(set(eb) - set(ea))))
print('rule areas: -%s +%s' % (sorted(set(za) - set(zb)), sorted(set(zb) - set(za))))
