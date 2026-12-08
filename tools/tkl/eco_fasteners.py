"""Split TKL review 23 (the user's request): five fasteners per half, one in each corner and one near the middle.

KiCad python:  python3.11 eco_fasteners.py BOARD_FACTS.json BOARD.kicad_pcb KEYS.kicad_sch left|right

The user marked the sites on a picture of both halves; each new hole sits at the nearest spot (searched with
.work/r23/hole_search.py) that keeps the 4.8 mm SMTSO pad 0.3 mm from every track, via and pad, its nut recess 0.6 mm
from the parts under the PCB, and its countersunk head 0.5 mm inside the top plate's web (all within 2 mm of the mark,
except at the two marks beside the USB-C ports: the USB power path fills those, so the holes went to the nearest clear
spot: left 11 mm away at the top inner corner; right, the whole top-left of the half (the power path's parts on both
sides, and the 7 key's pins) leaves none, so H2 went to the top band's first clear spot, beside the battery pocket; the nut
recess also keeps 0.8 mm to the case's outer face, which rules out the right half's top inner corner).
  left:  H1 (top left), H3 (bottom left), H4 (bottom right) stay; H2 -> under Caps Lock's keycap (right of its switch);
         H6 -> the top right corner, renamed H5; the old H5 goes.
  right: H1 (top right), H4 (bottom left) stay; H2 -> the top band, left of the battery pocket;
         H3 -> the bottom right corner (right of Up); H5 -> under Enter's keycap (its left end); H6 goes.
The schematic loses the removed holes' symbols (and the left's H6 becomes H5); board_facts.json's `holes` is rewritten
from the board (case frame), so plates.py and print_parts.py follow.  Zones refilled.  Idempotent.
"""
import json
import re
import sys
import pcbnew
from pcbnew import FromMM, ToMM

FACTS, PCB, SCH, SIDE = sys.argv[1:5]
SHIFT = {'left': -20.0, 'right': 166.7375}[SIDE]
K = lambda x, y: (round(x - SHIFT, 4), round(20 - y, 4))            # case -> KiCad
PLAN = {'left': {'move': {'H2': (92.76, -69.22), 'H6': (192.26, -22.02)}, 'drop': ['H5'], 'rename': {'H6': 'H5'}},
        'right': {'move': {'H2': (293.5, -10.0), 'H3': (401.6, -90.4), 'H5': (307.98, -75.03)}, 'drop': ['H6'], 'rename': {}}}[SIDE]

b = pcbnew.LoadBoard(PCB)
FP = {f.GetReference(): f for f in b.GetFootprints()}   # looked up once: after a Remove the board's lookups return bare pointers
fp = lambda r: FP.get(r)
done = fp('H6') is None and all(fp(r) is not None and abs(ToMM(fp(r).GetPosition().x) - K(*PLAN['move'][r if r in PLAN['move'] else 'H6'])[0]) < 1e-3
                               for r in [PLAN['rename'].get(k, k) for k in PLAN['move']])
sch = open(SCH).read()
gone = []
if not done:
    for r, (x, y) in PLAN['move'].items():
        kx, ky = K(x, y); fp(r).SetPosition(pcbnew.VECTOR2I(FromMM(kx), FromMM(ky)))
    for r in PLAN['drop']:
        gone.append(FP.pop(r)); b.Remove(gone[-1])     # kept alive: freeing a removed footprint crashes the filler
        m = re.search(r'\(symbol \(lib_id "zx66:MountingHole_Pad"\) \(at ([\d.]+) ([\d.]+) 0\)[^\n]*\(property "Reference" "%s"[^\n]*\n' % r, sch)
        assert m, (SIDE, 'symbol', r, 'not found')
        sch = sch.replace(m.group(0), '')
        g = re.findall(r'\(symbol \(lib_id "zx66:GND"\) \(at %s %.2f 0\)[^\n]*\n' % (re.escape(m.group(1)), float(m.group(2)) + 2.54), sch)
        assert len(g) == 1, (SIDE, 'GND symbol under', r, len(g))   # the hole's GND: it hangs on the pin, no wire
        sch = sch.replace(g[0], '')
    for old, new in PLAN['rename'].items():
        FP[old].SetReference(new); FP[new] = FP.pop(old)
        line = re.search(r'\(symbol \(lib_id "zx66:MountingHole_Pad"\)[^\n]*\(property "Reference" "%s"[^\n]*\n' % old, sch).group(0)
        sch = sch.replace(line, line.replace('"Reference" "%s"' % old, '"Reference" "%s"' % new).replace('(reference "%s")' % old, '(reference "%s")' % new))
    b.BuildConnectivity()
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(PCB)
    open(SCH, 'w').write(sch)
holes = {f.GetReference(): [round(ToMM(f.GetPosition().x) + SHIFT, 4), round(20 - ToMM(f.GetPosition().y), 4)]
         for f in b.GetFootprints() if re.fullmatch(r'H\d', f.GetReference())}
assert sorted(holes) == ['H1', 'H2', 'H3', 'H4', 'H5'], (SIDE, sorted(holes))
facts = json.load(open(FACTS)); facts[SIDE]['holes'] = holes; json.dump(facts, open(FACTS, 'w'), indent=1)
print(PCB, 'already done' if done else 'fasteners moved', holes)
