"""ECO (review 23): stabiliser plate cut-outs get their wire tab, the stabilisers a 3D model, and the printed case's
locating holes go on the boards.
KiCad python:  python3.11 eco_stab_pins.py BOARD.kicad_pcb left|right LOCATE.json

- STAB_Choc_LP_2u-3u_Cutout: each housing's Eco2.User plate cut-out (6.3 x 6.85 mm) becomes the body plus a 3.6 mm wide
  tab running 4.65 mm past it on the wire side (over the PCB's 4.0 x 3.5 mm wire slot, removed in review 25), so the wire passes the plate
  (as the Choc V2 stabiliser's plate footprint has it; ours had lost the tab).  Model: since review 25
  lib/3d/Stab_Choc_V2_2u.step (stab_choc_v2_model.py; was an indicative block model with the crossbar under the PCB).
- Locating holes (print_parts.py's sites, LOCATE.json in KiCad coordinates): LOC1 a round NPTH hole, LOC2 an oblong
  NPTH slot pointing at LOC1, both board-only (no BOM, no position file).
Idempotent: a stabiliser that already has its tab, or a board that has LOC1/LOC2, is left as it is.  Refills the zones."""
import sys, json, math
import pcbnew
from pcbnew import FromMM, ToMM

BOARD, SIDE, LOC = sys.argv[1:4]
MODEL = '${KIPRJMOD}/../lib/3d/Stab_Choc_V2_2u.step'   # review 25 (was the indicative block model)
BODY = (8.85, 15.15, -3.8, 3.05)          # right housing's plate cut-out, footprint frame (y down)
TAB = (10.2, 13.8, -8.45)                 # tab x range, and how far it runs (from the body's -y edge)
PIN_HOLE, SLOT_LEN = 2.6, 3.6

b = pcbnew.LoadBoard(BOARD)


def outline(sx):
    """the body + tab outline of one housing, footprint frame; sx = +1 right, -1 left"""
    x0, x1, y0, y1 = BODY; t0, t1, ty = TAB
    pts = [(x0, y1), (x1, y1), (x1, y0), (t1, y0), (t1, ty), (t0, ty), (t0, y0), (x0, y0)]
    return [(sx * x, y) for x, y in pts]


def xform(f):
    a = math.radians(f.GetOrientationDegrees()); px, py = ToMM(f.GetPosition().x), ToMM(f.GetPosition().y)
    return lambda x, y: (px + x * math.cos(a) + y * math.sin(a), py - x * math.sin(a) + y * math.cos(a))


n_stab = 0
for f in b.GetFootprints():
    if not str(f.GetFPID().GetLibItemName()).startswith('STAB_Choc_LP'):
        continue
    T = xform(f)
    eco = [g for g in f.GraphicalItems() if g.GetLayer() == pcbnew.Eco2_User]
    have = sorted((round(ToMM(g.GetStart().x), 3), round(ToMM(g.GetStart().y), 3)) for g in eco)
    if len(eco) == 16:
        print(f.GetReference(), 'has its tabs')
    else:
        assert len(eco) == 8, (f.GetReference(), len(eco))
        # the transform must reproduce the old rectangles' corners
        old = sorted((round(x, 3), round(y, 3)) for sx in (1, -1) for x, y in
                     [T(sx * BODY[0], BODY[2]), T(sx * BODY[1], BODY[2]), T(sx * BODY[1], BODY[3]), T(sx * BODY[0], BODY[3])])
        assert all(abs(a[0] - c[0]) < 0.01 and abs(a[1] - c[1]) < 0.01 for a, c in zip(old, have)), (f.GetReference(), 'transform', old, have)
        w = eco[0].GetWidth()
        for g in eco:
            f.Remove(g)
        for sx in (1, -1):
            pts = [T(x, y) for x, y in outline(sx)]
            for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
                s = pcbnew.PCB_SHAPE(f, pcbnew.SHAPE_T_SEGMENT)
                s.SetLayer(pcbnew.Eco2_User); s.SetWidth(w)
                s.SetStart(pcbnew.VECTOR2I(FromMM(xa), FromMM(ya))); s.SetEnd(pcbnew.VECTOR2I(FromMM(xb), FromMM(yb)))
                f.Add(s)
        n_stab += 1
        print(f.GetReference(), 'tabs added')
    if not any(m.m_Filename == MODEL for m in f.Models()):
        m = pcbnew.FP_3DMODEL(); m.m_Filename = MODEL
        f.Models().push_back(m)

# ---- locating holes
L = json.load(open(LOC))[SIDE]['kicad']
refs = {f.GetReference() for f in b.GetFootprints()}
if {'LOC1', 'LOC2'} <= refs:
    print('LOC1/LOC2 already on the board')
else:
    def loc_fp(ref, value, x, y, slot_deg=None):
        f = pcbnew.FOOTPRINT(b)
        f.SetReference(ref); f.SetValue(value)
        f.SetFPID(pcbnew.LIB_ID('zx66', 'LocatingHole_NPTH_Slot_2.6x3.6' if slot_deg is not None else 'LocatingHole_NPTH_2.6'))
        f.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        f.Reference().SetVisible(False); f.Value().SetVisible(False)
        p = pcbnew.PAD(f)
        p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
        ls = pcbnew.LSET(pcbnew.LSET.AllCuMask())       # a copy: AllCuMask() is a shared static, and adding to it
        ls.AddLayer(pcbnew.F_Mask); ls.AddLayer(pcbnew.B_Mask)   # makes the writer drop every pad's mask layers
        p.SetLayerSet(ls)
        if slot_deg is None:
            p.SetShape(pcbnew.PAD_SHAPE_CIRCLE); p.SetSize(pcbnew.VECTOR2I(FromMM(PIN_HOLE), FromMM(PIN_HOLE)))
            p.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_CIRCLE); p.SetDrillSize(pcbnew.VECTOR2I(FromMM(PIN_HOLE), FromMM(PIN_HOLE)))
        else:
            p.SetShape(pcbnew.PAD_SHAPE_OVAL); p.SetSize(pcbnew.VECTOR2I(FromMM(SLOT_LEN), FromMM(PIN_HOLE)))
            p.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_OBLONG); p.SetDrillSize(pcbnew.VECTOR2I(FromMM(SLOT_LEN), FromMM(PIN_HOLE)))
        f.Add(p)
        for lay in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):    # courtyard: the hole + 0.25
            c = pcbnew.PCB_SHAPE(f, pcbnew.SHAPE_T_CIRCLE if slot_deg is None else pcbnew.SHAPE_T_RECTANGLE)
            c.SetLayer(lay); c.SetWidth(FromMM(0.05))
            if slot_deg is None:
                c.SetCenter(pcbnew.VECTOR2I(0, 0)); c.SetEnd(pcbnew.VECTOR2I(FromMM(PIN_HOLE / 2 + 0.25), 0))
            else:
                c.SetStart(pcbnew.VECTOR2I(FromMM(-SLOT_LEN / 2 - 0.25), FromMM(-PIN_HOLE / 2 - 0.25)))
                c.SetEnd(pcbnew.VECTOR2I(FromMM(SLOT_LEN / 2 + 0.25), FromMM(PIN_HOLE / 2 + 0.25)))
            f.Add(c)
        f.SetPosition(pcbnew.VECTOR2I(FromMM(x), FromMM(y)))
        if slot_deg is not None:
            f.SetOrientationDegrees(slot_deg)
        b.Add(f)
        return f
    loc_fp('LOC1', 'Locating hole (printed case)', *L['round'])
    loc_fp('LOC2', 'Locating slot (printed case)', *L['slot'], slot_deg=L['slot_angle_deg'])
    print('LOC1', L['round'], 'LOC2', L['slot'], L['slot_angle_deg'])

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(BOARD)
print(BOARD, 'stabs changed', n_stab)
