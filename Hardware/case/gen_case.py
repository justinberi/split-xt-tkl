"""split-xt-tkl case parts for SolidCraft: per half a 3D-printed wall with the battery-strip cover, a bottom plate
(aluminium or FR4), standoffs/spacers and a dummy battery. Frame: the plates' (layout mm, X right, Y up = -(mm down
from the top edge), Z up from the PCB's top face; the PCB is z -1.6..0). Reads board_facts.json (holes, ports,
antenna, battery zone from the boards). Writes case.json (SolidCraft batch steps) and case_expect.json.
Run: python3 gen_case.py"""
import json, math

F = json.load(open('board_facts.json'))
PCB_T = 1.6
CLR_OUT, CLR_SPLIT = 0.3, 0.2        # PCB edge to wall: outer edges / split edge (the 1.0 mm split-edge budget)
WALL_OUT, WALL_SPLIT = 2.0, 0.8      # wall thickness: outer / split (split wall ends on the half-pitch line)
PLATE_CLR = 0.2                      # bottom plate edge inside the wall
Z_BOT_TOP = -PCB_T - 3.6             # bottom plate top: 3.6 mm under the PCB (sockets reach 3.09, USB-C 3.26)
BOT_T = 1.2
Z_BOT = Z_BOT_TOP - BOT_T            # -6.4: case bottom
Z_KEY_TOP = 2.2                      # wall top in the key area = switch plate top
BATT_H, BATT_CLR, COVER_T = 4.0, 0.4, 1.2
Z_COVER_IN = BATT_H + BATT_CLR       # 4.4
Z_COVER_TOP = Z_COVER_IN + COVER_T   # 5.6
STRIP_Y = -22.5                      # switch plate's top edge (0.5 mm below the battery zone)
LIP_T = 0.8                          # cover's front lip, down to the PCB, behind the switch plate edge
BOSS_D, CORNER_R = 6.0, 3.0
STANDOFF_D = 4.5
USB_W, USB_H, USB_Z = 12.4, 6.8, -PCB_T - 3.26 / 2      # plug overmold slot, centred on the receptacle
PWR_W, PWR_H, PWR_Z = 4.5, 2.2, -2.2
LED_W, LED_H, LED_Z = 2.2, 1.4, -1.985
RESET_D = 2.5
ANT_MARGIN, ANT_Y0, ANT_Y1 = 2.0, 1.0, -7.0   # bottom-plate notch under each E73 antenna: antenna x +-2 mm, y +1 .. -7 (open to the top edge)
ANT_CLR, ANT_JOIN = 0.2, 0.5                 # wall tongue (antenna cover) filling the notch: clearance, overlap into the wall
BATT = (80.0, 20.0, 4.0)             # dummy 402080 cell (the zone takes <= 89 x 20.5 x 4)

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
    f = F[side]; pcb = [tuple(p) for p in f['outline']]
    inner = offset(pcb, CLR_OUT, CLR_SPLIT); outer = offset(pcb, CLR_OUT + WALL_OUT, CLR_SPLIT + WALL_SPLIT)
    plate = offset(pcb, CLR_OUT - PLATE_CLR, CLR_SPLIT - PLATE_CLR)
    strip_out = clip_above(outer, STRIP_Y); strip_in = clip_above(inner, STRIP_Y); cav = clip_above(inner, STRIP_Y + LIP_T)
    wall = 'Case wall %s' % S; bot = 'Bottom plate %s' % S
    top_y = max(p[1] for p in pcb if p[0] > 100 and p[0] < 300 and abs(p[1]) < 0.01) if False else 0.0   # bar edge at y 0
    holes = f['holes']; strip_holes = [h for h in holes if holes[h][1] > STRIP_Y]; key_holes = [h for h in holes if h not in strip_holes]
    # wall ring, strip block, cavity, bosses
    cmds += sketch(wall + ' ring', Z_BOT, [outer, inner])
    cmds.append({"command": "solid.extrude", "params": {"distance": Z_KEY_TOP - Z_BOT, "operation": "new", "name": wall, "body_name": wall}})
    cmds += sketch(wall + ' strip', 0, [strip_out])
    cmds.append({"command": "solid.extrude", "params": {"distance": Z_COVER_TOP, "operation": "join", "targets": [wall], "name": wall + ' strip cover'}})
    cmds += sketch(wall + ' battery bay', 0, [cav])
    cmds.append({"command": "solid.extrude", "params": {"distance": Z_COVER_IN, "operation": "cut", "targets": [wall], "name": wall + ' battery bay'}})
    for h in strip_holes:
        x, y = holes[h]
        cmds.append({"command": "solid.cylinder", "params": {"diameter": BOSS_D, "height": Z_COVER_IN, "base": [x, y, 0], "operation": "join",
                     "targets": [wall], "name": '%s boss %s' % (wall, h)}})
        cmds.append({"command": "solid.hole", "params": {"position": [x, y, Z_COVER_TOP], "clearance": "M2.5", "head": "ISO 10642",
                     "targets": [wall], "name": '%s screw %s' % (wall, h)}})
    # rounded outer corners (convex, both edges outer and >= 6 mm)
    s = 1 if area(outer) > 0 else -1; n = len(outer); corners = []
    for i in range(n):
        a, b, c = outer[i - 1], outer[i], outer[(i + 1) % n]
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        pa, pc = pcb[i - 1], pcb[i]   # same vertex order as the PCB outline
        if cr * s > 0 and math.dist(a, b) >= 6 and math.dist(b, c) >= 6 and not is_split(pcb[i - 1], pcb[i]) and not is_split(pcb[i], pcb[(i + 1) % n]):
            corners.append(b)
    cmds.append({"command": "solid.fillet", "params": {"edges": [[x, y, Z_BOT + 1] for x, y in corners], "radius": CORNER_R,
                 "body": wall, "name": wall + ' corners'}})
    # openings on the top (bar) edge: wall there runs y 0.3 .. 2.3
    yo = (CLR_OUT + CLR_OUT + WALL_OUT) / 2 + 0.25; ly = WALL_OUT + 1.0
    for i, x in enumerate(f['usb']):
        cmds.append({"command": "solid.box", "params": {"center": [x, yo, USB_Z], "length": USB_W, "width": ly, "height": USB_H,
                     "operation": "cut", "targets": [wall], "name": '%s USB-C %d' % (wall, i + 1)}})
    cmds.append({"command": "solid.box", "params": {"center": [f['power'], yo, PWR_Z], "length": PWR_W, "width": ly, "height": PWR_H,
                 "operation": "cut", "targets": [wall], "name": wall + ' power switch'}})
    for i, x in enumerate(f['leds']):
        cmds.append({"command": "solid.box", "params": {"center": [x, yo, LED_Z], "length": LED_W, "width": ly, "height": LED_H,
                     "operation": "cut", "targets": [wall], "name": '%s status LED %d' % (wall, i + 1)}})
    # bottom plate
    cmds += sketch(bot + ' outline', Z_BOT, [plate])
    cmds.append({"command": "solid.extrude", "params": {"distance": BOT_T, "operation": "new", "name": bot, "body_name": bot}})
    for h, (x, y) in sorted(holes.items()):
        cmds.append({"command": "solid.hole", "params": {"position": [x, y, Z_BOT_TOP], "diameter": 2.7, "targets": [bot], "name": '%s hole %s' % (bot, h)}})
    rx, ry = f['reset']
    cmds.append({"command": "solid.hole", "params": {"position": [rx, ry, Z_BOT_TOP], "diameter": RESET_D, "targets": [bot], "name": bot + ' reset access'}})
    ax0, ax1 = f['antenna_x'][0] - ANT_MARGIN, f['antenna_x'][1] + ANT_MARGIN
    cmds.append({"command": "solid.box", "params": {"center": [(ax0 + ax1) / 2, (ANT_Y0 + ANT_Y1) / 2, Z_BOT + BOT_T / 2], "length": ax1 - ax0,
                 "width": ANT_Y0 - ANT_Y1, "height": BOT_T + 1, "operation": "cut", "targets": [bot], "name": bot + ' antenna window'}})
    # antenna cover: a plastic tongue of the wall that fills the notch, flush with the plate's underside (the plate slides up around it)
    ty0, ty1 = CLR_OUT + ANT_JOIN, ANT_Y1 + ANT_CLR
    cmds.append({"command": "solid.box", "params": {"center": [(ax0 + ax1) / 2, (ty0 + ty1) / 2, Z_BOT + BOT_T / 2], "length": ax1 - ax0 - 2 * ANT_CLR,
                 "width": ty0 - ty1, "height": BOT_T, "operation": "join", "targets": [wall], "name": wall + ' antenna cover'}})
    # hardware and the dummy battery
    for h, (x, y) in sorted(holes.items()):
        cmds.append({"command": "solid.cylinder", "params": {"diameter": STANDOFF_D, "height": 3.6, "base": [x, y, Z_BOT_TOP], "operation": "new",
                     "name": 'Standoff %s %s' % (S, h), "body_name": 'Standoff %s %s' % (S, h)}})
    for h in key_holes:
        x, y = holes[h]
        cmds.append({"command": "solid.cylinder", "params": {"diameter": STANDOFF_D, "height": 1.0, "base": [x, y, 0], "operation": "new",
                     "name": 'Spacer %s %s' % (S, h), "body_name": 'Spacer %s %s' % (S, h)}})
    bx = sum(f['batt_x']) / 2
    cmds.append({"command": "solid.box", "params": {"center": [bx, -10.75, BATT[2] / 2], "length": BATT[0], "width": BATT[1], "height": BATT[2],
                 "operation": "new", "name": 'Battery %s (402080 dummy)' % S, "body_name": 'Battery %s (402080 dummy)' % S}})
    # expected volumes
    A = lambda p: abs(area(p))
    # M2.5 clearance (ISO 273 normal) 2.9 mm; ISO 10642 countersink as SolidCraft cuts it: 6.88 mm, 90 deg, 1.99 mm deep (measured)
    r, R, hc = 1.45, 3.44, 1.99
    hole_v = math.pi * r * r * (Z_COVER_TOP - hc) + math.pi * hc / 3 * (R * R + R * r + r * r)
    hz = {c: (Z_COVER_TOP if c[1] > STRIP_Y else Z_KEY_TOP) - Z_BOT for c in corners}
    v_wall = ((A(outer) - A(inner)) * (Z_KEY_TOP - Z_BOT) + A(strip_out) * (Z_COVER_TOP - Z_KEY_TOP) + A(strip_in) * Z_KEY_TOP
              - A(cav) * Z_COVER_IN + len(strip_holes) * (math.pi * (BOSS_D / 2) ** 2 * Z_COVER_IN - hole_v)
              - sum((1 - math.pi / 4) * CORNER_R ** 2 * hz[c] for c in corners)
              - 2 * USB_W * WALL_OUT * (USB_Z + USB_H / 2 - Z_BOT) - PWR_W * WALL_OUT * PWR_H - 2 * LED_W * WALL_OUT * LED_H
              + (ax1 - ax0 - 2 * ANT_CLR) * (CLR_OUT - ty1) * BOT_T)   # antenna cover, the part outside the wall's inner face
    v_bot = (A(plate) * BOT_T - len(holes) * math.pi * 1.35 ** 2 * BOT_T - math.pi * (RESET_D / 2) ** 2 * BOT_T
             - (ax1 - ax0) * ((CLR_OUT - PLATE_CLR) - ANT_Y1) * BOT_T)   # notch from the plate edge (y 0.1) to ANT_Y1
    v_hw = len(holes) * math.pi * (STANDOFF_D / 2) ** 2 * 3.6 + len(key_holes) * math.pi * (STANDOFF_D / 2) ** 2 * 1.0
    v_batt = BATT[0] * BATT[1] * BATT[2]
    report[side] = dict(wall=round(v_wall, 1), bottom=round(v_bot, 1), hardware=round(v_hw, 1), battery=v_batt, corners=corners,
                        strip_holes=strip_holes, key_holes=key_holes, outer_bbox=[min(p[0] for p in outer), min(p[1] for p in outer), max(p[0] for p in outer), max(p[1] for p in outer)])
    expect_vol += v_wall + v_bot + v_hw + v_batt
    bodies += 2 + len(holes) + len(key_holes) + 1
# one component per layer of the stack (the assembly's exploded view moves components)
L, R = F['left']['holes'], F['right']['holes']
GROUPS = [('Case walls', ['Case wall L', 'Case wall R']), ('Bottom plates', ['Bottom plate L', 'Bottom plate R']),
          ('Batteries (dummy)', ['Battery L (402080 dummy)', 'Battery R (402080 dummy)']),
          ('Standoffs', ['Standoff L %s' % h for h in sorted(L)] + ['Standoff R %s' % h for h in sorted(R)]),
          ('Spacers', ['Spacer %s %s' % (S, h) for S, side in (('L', 'left'), ('R', 'right')) for h in report[side]['key_holes']])]
group_cmds = []
for name, members in GROUPS:
    group_cmds += [{"command": "component.create", "params": {"name": name, "activate": False}},
                   {"command": "component.move_bodies", "params": {"bodies": members, "component": name}}]
cmds += group_cmds
json.dump({"commands": group_cmds}, open('case_groups.json', 'w'), indent=1)
xs = [report[s]['outer_bbox'] for s in report]
bbox = {"min": [min(b[0] for b in xs), min(b[1] for b in xs), Z_BOT], "max": [max(b[2] for b in xs), max(b[3] for b in xs), Z_COVER_TOP]}
json.dump({"commands": cmds}, open('case.json', 'w'), indent=1)
json.dump({"volume_mm3": round(expect_vol, 1), "bodies": bodies, "bbox": bbox, "tol": 0.01}, open('case_expect.json', 'w'))
print(json.dumps(report, indent=1)); print('steps', len(cmds), 'expect', round(expect_vol, 1), 'bodies', bodies, bbox)
