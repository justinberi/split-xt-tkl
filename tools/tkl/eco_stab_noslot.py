"""ECO (review 25, the user's question): the Choc V2 stabiliser's wire does not go through the PCB, so its PCB wire slots go.

The footprint kept the Choc V1 stabiliser's wire-arm slots on Edge.Cuts (x +/-10..14, y -9..-5.5, footprint frame)
when eco_stab_v2.py gave it the Choc V2 housing holes.  On the Choc V2 stabiliser the wire's crossbar runs in the plate's
1.4 mm wire slot (z ~-1.4..-0.2 from the plate top) and pivots in the housings' tabs, which end ~0.1 mm above the PCB
(Keebio's photos of the part in plates; the P2PPCB model; Keebio's PCB footprint has only the two 6.5 x 9.5 holes).
Our hand-drawn indicative model ran the crossbar under the PCB, through those slots.

- Edge.Cuts items of a STAB_Choc footprint lying wholly in |x| 9.9..14.1, y -9.1..-5.4 (footprint frame) are deleted.
- The 3D model becomes lib/3d/Stab_Choc_V2_2u.step (tools/tkl/stab_choc_v2_model.py; set as text after saving).
- The description follows.  Copper is not touched (the board gains room); refill the zones afterwards (here).
Idempotent.

KiCad python:  python3.11 eco_stab_noslot.py BOARD.kicad_pcb | --lib FOOTPRINT.kicad_mod"""
import sys
import pcbnew
from pcbnew import ToMM

MODEL = '${KIPRJMOD}/../lib/3d/Stab_Choc_V2_2u.step'
DESCR = ('Low-profile plate-mount stabilizer, Kailh Choc V2 (CPG1353G24D01; rev10-5, review 25): PCB cut-outs 6.5 x 9.5 mm '
         'per housing (keebio Keebio-Parts.pretty) on Edge.Cuts, no wire slots (the wire runs in the plate); plate cut-out '
         'on Eco2.User per keebio kb-plategen ChocV2 (housing 5.95 x 7.95, tab 4.55 x 6.25, 1.4 mm wire slot), tab on -y.')


def slot_items(fp, px, py):
    out = []
    for g in fp.GraphicalItems():
        if g.GetLayer() != pcbnew.Edge_Cuts:
            continue
        bb = g.GetBoundingBox()
        x0, x1 = ToMM(bb.GetLeft()) - px, ToMM(bb.GetRight()) - px
        y0, y1 = ToMM(bb.GetTop()) - py, ToMM(bb.GetBottom()) - py
        if (9.9 <= min(abs(x0), abs(x1)) and max(abs(x0), abs(x1)) <= 14.1 and x0 * x1 > 0
                and -9.1 <= y0 and y1 <= -5.4):
            out.append(g)
    return out


KEEP = []      # removed items stay referenced until exit (freeing their python proxies corrupts this KiCad build's SWIG)


def fix(fp, px, py):
    assert fp.GetOrientationDegrees() % 360 == 0, (fp.GetReference(), 'turned stabiliser')
    gone = slot_items(fp, px, py)
    for g in gone:
        fp.Remove(g)
    KEEP.extend(gone)
    fp.SetLibDescription(DESCR)
    return len(gone)


def set_model(path):
    """the model path, as text (iterating fp.Models() from python corrupts the SWIG types in this KiCad build)"""
    s = open(path).read()
    open(path, 'w').write(s.replace('${KIPRJMOD}/../lib/3d/Stab_Choc_V2_2u_indicative.step', MODEL))


if sys.argv[1] == '--lib':
    path = sys.argv[2]
    d, name = path.rsplit('/', 1); name = name[:-len('.kicad_mod')]
    fp = pcbnew.FootprintLoad(d, name)
    n = fix(fp, 0.0, 0.0)
    pcbnew.FootprintSave(d, fp)
    set_model(path)
    print(path, 'slot items removed', n)
    sys.exit()

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
tot = {}
for fp in [f for f in b.GetFootprints() if f.GetFPIDAsString().split(':')[-1].startswith('STAB_Choc')]:
    tot[fp.GetReference()] = fix(fp, ToMM(fp.GetPosition().x), ToMM(fp.GetPosition().y))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(path)
set_model(path)
print(path, 'slot items removed', tot)
