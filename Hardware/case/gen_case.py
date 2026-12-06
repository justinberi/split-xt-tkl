"""split-xt-tkl case parts for SolidCraft: per half a 3D-printed wall with the strip cover, a bottom plate (aluminium
or FR4), spacers, nuts and a dummy battery. Frame: the plates' (layout mm, X right, Y up = -(mm down from the top
edge), Z up from the PCB's top face; the PCB is z -1.6..0). Reads board_facts.json (outline, holes, ports, antenna /
E73 / reset extents, battery pocket from the boards). Writes case.json (SolidCraft batch steps) and case_expect.json.

Review 21 (6.6 mm case, the user's request for a lower case): soldered switches (no sockets) and a mid-mount USB-C
let the bottom plate come up to 2.0 mm under the PCB; the battery drops through a pocket in the PCB onto the plate,
so the strip cover sits level with the switch plate and the whole top is flat at 2.2.
Run: python3 gen_case.py"""
import json, math

F = json.load(open('board_facts.json'))
PCB_T = 1.6
CLR_OUT, CLR_SPLIT = 0.3, 0.2        # PCB edge to wall: outer edges / split edge (the 1.0 mm split-edge budget)
WALL_OUT, WALL_SPLIT = 2.0, 0.8      # wall thickness: outer / split (split wall ends on the half-pitch line)
PLATE_CLR = 0.2                      # bottom plate edge inside the wall
GAP = 2.0                            # PCB underside to bottom plate: Choc pins 1.35 + solder, USB-C 1.6, SK6812 1.79
Z_BOT_TOP = -PCB_T - GAP             # -3.6
BOT_T = 0.8
Z_BOT = Z_BOT_TOP - BOT_T            # -4.4: case bottom
Z_TOP = 2.2                          # flat top: switch plate top = strip cover top = wall top
CAV_TOP = 1.0                        # strip cover underside (cover 1.2 thick, like the switch plate)
BATT_H = 4.0                         # cell on the plate: z -3.6 .. 0.4, 0.6 under the cover
STRIP_Y = -22.5                      # switch plate's top edge
LIP_T = 0.8                          # cover's front lip, down to the PCB, behind the switch plate edge
BOSS_D, CORNER_R = 6.0, 3.0
SPACER_D, NUT_D, NUT_T = 4.5, 5.0, 1.6   # M2.5 spacers (unthreaded) and ISO 4035 thin nuts under the plate
USB_W, USB_H, USB_Z = 12.4, 6.4, -PCB_T  # plug overmold slot, centred on the mid-mount receptacle (z -1.6)
USB_TOP = USB_Z + USB_H / 2              # 1.6: 0.6 mm of wall left above the slot; open at the bottom (-4.8)
PWR_W, PWR_H, PWR_Z = 4.5, 2.2, -2.2
LED_W, LED_H, LED_Z = 2.2, 1.4, -1.985
WIN_M = 0.5                          # bottom-plate windows around the E73 and the reset switch (both reach z -3.69)
ANT_MARGIN = 2.0                     # the E73 window also takes the antenna +-2 mm
ANT_CLR, ANT_JOIN, TONGUE_T = 0.2, 0.5, 0.5   # wall tongue closing the E73 window: clearance, overlap, thickness (0.21 under the module)
BATT = (80.0, 20.0, 4.0)             # dummy 402080 cell (the pocket takes <= 89 x 20.5 x 4)

def is_split(a, b):
    # split edges: the PCB split edge runs 1 mm inside the half-pitch line (left x 185.74..200.03, right 187.74..202.03)
    return all(185.7 <= p[0] <= 202.1 for p in (a, b)) and not (a[1] == b[1] == -118.75)

def area(p):
    return sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) / 2

def offset(poly, d_out, d_split):
    """rectilinear polygon, each edge moved outward by its own distance"""
    s = 1 if area(poly) > 0 else -1           # CCW: outward normal of (dx, dy) is (dy, -dx)
    n = len(poly); lines = []
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        d = d_split if is_split(a, b) else d_out
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
        nx, ny = s * dy / L, -s * dx / L
        lines.append(('h', a[1] + ny * d) if abs(dy) < 1e-9 else ('v', a[0] + nx * d))
    out = []
    for i in range(n):
        e0, e1 = lines[i - 1], lines[i]
        x = e0[1] if e0[0] == 'v' else e1[1]; y = e0[1] if e0[0] == 'h' else e1[1]
        out.append((round(x, 4), round(y, 4)))
    return out

def clip_above(poly, y0):
    out = []
    for i in range(len(poly)):
        a, b = poly[i - 1], poly[i]; ina, inb = a[1] >= y0, b[1] >= y0
        if inb:
            if not ina: out.append((a[0] + (y0 - a[1]) * (b[0] - a[0]) / (b[1] - a[1]), y0))
            out.append(b)
        elif ina: out.append((a[0] + (y0 - a[1]) * (b[0] - a[0]) / (b[1] - a[1]), y0))
    return [(round(x, 4), round(y, 4)) for x, y in out]

def loop(sk_pts):
    return {"command": "sketch.line", "params": {"points": [list(p) for p in sk_pts], "closed": True}}

def sketch(name, z, loops):
    c = [{"command": "sketch.create", "params": {"plane": "XY", "offset": z, "name": name}}]
    c += [loop(l) for l in loops]
    nseg = sum(len(l) for l in loops)
    c += [{"command": "sketch.constraint.fix", "params": {"entities": ["l%d" % (i + 1) for i in range(nseg)]}},
          {"command": "sketch.finish", "params": {}}]
    return c

cmds, expect_vol, bodies, report = [], 0.0, 0, {}
for side, S in (('left', 'L'), ('right', 'R')):
    f = F[side]; pcb = [tuple(p) for p in f['outline']]      # the case follows the outline without the pocket
    inner = offset(pcb, CLR_OUT, CLR_SPLIT); outer = offset(pcb, CLR_OUT + WALL_OUT, CLR_SPLIT + WALL_SPLIT)
    plate = offset(pcb, CLR_OUT - PLATE_CLR, CLR_SPLIT - PLATE_CLR)
    strip_out = clip_above(outer, STRIP_Y); strip_in = clip_above(inner, STRIP_Y); cav = clip_above(inner, STRIP_Y + LIP_T)
    wall = 'Case wall %s' % S; bot = 'Bottom plate %s' % S
    holes = f['holes']; strip_holes = [h for h in holes if holes[h][1] > STRIP_Y]; key_holes = [h for h in holes if h not in strip_holes]
    # wall ring, flat strip cover with its cavity, bosses
    cmds += sketch(wall + ' ring', Z_BOT, [outer, inner])
    cmds.append({"command": "solid.extrude", "params": {"distance": Z_TOP - Z_BOT, "operation": "new", "name": wall, "body_name": wall}})
    cmds += sketch(wall + ' strip', 0, [strip_out])
    cmds.append({"command": "solid.extrude", "params": {"distance": Z_TOP, "operation": "join", "targets": [wall], "name": wall + ' strip cover'}})
    cmds += sketch(wall + ' strip cavity', 0, [cav])
    cmds.append({"command": "solid.extrude", "params": {"distance": CAV_TOP, "operation": "cut", "targets": [wall], "name": wall + ' strip cavity'}})
    for h in strip_holes:
        x, y = holes[h]
        cmds.append({"command": "solid.cylinder", "params": {"diameter": BOSS_D, "height": CAV_TOP, "base": [x, y, 0], "operation": "join",
                     "targets": [wall], "name": '%s boss %s' % (wall, h)}})
        cmds.append({"command": "solid.hole", "params": {"position": [x, y, Z_TOP], "clearance": "M2.5", "head": "ISO 10642", "depth": Z_TOP,
                     "targets": [wall], "name": '%s screw %s' % (wall, h)}})
    # rounded outer corners (convex, both edges outer and >= 6 mm)
    s = 1 if area(outer) > 0 else -1; n = len(outer); corners = []
    for i in range(n):
        a, b, c = outer[i - 1], outer[i], outer[(i + 1) % n]
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if cr * s > 0 and math.dist(a, b) >= 6 and math.dist(b, c) >= 6 and not is_split(pcb[i - 1], pcb[i]) and not is_split(pcb[i], pcb[(i + 1) % n]):
            corners.append(b)
    cmds.append({"command": "solid.fillet", "params": {"edges": [[x, y, Z_BOT + 1] for x, y in corners], "radius": CORNER_R,
                 "body": wall, "name": wall + ' corners'}})
    # openings on the top (bar) edge: wall y 0.3 .. 2.3; the USB slots start at the PCB edge (y 0) so the overmold
    # reaches the receptacle front, cutting 0.3 mm into the strip cover above the cavity
    y0o, y1o = 0.0, CLR_OUT + WALL_OUT + 1.0
    for i, x in enumerate(f['usb']):
        cmds.append({"command": "solid.box", "params": {"center": [x, (y0o + y1o) / 2, USB_Z], "length": USB_W, "width": y1o - y0o, "height": USB_H,
                     "operation": "cut", "targets": [wall], "name": '%s USB-C %d' % (wall, i + 1)}})
    cmds.append({"command": "solid.box", "params": {"center": [f['power'], (y0o + y1o) / 2, PWR_Z], "length": PWR_W, "width": y1o - y0o, "height": PWR_H,
                 "operation": "cut", "targets": [wall], "name": wall + ' power switch'}})
    for i, x in enumerate(f['leds']):
        cmds.append({"command": "solid.box", "params": {"center": [x, (y0o + y1o) / 2, LED_Z], "length": LED_W, "width": y1o - y0o, "height": LED_H,
                     "operation": "cut", "targets": [wall], "name": '%s status LED %d' % (wall, i + 1)}})
    # bottom plate: holes, E73 window (open to the top edge) and reset window
    cmds += sketch(bot + ' outline', Z_BOT, [plate])
    cmds.append({"command": "solid.extrude", "params": {"distance": BOT_T, "operation": "new", "name": bot, "body_name": bot}})
    for h, (x, y) in sorted(holes.items()):
        cmds.append({"command": "solid.hole", "params": {"position": [x, y, Z_BOT_TOP], "diameter": 2.7, "depth": BOT_T, "targets": [bot], "name": '%s hole %s' % (bot, h)}})
    e = f['e73']
    wx0, wx1 = min(e[0] - WIN_M, f['antenna_x'][0] - ANT_MARGIN), max(e[1] + WIN_M, f['antenna_x'][1] + ANT_MARGIN)
    wy0, wy1 = e[2] - WIN_M, 1.0
    cmds.append({"command": "solid.box", "params": {"center": [(wx0 + wx1) / 2, (wy0 + wy1) / 2, Z_BOT + BOT_T / 2], "length": wx1 - wx0,
                 "width": wy1 - wy0, "height": BOT_T + 1, "operation": "cut", "targets": [bot], "name": bot + ' E73 window'}})
    r = f['reset_body']
    rx0, rx1, ry0, ry1 = r[0] - WIN_M, r[1] + WIN_M, r[2] - WIN_M, r[3] + WIN_M
    cmds.append({"command": "solid.box", "params": {"center": [(rx0 + rx1) / 2, (ry0 + ry1) / 2, Z_BOT + BOT_T / 2], "length": rx1 - rx0,
                 "width": ry1 - ry0, "height": BOT_T + 1, "operation": "cut", "targets": [bot], "name": bot + ' reset window'}})
    # the wall's tongue closes the E73 window under the module and antenna: flush with the plate's underside, 0.5 thick
    ty0, ty1 = CLR_OUT + ANT_JOIN, wy0 + ANT_CLR
    cmds.append({"command": "solid.box", "params": {"center": [(wx0 + wx1) / 2, (ty0 + ty1) / 2, Z_BOT + TONGUE_T / 2], "length": wx1 - wx0 - 2 * ANT_CLR,
                 "width": ty0 - ty1, "height": TONGUE_T, "operation": "join", "targets": [wall], "name": wall + ' E73 cover'}})
    # hardware and the dummy battery (in the PCB pocket, on the plate)
    for h, (x, y) in sorted(holes.items()):
        cmds.append({"command": "solid.cylinder", "params": {"diameter": SPACER_D, "height": GAP, "base": [x, y, Z_BOT_TOP], "operation": "new",
                     "name": 'Spacer low %s %s' % (S, h), "body_name": 'Spacer low %s %s' % (S, h)}})
        cmds.append({"command": "solid.cylinder", "params": {"diameter": NUT_D, "height": NUT_T, "base": [x, y, Z_BOT - NUT_T], "operation": "new",
                     "name": 'Nut %s %s' % (S, h), "body_name": 'Nut %s %s' % (S, h)}})
    for h in key_holes:
        x, y = holes[h]
        cmds.append({"command": "solid.cylinder", "params": {"diameter": SPACER_D, "height": 1.0, "base": [x, y, 0], "operation": "new",
                     "name": 'Spacer %s %s' % (S, h), "body_name": 'Spacer %s %s' % (S, h)}})
    px0, px1, py0, py1 = f['pocket']
    cmds.append({"command": "solid.box", "params": {"center": [(px0 + px1) / 2, (py0 + py1) / 2, Z_BOT_TOP + BATT[2] / 2], "length": BATT[0], "width": BATT[1],
                 "height": BATT[2], "operation": "new", "name": 'Battery %s (402080 dummy)' % S, "body_name": 'Battery %s (402080 dummy)' % S}})
    # expected volumes
    A = lambda p: abs(area(p))
    # M2.5 clearance (ISO 273 normal) 2.9 mm; ISO 10642 countersink as SolidCraft cuts it: 6.88 mm, 90 deg, 1.99 mm deep (measured)
    rr, R, hc = 1.45, 3.44, 1.99
    hole_v = math.pi * rr * rr * (Z_TOP - hc) + math.pi * hc / 3 * (R * R + R * rr + rr * rr)
    v_wall = ((A(outer) - A(inner)) * (Z_TOP - Z_BOT) + A(strip_in) * Z_TOP - A(cav) * CAV_TOP
              + len(strip_holes) * (math.pi * (BOSS_D / 2) ** 2 * CAV_TOP - hole_v)
              - len(corners) * (1 - math.pi / 4) * CORNER_R ** 2 * (Z_TOP - Z_BOT)
              - 2 * USB_W * (WALL_OUT * (USB_TOP - Z_BOT) + CLR_OUT * (USB_TOP - CAV_TOP))
              - PWR_W * WALL_OUT * PWR_H - 2 * LED_W * WALL_OUT * LED_H
              + (wx1 - wx0 - 2 * ANT_CLR) * (CLR_OUT - ty1) * TONGUE_T)   # tongue, the part inside the wall's inner face
    v_bot = (A(plate) * BOT_T - len(holes) * math.pi * 1.35 ** 2 * BOT_T - (rx1 - rx0) * (ry1 - ry0) * BOT_T
             - (wx1 - wx0) * ((CLR_OUT - PLATE_CLR) - wy0) * BOT_T)    # window from the plate edge (y 0.1) to wy0
    v_hw = len(holes) * math.pi * ((SPACER_D / 2) ** 2 * GAP + (NUT_D / 2) ** 2 * NUT_T) + len(key_holes) * math.pi * (SPACER_D / 2) ** 2 * 1.0
    v_batt = BATT[0] * BATT[1] * BATT[2]
    report[side] = dict(wall=round(v_wall, 1), bottom=round(v_bot, 1), hardware=round(v_hw, 1), battery=v_batt, corners=corners,
                        strip_holes=strip_holes, key_holes=key_holes, e73_window=[wx0, wx1, wy0, wy1], reset_window=[rx0, rx1, ry0, ry1],
                        outer_bbox=[min(p[0] for p in outer), min(p[1] for p in outer), max(p[0] for p in outer), max(p[1] for p in outer)])
    expect_vol += v_wall + v_bot + v_hw + v_batt
    bodies += 2 + 2 * len(holes) + len(key_holes) + 1
# one component per layer of the stack (the assembly's exploded view moves components)
L, R = F['left']['holes'], F['right']['holes']
GROUPS = [('Case walls', ['Case wall L', 'Case wall R']), ('Bottom plates', ['Bottom plate L', 'Bottom plate R']),
          ('Batteries (dummy)', ['Battery L (402080 dummy)', 'Battery R (402080 dummy)']),
          ('Spacers low', ['Spacer low L %s' % h for h in sorted(L)] + ['Spacer low R %s' % h for h in sorted(R)]),
          ('Nuts', ['Nut L %s' % h for h in sorted(L)] + ['Nut R %s' % h for h in sorted(R)]),
          ('Spacers', ['Spacer %s %s' % (S, h) for S, side in (('L', 'left'), ('R', 'right')) for h in report[side]['key_holes']])]
group_cmds = []
for name, members in GROUPS:
    group_cmds += [{"command": "component.create", "params": {"name": name, "activate": False}},
                   {"command": "component.move_bodies", "params": {"bodies": members, "component": name}}]
cmds += group_cmds
json.dump({"commands": group_cmds}, open('case_groups.json', 'w'), indent=1)
xs = [report[s]['outer_bbox'] for s in report]
bbox = {"min": [min(b[0] for b in xs), min(b[1] for b in xs), Z_BOT - NUT_T], "max": [max(b[2] for b in xs), max(b[3] for b in xs), Z_TOP]}
json.dump({"commands": cmds}, open('case.json', 'w'), indent=1)
json.dump({"volume_mm3": round(expect_vol, 1), "bodies": bodies, "bbox": bbox, "tol": 0.01}, open('case_expect.json', 'w'))
print(json.dumps(report, indent=1)); print('steps', len(cmds), 'expect', round(expect_vol, 1), 'bodies', bodies, bbox)
