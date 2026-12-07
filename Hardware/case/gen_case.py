"""split-xt-tkl case parts for SolidCraft (review 22, the user's 6-layer FR4 "layer cake"): per half a 3D-printed edge
band, plus the hardware (SMT nuts, washers) and a dummy battery.  The FR4 layers themselves are KiCad boards
(Hardware/kicad/split-tkl/case-plates, from tools/tkl/plates); the assembly inserts their STEP files.

  layer           Z (mm)
  top plate       1.0 .. 2.2    FR4 1.2, switch plate, covers the strip; countersunk M2.5
  spacer          0 .. 1.0      FR4 1.0 \
  PCB            -1.6 .. 0               > one spacer design, three times
  spacer         -2.6 .. -1.6   FR4 1.0  |
  spacer         -3.6 .. -2.6   FR4 1.0 /
  bottom plate   -4.6 .. -3.6   FR4 1.0, SMT nuts soldered on top

Band (outer edges only; on the split edge the plates end on the half-pitch line): a 1.0 mm wall 0.2 mm outside the
plates (whose edge is 1.3 mm beyond the PCB), and a lip at PCB level reaching to 0.3 mm from the PCB, trapped between
the top spacer and the spacer under the PCB.  Openings for the USB-C plugs, the power switch and the status LEDs; a
bridge over each USB slot fills the top plate's notch (flush top); a tongue fills the bottom plate's E73 window.
Frame: layout mm, X right, Y up (the halves joined), Z up from the PCB's top face.  Reads board_facts.json.
Writes case.json (SolidCraft batch steps) and case_expect.json.  Run: python3 gen_case.py"""
import json, math
from case_geom import is_split, area, offset, outer_corners

F = json.load(open('board_facts.json'))
PCB_T = 1.6
Z_TOP, Z_BOT = 2.2, -4.6             # top plate top, bottom plate underside: 6.8 mm
LIP_Z0, LIP_Z1 = -PCB_T, 0.0         # the lip fills the PCB's level
PLATE_OUT, PLATE_SPLIT = 1.3, 1.0    # plate edge beyond the PCB edge (as tools/tkl/plates/plates.py)
CHAN = 0.2                           # plate edge to the band's wall
WALL = 1.0                           # band wall
LIP_IN = 0.3                         # lip's inner face to the PCB edge
BAND_R = 3.2                         # band's outer corners (the plates' r 2.0 + 0.2 + 1.0)
USB_W, USB_H, USB_Z = 12.4, 6.4, -PCB_T  # plug overmold slot, centred on the mid-mount receptacle (z -1.6); open below
USB_TOP = USB_Z + USB_H / 2              # 1.6: the bridge fills 1.6 .. 2.2
USB_NOTCH = 12.8                         # the plates' notch (plates.py USB_W)
PWR_W, PWR_H, PWR_Z = 4.5, 2.2, -2.2
LED_W, LED_H, LED_Z = 2.2, 1.4, -1.985
WIN_M, ANT_MARGIN = 0.5, 2.0         # bottom plate's E73 window (plates.py)
TONGUE_T, TONGUE_CLR = 0.7, 0.2      # tongue in the E73 window: -4.6 .. -3.9 (the module reaches -3.69)
NUT_D, NUT_H, PILOT_D, PILOT_H = 5.56, 2.0, 4.09, 1.53   # Sinhoo SMTSO2520CTJ, soldered flat end down on the plate
WASHER_D, WASHER_H = 5.0, 1.0        # 2 x DIN 433 M2.5 (0.5 mm) in the top spacer's hole under the top plate
BATT = (80.0, 20.0, 4.0)             # dummy 402080 cell on the bottom plate (z -3.6 .. 0.4, 0.6 under the top plate)
Z_PLATE_TOP = Z_BOT + 1.0            # -3.6


def loop(sk_pts):
    return {"command": "sketch.line", "params": {"points": [list(p) for p in sk_pts], "closed": True}}


def sketch(name, z, loops):
    c = [{"command": "sketch.create", "params": {"plane": "XY", "offset": z, "name": name}}]
    c += [loop(l) for l in loops]
    nseg = sum(len(l) for l in loops)
    c += [{"command": "sketch.constraint.fix", "params": {"entities": ["l%d" % (i + 1) for i in range(nseg)]}},
          {"command": "sketch.finish", "params": {}}]
    return c


def bx(name, target, op, x0, x1, y0, y1, z0, z1):
    return {"command": "solid.box", "params": {"center": [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2], "length": x1 - x0,
            "width": y1 - y0, "height": z1 - z0, "operation": op, "targets": [target], "name": name}}


cmds, expect_vol, bodies, report = [], 0.0, 0, {}
for side, S in (('left', 'L'), ('right', 'R')):
    f = F[side]; pcb = [tuple(p) for p in f['outline']]
    outer = offset(pcb, PLATE_OUT + CHAN + WALL, PLATE_SPLIT)
    chan = offset(pcb, PLATE_OUT + CHAN, PLATE_SPLIT)            # for the volume
    lip = offset(pcb, LIP_IN, PLATE_SPLIT)
    # the band is open along the split edge: slab, corners, then the inside cut with outlines running OPEN mm past it
    OPEN = 0.5
    chan_cut = offset(pcb, PLATE_OUT + CHAN, PLATE_SPLIT + OPEN)
    lip_cut = offset(pcb, LIP_IN, PLATE_SPLIT + OPEN)
    band = 'Band %s' % S
    yw0, yw1 = PLATE_OUT + CHAN, PLATE_OUT + CHAN + WALL       # the top edge's wall (PCB top edge at y 0)
    cmds += sketch(band + ' outline', Z_BOT, [outer])
    cmds.append({"command": "solid.extrude", "params": {"distance": Z_TOP - Z_BOT, "operation": "new", "name": band, "body_name": band}})
    corners = outer_corners(pcb, outer)
    cmds.append({"command": "solid.fillet", "params": {"edges": [[x, y, Z_BOT + 1] for x, y in corners], "radius": BAND_R,
                 "body": band, "name": band + ' corners'}})
    cmds += sketch(band + ' inside', Z_BOT - 0.1, [chan_cut])
    cmds.append({"command": "solid.extrude", "params": {"distance": Z_TOP - Z_BOT + 0.2, "operation": "cut", "targets": [band], "name": band + ' inside'}})
    cmds += sketch(band + ' lip', LIP_Z0, [chan])
    cmds.append({"command": "solid.extrude", "params": {"distance": LIP_Z1 - LIP_Z0, "operation": "join", "targets": [band], "name": band + ' lip'}})
    cmds += sketch(band + ' lip inside', LIP_Z0 - 0.1, [lip_cut])
    cmds.append({"command": "solid.extrude", "params": {"distance": LIP_Z1 - LIP_Z0 + 0.2, "operation": "cut", "targets": [band], "name": band + ' lip inside'}})
    # openings in the top edge, from the PCB edge (y 0) out through the lip and the wall
    yo0, yo1 = 0.0, yw1 + 1.0
    v_open = 0.0
    for i, x in enumerate(f['usb']):
        cmds.append(bx('%s USB-C %d' % (band, i + 1), band, 'cut', x - USB_W / 2, x + USB_W / 2, yo0, yo1, Z_BOT - 1, USB_TOP))
        # bridge over the slot: fills the top plate's notch above it, flush with the top
        cmds.append(bx('%s USB-C %d bridge' % (band, i + 1), band, 'join', x - USB_NOTCH / 2 + CHAN, x + USB_NOTCH / 2 - CHAN,
                       CHAN, yw0 + 0.01, USB_TOP, Z_TOP))
        v_open += USB_W * (WALL * (USB_TOP - Z_BOT) + (yw0 - LIP_IN) * (LIP_Z1 - LIP_Z0))
        v_open -= (USB_NOTCH - 2 * CHAN) * (yw0 - CHAN) * (Z_TOP - USB_TOP)
    cmds.append(bx(band + ' power switch', band, 'cut', f['power'] - PWR_W / 2, f['power'] + PWR_W / 2, yo0, yo1,
                   PWR_Z - PWR_H / 2, PWR_Z + PWR_H / 2))
    ov = lambda a0, a1, b0, b1: max(0.0, min(a1, b1) - max(a0, b0))
    v_open += PWR_W * (WALL * PWR_H + (yw0 - LIP_IN) * ov(PWR_Z - PWR_H / 2, PWR_Z + PWR_H / 2, LIP_Z0, LIP_Z1))
    for i, x in enumerate(f['leds']):
        cmds.append(bx('%s status LED %d' % (band, i + 1), band, 'cut', x - LED_W / 2, x + LED_W / 2, yo0, yo1,
                       LED_Z - LED_H / 2, LED_Z + LED_H / 2))
        v_open += LED_W * (WALL * LED_H + (yw0 - LIP_IN) * ov(LED_Z - LED_H / 2, LED_Z + LED_H / 2, LIP_Z0, LIP_Z1))
    # tongue in the bottom plate's E73 window (open to the top edge), under the module and antenna
    e = f['e73']
    wx0, wx1 = min(e[0] - WIN_M, f['antenna_x'][0] - ANT_MARGIN), max(e[1] + WIN_M, f['antenna_x'][1] + ANT_MARGIN)
    wy0 = e[2] - WIN_M
    cmds.append(bx(band + ' E73 tongue', band, 'join', wx0 + TONGUE_CLR, wx1 - TONGUE_CLR, wy0 + TONGUE_CLR, yw0 + 0.01,
                   Z_BOT, Z_BOT + TONGUE_T))
    v_tongue = (wx1 - wx0 - 2 * TONGUE_CLR) * (yw0 - (wy0 + TONGUE_CLR)) * TONGUE_T
    # hardware and the dummy battery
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
    A = lambda p: abs(area(p))
    v_band = ((A(outer) - A(chan)) * (Z_TOP - Z_BOT) + (A(chan) - A(lip)) * (LIP_Z1 - LIP_Z0)
              - len(corners) * (1 - math.pi / 4) * BAND_R ** 2 * (Z_TOP - Z_BOT) - v_open + v_tongue)
    v_hw = len(holes) * math.pi * ((NUT_D / 2) ** 2 * NUT_H + (PILOT_D / 2) ** 2 * PILOT_H + (WASHER_D / 2) ** 2 * WASHER_H)
    v_batt = BATT[0] * BATT[1] * BATT[2]
    report[side] = dict(band=round(v_band, 1), hardware=round(v_hw, 1), battery=v_batt, corners=corners, e73_window=[wx0, wx1, wy0],
                        outer_bbox=[min(p[0] for p in outer), min(p[1] for p in outer), max(p[0] for p in outer), max(p[1] for p in outer)])
    expect_vol += v_band + v_hw + v_batt
    bodies += 1 + 2 * len(holes) + 1
L, R = F['left']['holes'], F['right']['holes']
GROUPS = [('Case bands', ['Band L', 'Band R']),
          ('Batteries (dummy)', ['Battery L (402080 dummy)', 'Battery R (402080 dummy)']),
          ('SMT nuts', ['Nut L %s' % h for h in sorted(L)] + ['Nut R %s' % h for h in sorted(R)]),
          ('Washers', ['Washers L %s' % h for h in sorted(L)] + ['Washers R %s' % h for h in sorted(R)])]
group_cmds = []
for name, members in GROUPS:
    group_cmds += [{"command": "component.create", "params": {"name": name, "activate": False}},
                   {"command": "component.move_bodies", "params": {"bodies": members, "component": name}}]
cmds += group_cmds
xs = [report[s]['outer_bbox'] for s in report]
bbox = {"min": [min(b[0] for b in xs), min(b[1] for b in xs), Z_BOT], "max": [max(b[2] for b in xs), max(b[3] for b in xs), Z_TOP]}
json.dump({"commands": cmds}, open('case.json', 'w'), indent=1)
json.dump({"volume_mm3": round(expect_vol, 1), "bodies": bodies, "bbox": bbox, "tol": 0.01}, open('case_expect.json', 'w'))
print(json.dumps(report, indent=1)); print('steps', len(cmds), 'expect', round(expect_vol, 1), 'bodies', bodies, bbox)

# ---- assembly.json: the boards and the FR4 layers (STEP from KiCad, placed as the PCBs), the case parts, the exploded
# view and the interference check.  MIRROR: the SolidCraft MCP session's own folder holding a copy of Hardware/.
MIRROR = '/tmp/solidcraft-mcp-325257-38382e16/hw'
XY = {'left': (-20, 20), 'right': (166.7375, 20)}           # KiCad -> case frame (the STEP export flips Y already)
STACK = [('PCB', 'kicad/step/split-tkl-%s.step', -PCB_T, 0),
         ('Top plate', 'kicad/step/split-tkl-top-plate-%s.step', 1.0, 150),
         ('Spacer upper', 'kicad/step/split-tkl-spacer-%s.step', 0.0, 100),
         ('Spacer middle', 'kicad/step/split-tkl-spacer-%s.step', -2.6, -150),
         ('Spacer lower', 'kicad/step/split-tkl-spacer-%s.step', -3.6, -200),
         ('Bottom plate', 'kicad/step/split-tkl-bottom-plate-%s.step', Z_BOT, -250)]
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
moves += [{"occurrence": "SMT nuts", "translate": [0, 0, -250]}, {"occurrence": "Batteries (dummy)", "translate": [0, 0, -100]},
          {"occurrence": "Case bands", "translate": [0, 0, -50]}, {"occurrence": "Washers", "translate": [0, 0, 50]}]
asm += [{"command": "explode.create", "params": {"name": "Exploded stack", "moves": moves}},
        {"command": "inspect.interference", "params": {"skip_within": "component", "budget_s": 600}},
        {"command": "file.save_as", "params": {"path": MIRROR + '/case/split-tkl-assembly.sc', "overwrite": True}}]
json.dump({"commands": asm}, open('assembly.json', 'w'), indent=1)
print('assembly steps', len(asm))
