"""Write SolidCraft build steps for the two 3D-printed spacebars (left 3.5u, right 2.75u) and their expected volume.
Port of the OpenSCAD model spacebar_3u5.scad (removed after the port; in the history at 968ac79): drafted rounded shell, MX-cross stems at the middle and at +/- stab_dx (the boards'
STAB_Choc_LP_2u-3u footprint, a 2u low-profile stabiliser on both spacebars), stiffening ribs under the top.
Cap upright, rim at z = 0. Run: python3 gen_spacebars.py  ->  spacebars.json"""
import json, math

# Low profile, matched to the LPF profile of the keycap set (Keebio LPF Shine 110): FKcaps gives 4.6 mm total
# height, Keebio an 18.3 x 18.3 mm footprint (gap 0.75 mm). Measure a cap of the set and adjust cap_h / gap.
# Cross slot: Kailh PG1353 stem cross arms 4.00 +/- 0.05 x 1.30 +/- 0.03 mm, plus print clearance.  The socket is
# 2.45 mm deep (rev10-2, was 3.2): the stem's top stands 6.40 above the plate's top face (Kailh's front view: 3.30 above
# the housing), so with the stem home on the socket floor the rim sits 3.95 above the plate and keeps 0.5 mm at the
# longest bottom-out (3.2 +/- 0.25 travel); at 3.2 deep it reached the case's top face at nominal bottom-out.
# Review 25 (reviews 2, 3): 2.15 deep, rim 4.25 above the plate: over the Choc V2 stabilisers' housings the rim's back
# wall comes down on their 0.6 mm flange (top 0.6 above the plate): with 2.45 it touched at 3.35 travel, inside the
# switch's 3.2 +/- 0.25; with 2.15 the rim is 0.80 above the plate at the longest bottom-out (3.45), 0.20 over the
# flange, first touch at 3.65 (any low-profile MX cap on these stabilisers needs its rim >= 4.05 above the plate at rest,
# plus margin).  Swept against the stabiliser model's housings: first touch between 3.65 and 3.70.
# Ribs 0.6 deep (rev10-5, were 1.2): the stem is a Ø6.5 ring round the cross (Kailh's top and side views) that the Ø5.5
# boss slides into, so the ribs meet the ring's top at rest unless they stop above it (1.2: 0.25 into it; 0.6: 0.35
# clear with the 2.45 socket, ~0.65 with 2.15), and they cross the housing's top (3.10 above the plate) at bottom-out
# (0.6: 0.2 clear at 3.45 travel with 2.45, 0.5 with 2.15).
P = dict(U=19.05, gap=0.75, cap_h=4.6, taper=0.6, r_corner=1.6, top_t=1.2, top_r=0.8, wall=1.2, stab_dx=12.0, stem_d=5.5,
         cross_l=4.15, cross_w=1.40, stem_drop=0.0, cross_depth=2.15, rib_t=1.2, rib_h=0.6, r_inner=0.3)
CAPS = [('Space 3u5 L', 'L_left', 3.5, 0.0), ('Space 2u75 R', 'L_right', 2.75, -25.0)]   # L_*: cap length at the rim

cmds = [{"command": "parameters.add", "params": {"name": k, "expression": "%g mm" % v}} for k, v in P.items()]
cmds += [{"command": "parameters.add", "params": {"name": u, "expression": "%g * U - gap" % n}} for _, u, n, _ in CAPS]
cmds.append({"command": "parameters.add", "params": {"name": "draft", "expression": "atan(taper / cap_h)"}})

for name, u, n, yc in CAPS:
    L = u
    W = "(U - gap)"
    hc = "(cap_h - top_t)"
    def pt(sx, sy, inset):
        return ["%s%s/2 - %s" % ("-" if sx < 0 else "", L, inset) if sx > 0 else "-(%s/2 - %s)" % (L, inset),
                "%g mm + %s(%s/2 - %s)" % (yc, "" if sy > 0 else "-", W, inset)]
    cmds += [
        {"command": "sketch.create", "params": {"plane": "XY", "name": name + " outline"}},
        {"command": "sketch.rectangle.rounded", "params": {"p0": pt(-1, -1, "0 mm"), "p1": pt(1, 1, "0 mm"), "radius": "r_corner"}},
        {"command": "sketch.finish", "params": {}},
        {"command": "solid.extrude", "params": {"distance": "cap_h", "taper": "-draft", "operation": "new", "name": name, "body_name": name}},
        # rounded top edges (comfort): one pick on the top's long edge, its tangent chain takes the whole rim
        {"command": "solid.fillet", "params": {"edges": [[0, yc + (P['U'] - P['gap']) / 2 - P['taper'], P['cap_h']]], "radius": "top_r",
                                               "body": name, "name": name + " top edge"}},
        # cavity: drawn at its top (wall inside the drafted outer face there), drafted outward down through the rim
        {"command": "sketch.create", "params": {"plane": "XY", "offset": hc, "name": name + " cavity"}},
        {"command": "sketch.rectangle.rounded", "params": {"p0": pt(-1, -1, "(wall + %s * taper / cap_h)" % hc),
                                                         "p1": pt(1, 1, "(wall + %s * taper / cap_h)" % hc), "radius": "r_inner"}},
        {"command": "sketch.finish", "params": {}},
        {"command": "solid.extrude", "params": {"distance": hc + " + 0.5 mm", "direction": "negative", "taper": "draft",
                                                "operation": "cut", "targets": [name], "name": name + " cavity"}},
    ]
    for i, x in enumerate(("-stab_dx", "0 mm", "stab_dx")):
        cmds.append({"command": "solid.cylinder", "params": {"diameter": "stem_d", "height": hc + " - stem_drop + 0.01 mm",
                     "base": [x, "%g mm" % yc, "stem_drop"], "operation": "join", "targets": [name], "name": "%s stem %d" % (name, i + 1)}})
    cmds.append({"command": "solid.box", "params": {"center": ["0 mm", "%g mm" % yc, hc + " - rib_h/2"], "length": L + " - 2*wall",
                 "width": "rib_t", "height": "rib_h", "operation": "join", "targets": [name], "name": name + " rib long"}})
    for i, x in enumerate(("-stab_dx", "0 mm", "stab_dx")):
        cmds.append({"command": "solid.box", "params": {"center": [x, "%g mm" % yc, hc + " - rib_h/2"], "length": "rib_t",
                     "width": W + " - 2*wall", "height": "rib_h", "operation": "join", "targets": [name], "name": "%s rib across %d" % (name, i + 1)}})
    for i, x in enumerate(("-stab_dx", "0 mm", "stab_dx")):
        for j, (a, b) in enumerate((("cross_l", "cross_w"), ("cross_w", "cross_l"))):
            cmds.append({"command": "solid.box", "params": {"center": [x, "%g mm" % yc, "stem_drop + (cross_depth - 0.5 mm)/2"],
                         "length": a, "width": b, "height": "cross_depth + 0.5 mm", "operation": "cut", "targets": [name],
                         "name": "%s cross %d%s" % (name, i + 1, "ab"[j])}})

# expected volume (preserve-curvature draft: corner radii shrink/grow with the offset)
def integ(f, a, b, n=4000):
    h = (b - a) / n; return sum(f(a + (k + 0.5) * h) for k in range(n)) * h
t = P['taper'] / P['cap_h']; hcv = P['cap_h'] - P['top_t']; K = 4 - math.pi
total = 0; boxes = []
for name, u, n, yc in CAPS:
    L = n * P['U'] - P['gap']; W = P['U'] - P['gap']
    outer = integ(lambda z: (L - 2*z*t) * (W - 2*z*t) - K * (P['r_corner'] - z*t)**2, 0, P['cap_h'])
    ins0 = P['wall'] + hcv * t
    Li = lambda z: L - 2*ins0 + 2*(hcv - z)*t; Wi = lambda z: W - 2*ins0 + 2*(hcv - z)*t
    cav = integ(lambda z: Li(z) * Wi(z) - K * (P['r_inner'] + (hcv - z)*t)**2, 0, hcv)
    r = P['stem_d']/2; rt = P['rib_t']; z0 = hcv - P['rib_h']
    stems = 3 * math.pi * r * r * (hcv - P['stem_drop'])
    rl = integ(lambda z: Li(z), z0, hcv) * rt          # long rib inside the cavity
    rc = 3 * integ(lambda z: Wi(z), z0, hcv) * rt      # cross ribs inside the cavity
    strip = integ(lambda y: 2 * math.sqrt(r*r - y*y), -rt/2, rt/2, 400)   # rib strip inside a stem circle
    inter = 3 * P['rib_h'] * (strip + strip - rt*rt) + 3 * rt*rt*P['rib_h'] - 3 * rt*rt*P['rib_h']
    # stems + long + cross - stem&long - stem&cross - long&cross + stem&long&cross  (the square rt^2 lies inside each stem)
    add = stems + rl + rc - 3*P['rib_h']*strip - 3*P['rib_h']*strip - 3*rt*rt*P['rib_h'] + 3*rt*rt*P['rib_h']
    cross = 3 * (2 * P['cross_l'] * P['cross_w'] - P['cross_w']**2) * P['cross_depth']
    # top-edge round: section r^2 (cot(phi/2) - (pi - phi)/2) at the top's interior angle phi = 90 deg + draft,
    # swept round the top's perimeter at the section's centroid (about 0.22 r in)
    a = math.atan(t); phi = math.pi / 2 + a; rr = P['top_r']
    sec = rr * rr * (1 / math.tan(phi / 2) - (math.pi - phi) / 2)
    Lt, Wt, rt_ = L - 2*P['taper'], W - 2*P['taper'], P['r_corner'] - P['taper']; c = 0.22 * rr
    per = 2 * (Lt + Wt) - (8 - 2*math.pi) * rt_ - 2*math.pi*c
    v = outer - cav + add - cross - sec * per
    print('%s: L %.4f outer %.2f cavity %.2f stems+ribs %.2f crosses %.2f -> %.2f mm3' % (name, L, outer, cav, add, cross, v))
    total += v; boxes.append((L, W, yc))
xmax = max(b[0] for b in boxes) / 2
bbox = {"min": [-xmax, min(yc - W/2 for L, W, yc in boxes), 0.0], "max": [xmax, max(yc + W/2 for L, W, yc in boxes), P['cap_h']]}
json.dump({"commands": cmds}, open('spacebars.json', 'w'), indent=1)
json.dump({"volume_mm3": round(total, 2), "bodies": 2, "bbox": bbox, "tol": 0.002}, open('spacebars_expect.json', 'w'))
print('steps', len(cmds), 'total %.2f' % total, bbox)
