"""3D model of the Kailh Choc V2 plate-mount 2u stabiliser (review 25), for the STAB_Choc_LP_2u-3u_Cutout footprint.

No Kailh STEP or drawing is published (searched 2026-12-10: Kailh's sites, Keebio, the KiCad libraries, GrabCAD).  This
model combines:
  * x / y: Keebio's cut-outs (the supplier; keebio/kb-plategen StabilizerCutout.ts ChocV2 and Keebio-Parts.pretty
    Kailh-Choc-V2-2u-Stabilizer-CPG1353G24D01-Cutout): stems at +/-12.0; per housing a 5.95 x 7.95 plate hole centred
    0.3441 from the stem line towards the wire, a 4.55 x 6.25 tab hole centred 6.7559 out, the 1.4 mm wire slot centred
    8.2809 out; PCB holes 6.5 x 9.5 centred on the stem line;
  * heights and sizes: the P2PPCB project's "Choc v2 Stabilizer v8" (hajimen/p2ppcb_software, MIT, a measured model;
    z 0 = plate top): housing block 5.8 x 7.6 down to z -5.4, tab 4.3 x 5.6 to z -2.0, flange on the plate, corner
    posts to z +3.0, slider 3.9 x 5.6 to z -4.7, a male MX cross stem (arms 4.0 x 1.3, Kailh PG1353's) to z +3.4,
    wire 1.2 mm at z -0.8 (crossbar the pivot, turning in the tabs' channels), R 1.0 bends, legs 0.2 outside the
    stems (P2PPCB: +/-12.1 against its housings at +/-11.9).
  Its clip details assume a 1.0 mm plate; here the hook and the latch catch under our 1.2 mm plate, their bottoms at
  P2PPCB's z -2.0 (0.2 mm over the PCB, as the tab's).
  The slider is shown BOTTOMED OUT (P2PPCB's pose: the stem 3.4 above the plate; the switch's stem stands 6.40 above it
  at rest, 3.2 lower at bottom-out), so check_stab_fit.py is a bottom-out check, the worst case downwards.  At rest the
  slider stands ~3.2 higher and the legs tilt (~21 deg); that pose is not modelled.  The stabiliser has no spring: the
  switch sets the cap's height.  If P2PPCB's pose is the part's hard stop, it bottoms ~0.2 mm before the switch.
The wire's crossbar runs in the plate's wire slot (z -1.4 .. -0.2 against a 1.2 mm plate): nothing goes through the
PCB except the two housing blocks, in their 6.5 x 9.5 holes.

KiCad model frame: x along the stems, +y towards the wire (the footprint's -y), z 0 at the PCB's top face, the plate
top at PLATE_TOP (Choc: 2.2).  Writes OUT_DIR/Stab_Choc_V2_2u.step (copy it to lib/3d/), a whole .stl and
parts/*.stl (for check_stab_fit.py).

    python stab_choc_v2_model.py OUT_DIR        (cadquery)"""
import sys, os
import cadquery as cq

OUT = sys.argv[1]
PLATE_TOP, PLATE_T = 2.2, 1.2
STEM_X = 12.0
HOUSING_DY = 0.3441            # Keebio: housing hole centre, from the stem line towards the wire
TAB_DY = 6.7559                # tab hole centre
WIRE_DY = 8.2809               # wire slot centre
BLOCK_W, BLOCK_L, BLOCK_Z0 = 5.8, 7.6, -5.4          # P2PPCB, z from the plate top
TAB_W, TAB_L, TAB_Z0 = 4.3, 5.6, -2.0
FLANGE_Y0, FLANGE_Y1, FLANGE_T = -6.3, 10.2, 0.6     # flange on the plate (P2PPCB y, housing-centred)
POST, POST_H = 1.5, 3.0
SLIDER_W, SLIDER_L, SLIDER_Z0 = 3.9, 5.6, -4.7
CROSS_L, CROSS_W, STEM_TOP = 4.0, 1.3, 3.4            # Kailh PG1353 cross arms; stem top (bottomed out)
WIRE_D, WIRE_Z, WIRE_R, LEG_DX, LEG_Y0 = 1.2, -0.8, 1.0, 0.2, -2.7
HOOK_W, HOOK_L, HOOK_Z0 = 2.0, 0.5, -2.0             # under the plate, past the tab hole's end; bottom (P2PPCB)
LATCH_W, LATCH_L = 1.9, 1.0                           # under the plate, past the housing hole's other end

Z = lambda z: PLATE_TOP + z                           # plate-top z -> model z


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def housing(sx):
    xc = sx * STEM_X
    yc = HOUSING_DY
    b = box(xc - BLOCK_W / 2, xc + BLOCK_W / 2, yc - BLOCK_L / 2, yc + BLOCK_L / 2, Z(BLOCK_Z0), Z(0))
    b = b.union(box(xc - TAB_W / 2, xc + TAB_W / 2, TAB_DY - TAB_L / 2, TAB_DY + TAB_L / 2, Z(TAB_Z0), Z(0)))
    b = b.union(box(xc - BLOCK_W / 2, xc + BLOCK_W / 2, yc + FLANGE_Y0 + 0.0, yc + FLANGE_Y1 - 0.3, Z(0), Z(FLANGE_T)))
    for px in (-1, 1):
        for py in (-1, 1):
            x0 = xc + px * (BLOCK_W / 2 - POST / 2) - POST / 2; y0 = yc + py * (BLOCK_L / 2 - POST / 2) - POST / 2
            b = b.union(box(x0, x0 + POST, y0, y0 + POST, Z(FLANGE_T), Z(POST_H)))
    # hook under the plate past the tab hole's far end (hole end TAB_DY + 6.25 / 2), latch past the housing hole's
    # near end (HOUSING_DY - 7.95 / 2); both just under the plate (z -PLATE_T)
    ty1 = TAB_DY + 6.25 / 2
    b = b.union(box(xc - HOOK_W / 2, xc + HOOK_W / 2, TAB_DY + TAB_L / 2, ty1 + 0.35, Z(HOOK_Z0), Z(-PLATE_T)))
    hy0 = HOUSING_DY - 7.95 / 2
    b = b.union(box(xc - LATCH_W / 2, xc + LATCH_W / 2, hy0 - 0.35, yc - BLOCK_L / 2 + 0.01, Z(-PLATE_T - 0.8), Z(-PLATE_T)))
    # the slider's cavity and the wire's channel through the tab
    b = b.cut(box(xc - SLIDER_W / 2 - 0.35, xc + SLIDER_W / 2 + 0.35, -SLIDER_L / 2 - 0.4, SLIDER_L / 2 + 0.4, Z(BLOCK_Z0 + 0.6), Z(POST_H + 1)))
    ch = cq.Workplane('YZ').circle(WIRE_D / 2 + 0.15).extrude(TAB_W + 2).translate((xc - TAB_W / 2 - 1, WIRE_DY, Z(WIRE_Z)))
    leg = cq.Workplane('XZ').center(xc + sx * LEG_DX, Z(WIRE_Z)).circle(WIRE_D / 2 + 0.15).extrude(-(WIRE_DY - LEG_Y0 + 0.5))\
        .translate((0, LEG_Y0, 0))
    return b.cut(ch).cut(leg)


def slider(sx):
    xc = sx * STEM_X
    s = box(xc - SLIDER_W / 2, xc + SLIDER_W / 2, -SLIDER_L / 2, SLIDER_L / 2, Z(SLIDER_Z0), Z(-0.2))
    # the male MX cross the keycap's socket fits (review 2: was a square with a female cross, which no cap can go over)
    s = s.union(box(xc - CROSS_L / 2, xc + CROSS_L / 2, -CROSS_W / 2, CROSS_W / 2, Z(-0.2), Z(STEM_TOP)))
    s = s.union(box(xc - CROSS_W / 2, xc + CROSS_W / 2, -CROSS_L / 2, CROSS_L / 2, Z(-0.2), Z(STEM_TOP)))
    # the wire leg's bore (the leg ends in the slider)
    bore = cq.Workplane('XZ').center(xc + sx * LEG_DX, Z(WIRE_Z)).circle(WIRE_D / 2 + 0.02).extrude(-(SLIDER_L + 1))\
        .translate((0, -SLIDER_L / 2 - 0.5, 0))
    return s.cut(bore)


def wire():
    """crossbar along x at y WIRE_DY, R bends, legs along y at x +/-(STEM_X + LEG_DX) to LEG_Y0, all at WIRE_Z"""
    xl = STEM_X + LEG_DX
    assert abs((xl - WIRE_R) - (STEM_X + LEG_DX - WIRE_R)) < 1e-9
    path = (cq.Workplane('XY').moveTo(-xl, LEG_Y0).lineTo(-xl, WIRE_DY - WIRE_R)
            .radiusArc((-xl + WIRE_R, WIRE_DY), WIRE_R).lineTo(xl - WIRE_R, WIRE_DY)
            .radiusArc((xl, WIRE_DY - WIRE_R), WIRE_R).lineTo(xl, LEG_Y0))
    prof = cq.Workplane('XZ', origin=(-xl, LEG_Y0, 0)).circle(WIRE_D / 2)
    w = prof.sweep(path, transition='round')
    return w.translate((0, 0, Z(WIRE_Z)))


parts = [('housing_L', housing(-1)), ('housing_R', housing(1)), ('slider_L', slider(-1)), ('slider_R', slider(1)),
         ('wire', wire())]
asm = cq.Assembly(name='Stab_Choc_V2_2u')
col = {'housing': cq.Color(0.12, 0.12, 0.12), 'slider': cq.Color(0.85, 0.85, 0.85), 'wire': cq.Color(0.75, 0.75, 0.78)}
for n, p in parts:
    asm.add(p, name=n, color=col[n.split('_')[0]])
os.makedirs(OUT, exist_ok=True)
asm.save(os.path.join(OUT, 'Stab_Choc_V2_2u.step'))
allp = parts[0][1]
for _, p in parts[1:]:
    allp = allp.union(p)
cq.exporters.export(allp, os.path.join(OUT, 'Stab_Choc_V2_2u.stl'), tolerance=0.02, angularTolerance=0.2)
os.makedirs(os.path.join(OUT, 'parts'), exist_ok=True)
for n, p in parts:
    cq.exporters.export(p, os.path.join(OUT, 'parts', n + '.stl'), tolerance=0.01, angularTolerance=0.1)
for n, p in parts:
    bb = p.val().BoundingBox()
    print(n, 'vol %.2f' % p.val().Volume(), 'bbox x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f' % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
