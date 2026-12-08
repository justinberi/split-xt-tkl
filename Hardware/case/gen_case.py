"""split-xt-tkl case parts for SolidCraft (review 22, the user's 6-layer FR4 "layer cake", no printed band): the
hardware (SMT nuts, washers) and a dummy battery per half, plus the assembly steps.  The FR4 layers themselves are
KiCad boards (Hardware/kicad/split-tkl/case-plates, from tools/tkl/plates); the assembly inserts their STEP files.

  layer           Z (mm)
  top plate       1.0 .. 2.2    FR4 1.2: switch plate, covers the strip; countersunk M2.5
  spacer          0 .. 1.0      FR4 1.0 \
  PCB            -1.6 .. 0               |  one spacer design: 2 ordered at 1.0 mm, 2 at 1.2 mm
  spacer         -2.8 .. -1.6   FR4 1.2   > (3.4 mm under the PCB clears the E73, 3.0 +- 0.1 mm per Ebyte's
  spacer         -4.0 .. -2.8   FR4 1.2   |  drawing; the 2 mm KiCad box model was wrong until review 22 round 3)
  spacer         -5.0 .. -4.0   FR4 1.0  /
  bottom plate   -6.0 .. -5.0   FR4 1.0: solid, SMT nuts soldered on top, reset pin hole

The layers close the sides themselves: every layer and the PCB share one outline, 1.3 mm
beyond the review-21 key outline and on the half-pitch line on the split edge (review 22: the PCB edge is flush).  Openings: the USB-C ports (all layers), the power switch lever and
the status LEDs (spacers), the reset pin hole (bottom plate).
Frame: layout mm, X right, Y up (the halves joined), Z up from the PCB's top face.  Reads board_facts.json.
Writes case.json (SolidCraft batch steps), case_expect.json and assembly.json.  Run: python3 gen_case.py"""
import json, os, math

F = json.load(open('board_facts.json'))
PCB_T = 1.6
Z_TOP, Z_BOT = 2.2, -6.0             # top plate top, bottom plate underside: 8.2 mm (the user's choice, review 22 round 3)
Z_PLATE_TOP = Z_BOT + 1.0            # -5.0: bottom plate's top face (nuts, battery)
NUT_D, NUT_H, PILOT_D, PILOT_H = 5.56, 3.0, 4.09, 1.53   # Sinhoo SMTSO2530CTJ (C2915631), flat end down on the
                                     # plate; the pilot reaches -0.47, 1.13 mm into the PCB's 4.2 mm hole; body 0.4 under the PCB
WASHER_D, WASHER_H = 5.0, 1.0        # 2 x DIN 433 M2.5 (0.5 mm) in the top spacer's hole, under the top plate
BATT = (80.0, 20.0, 4.0)             # dummy 402080 cell on the bottom plate (z -5.0 .. -1.0, 2.0 under the top plate)

cmds, expect_vol, bodies = [], 0.0, 0
for side, S in (('left', 'L'), ('right', 'R')):
    f = F[side]
    holes = f['holes']
    for h, (x, y) in sorted(holes.items()):
        nm = 'Nut %s %s' % (S, h)
        cmds.append({"command": "solid.cylinder", "params": {"diameter": NUT_D, "height": NUT_H, "base": [x, y, Z_PLATE_TOP], "operation": "new",
                     "name": nm, "body_name": nm}})
        cmds.append({"command": "solid.cylinder", "params": {"diameter": PILOT_D, "height": PILOT_H, "base": [x, y, Z_PLATE_TOP + NUT_H],
                     "operation": "join", "targets": [nm], "name": nm + ' pilot'}})
        wn = 'Washers %s %s' % (S, h)
        cmds.append({"command": "solid.cylinder", "params": {"diameter": WASHER_D, "height": WASHER_H, "base": [x, y, 0], "operation": "new",
                     "name": wn, "body_name": wn}})
    px0, px1, py0, py1 = f['pocket']
    bn = 'Battery %s (402080 dummy)' % S
    cmds.append({"command": "solid.box", "params": {"center": [(px0 + px1) / 2, (py0 + py1) / 2, Z_PLATE_TOP + BATT[2] / 2], "length": BATT[0],
                 "width": BATT[1], "height": BATT[2], "operation": "new", "name": bn, "body_name": bn}})
    expect_vol += len(holes) * math.pi * ((NUT_D / 2) ** 2 * NUT_H + (PILOT_D / 2) ** 2 * PILOT_H + (WASHER_D / 2) ** 2 * WASHER_H)
    expect_vol += BATT[0] * BATT[1] * BATT[2]
    bodies += 2 * len(holes) + 1
L, R = F['left']['holes'], F['right']['holes']
GROUPS = [('Batteries (dummy)', ['Battery L (402080 dummy)', 'Battery R (402080 dummy)']),
          ('SMT nuts', ['Nut L %s' % h for h in sorted(L)] + ['Nut R %s' % h for h in sorted(R)]),
          ('Washers', ['Washers L %s' % h for h in sorted(L)] + ['Washers R %s' % h for h in sorted(R)])]
for name, members in GROUPS:
    cmds += [{"command": "component.create", "params": {"name": name, "activate": False}},
             {"command": "component.move_bodies", "params": {"bodies": members, "component": name}}]
pts = [(x, y) for s in F for x, y in F[s]['holes'].values()]
r = NUT_D / 2
pk = [F[s]['pocket'] for s in F]
bbox = {"min": [min(min(p[0] for p in pts) - r, min(p[0] + (p[1] - p[0] - BATT[0]) / 2 for p in pk)),
                min(min(p[1] for p in pts) - r, min((p[2] + p[3]) / 2 - BATT[1] / 2 for p in pk)), Z_PLATE_TOP],
        "max": [max(max(p[0] for p in pts) + r, max(p[1] - (p[1] - p[0] - BATT[0]) / 2 for p in pk)),
                max(max(p[1] for p in pts) + r, max((p[2] + p[3]) / 2 + BATT[1] / 2 for p in pk)), WASHER_H]}
json.dump({"commands": cmds}, open('case.json', 'w'), indent=1)
json.dump({"volume_mm3": round(expect_vol, 1), "bodies": bodies, "bbox": bbox, "tol": 0.002}, open('case_expect.json', 'w'))
print('steps', len(cmds), 'expect', round(expect_vol, 1), 'bodies', bodies, bbox)

# ---- assembly.json: the boards and the FR4 layers (STEP from KiCad, placed as the PCBs), the case parts and the
# exploded view.  KiCad's STEP models only the substrate (copper and mask, ~0.09 mm, are left out), so each layer's
# solid ends a little under its nominal top.  No interference step: on two full PCB STEPs it hung SolidCraft 0.57
# (review 22); the clearances are checked in 2D per layer by tools/tkl/plates/plates.py.
# MIRROR: the SolidCraft MCP session's own folder holding a copy of Hardware/.
MIRROR = os.environ.get('SOLIDCRAFT_MIRROR', '/tmp/solidcraft-mcp-325257-38382e16/hw')   # set it to your session's folder
XY = {'left': (-20, 20), 'right': (166.7375, 20)}           # KiCad -> case frame (the STEP export flips Y already)
STACK = [('PCB', 'kicad/step/split-tkl-%s.step', -PCB_T, 0),
         ('Top plate', 'kicad/step/split-tkl-top-plate-%s.step', 1.0, 150),
         ('Spacer upper', 'kicad/step/split-tkl-spacer-%s.step', 0.0, 100),
         ('Spacer middle 1.2', 'kicad/step/split-tkl-spacer12-%s.step', -2.8, -150),
         ('Spacer middle 1.2 b', 'kicad/step/split-tkl-spacer12-%s.step', -4.0, -200),
         ('Spacer lower', 'kicad/step/split-tkl-spacer-%s.step', -5.0, -250),
         ('Bottom plate', 'kicad/step/split-tkl-bottom-plate-%s.step', Z_BOT, -300)]
asm = [{"command": "new_design", "params": {}}]
moves = []
for name, path, z, ex in STACK:
    for side in ('left', 'right'):
        dx, dy = XY[side]
        nm = '%s %s' % (name, side)
        asm.append({"command": "file.insert_step", "params": {"path": '%s/%s' % (MIRROR, path % side), "name": nm,
                    "matrix": [1, 0, 0, dx, 0, 1, 0, dy, 0, 0, 1, z]}})
        if ex:
            moves.append({"occurrence": nm, "translate": [0, 0, ex]})
asm.append({"command": "component.insert_design", "params": {"path": MIRROR + '/case/split-tkl-case.sc', "name": "Case", "structure": True}})
moves += [{"occurrence": "SMT nuts", "translate": [0, 0, -300]}, {"occurrence": "Batteries (dummy)", "translate": [0, 0, -100]},
          {"occurrence": "Washers", "translate": [0, 0, 50]}]
asm += [{"command": "explode.create", "params": {"name": "Exploded stack", "moves": moves}},
        {"command": "file.save_as", "params": {"path": MIRROR + '/case/split-tkl-assembly.sc', "overwrite": True}}]
json.dump({"commands": asm}, open('assembly.json', 'w'), indent=1)
print('assembly steps', len(asm))
