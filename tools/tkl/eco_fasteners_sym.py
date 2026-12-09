"""Split TKL review 23 (the user's request): symmetric fastener pattern, the same five roles on both halves.

KiCad python:  python3.11 eco_fasteners_sym.py BOARD_FACTS.json BOARD.kicad_pcb left|right

The two outer key blocks (the left F-block, the right nav cluster), their 0.25u gaps and the battery pockets are mirror
images about the keyboard's centre line (case frame x = XC), so every hole but the right H4 (review 25, below) has an
exact mirror partner about it on the other half.  Roles, both halves:
  H1  top outer corner, in the top strip          (unchanged)
  H2  top strip, at the battery pocket's inner end (left: was the middle hole under Caps Lock's keycap; right: moved 15 mm)
  H3  0.25u gap, lower                             (left: moved 1.7 mm; right: was right of the Up arrow)
  H4  bottom split corner, under the space bar     (left unchanged; right moved 9.5 mm to mirror it; rev10-5: both
      1.25 mm lower, y -116.0, clear of the Choc V2 stabiliser's 6.5 x 9.5 PCB cut-out on the right; review 25:
      the right one leaves the mirror pattern, x 209.5, clear of that stabiliser's flange: see SITES below)
  H5  0.25u gap, upper                             (left: was the top split corner; right: was under Enter's keycap)
H1, H2 on one line (y -11), H3 and H5 in a column in each gap.  Every site is clear of today's copper (no track or via
within 3.0 mm, the keep-out is 2.75), its countersunk head keeps >= 2.8 mm of top plate to the next switch cut-out (H4: see
README),
its nut recess >= 0.8 mm to the parts under the PCB and to the case face (tools/tkl/plates/hole_sites.py).  The
copper keep-outs follow with eco_holes_pulldown.py BOARD L|R keepouts.  board_facts.json's `holes` is rewritten from
the board (case frame).  Zones refilled.  Idempotent.
"""
import json
import re
import sys
import pcbnew
from pcbnew import FromMM, ToMM

FACTS, PCB, SIDE = sys.argv[1:4]
XC = 205.7875                                                        # keyboard centre line (case frame)
SHIFT = {'left': -20.0, 'right': 166.7375}[SIDE]
K = lambda x, y: (round(x - SHIFT, 4), round(20 - y, 4))            # case -> KiCad
LEFT = {'H1': (4.0, -11.0), 'H2': (103.1, -11.0), 'H3': (61.0, -97.0), 'H4': (195.025, -116.0), 'H5': (61.0, -51.6)}
SITES = LEFT if SIDE == 'left' else {h: (round(2 * XC - x, 4), y) for h, (x, y) in LEFT.items()}
# review 25 (review 2): the right H4's mirror site (216.55, -116.0) puts the countersunk head under the flange of the
# right Space stabiliser's left housing (Choc V2: the flange reaches 5.96 mm in front of the stem line; the head
# overlapped it by 0.68 mm, so the screw, fitted last, could not go in).  No mirror pair clears it (hole_sites.py with
# the flanges kept out: the left sites mirrored never meet the right ones), so the right H4 alone moves 7.05 mm toward
# the split, same line: head 0.85 mm from the flange, clear of copper (site class A), parts and the case.  Under the
# Space keycap but for 1.1 mm of the head in front of it, as before.
if SIDE == 'right':
    SITES['H4'] = (209.5, -116.0)

b = pcbnew.LoadBoard(PCB)
FP = {f.GetReference(): f for f in b.GetFootprints() if re.fullmatch(r'H\d', f.GetReference())}
assert sorted(FP) == ['H1', 'H2', 'H3', 'H4', 'H5'], (SIDE, sorted(FP))
moved = []
for h, (x, y) in SITES.items():
    kx, ky = K(x, y); p = FP[h].GetPosition()
    if abs(ToMM(p.x) - kx) > 1e-3 or abs(ToMM(p.y) - ky) > 1e-3:
        assert h != 'H1' or max(abs(ToMM(p.x) - kx), abs(ToMM(p.y) - ky)) < 0.01, (SIDE, h, 'expected unchanged')   # H1 only nudged by rounding
        FP[h].SetPosition(pcbnew.VECTOR2I(FromMM(kx), FromMM(ky))); moved.append(h)
if moved:
    b.BuildConnectivity()
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(PCB)
holes = {h: [round(ToMM(f.GetPosition().x) + SHIFT, 4), round(20 - ToMM(f.GetPosition().y), 4)] for h, f in sorted(FP.items())}
facts = json.load(open(FACTS)); facts[SIDE]['holes'] = holes; json.dump(facts, open(FACTS, 'w'), indent=1)
print(PCB, 'moved', moved or 'nothing (already done)', holes)
