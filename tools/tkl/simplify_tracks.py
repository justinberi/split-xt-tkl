"""Simplify routed copper: pull each chain of track segments straight where the straight line keeps clear of all
other copper, merging the grid router's staircases (0.0625 mm jogs) and collinear runs into single segments.

A chain runs between terminals (vias, pads, junctions of 3+ track ends, width or layer changes) through points where
exactly two segments of the same net, layer and width meet.  From each point the farthest later point is joined by a
straight segment when (a) its direction is within ANGLE_TOL of a multiple of 45 deg (keeps the 0/45/90 look) and (b)
KiCad's own shape collision finds nothing of another net on that layer within the board clearance (+ margin), no
keep-out rule area and no board edge closer than the edge clearance.  Locked tracks (the placed core bar, the hand
corridors) are left alone.  KiCad python: python3.11 simplify_tracks.py BOARD.kicad_pcb [CLEARANCE_MM]"""
import sys, math, collections
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

pcb = sys.argv[1]
CLR = FromMM(float(sys.argv[2]) if len(sys.argv) > 2 else 0.16)
EDGE = FromMM(0.32)
HOLE_CLR = FromMM(0.21)       # board hole clearance 0.2 mm
ANGLE_TOL = 2.0
b = pcbnew.LoadBoard(pcb)

tracks = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
pads = [p for fp in b.GetFootprints() for p in fp.Pads()]
keepouts = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowTracks()]
edges = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
for fp in b.GetFootprints():
    edges += [g for g in fp.GraphicalItems() if g.GetLayer() == pcbnew.Edge_Cuts]

# spatial hash of obstacles per layer
CELL = FromMM(2.0)
grid = collections.defaultdict(list)


def cells(bb):
    for cx in range(bb.GetLeft() // CELL, bb.GetRight() // CELL + 1):
        for cy in range(bb.GetTop() // CELL, bb.GetBottom() // CELL + 1):
            yield (cx, cy)


def add(item, layer):
    for c in cells(item.GetBoundingBox()):
        grid[(layer, c)].append(item)


for t in tracks:
    add(t, t.GetLayer())
for v in vias:
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        add(v, L)
for p in pads:
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        if p.IsOnLayer(L) or p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
            add(p, L)


def clear(a, c, width, layer, net, own):
    seg = pcbnew.SHAPE_SEGMENT(a, c, width)
    bb = pcbnew.BOX2I(VECTOR2I(min(a.x, c.x), min(a.y, c.y)), VECTOR2I(abs(a.x - c.x) + 1, abs(a.y - c.y) + 1))
    bb.Inflate(width + CLR + FromMM(1.0))
    seen = set()
    for cc in cells(bb):
        for it in grid.get((layer, cc), []):
            k = id(it)
            if k in seen or k in own:
                continue
            seen.add(k)
            if ((isinstance(it, pcbnew.PAD) and it.HasHole()) or isinstance(it, pcbnew.PCB_VIA)) and (it.GetNetCode() != net or net == 0):
                if it.GetEffectiveHoleShape().Collide(seg, HOLE_CLR):      # NPTH holes have no copper shape
                    return False
            if it.GetNetCode() == net and it.GetNetCode() != 0:
                continue
            sh = it.GetEffectiveShape(layer)
            if sh.Collide(seg, CLR):
                return False
    for z in keepouts:
        if z.IsOnLayer(layer) and z.Outline().Collide(seg, 0):
            return False
    for e in edges:
        if e.GetEffectiveShape().Collide(seg, EDGE):
            return False
    return True


def angle_ok(a, c):
    ang = math.degrees(math.atan2(c.y - a.y, c.x - a.x)) % 45.0
    return min(ang, 45.0 - ang) <= ANGLE_TOL


# chains
key = lambda p: (p.x, p.y)
ends = collections.defaultdict(list)
for t in tracks:
    ends[(key(t.GetStart()), t.GetLayer())].append(t)
    ends[(key(t.GetEnd()), t.GetLayer())].append(t)
term = set()
for v in vias:
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        term.add((key(v.GetPosition()), L))
for p in pads:
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        if p.IsOnLayer(L):
            term.add((key(p.GetPosition()), L))


def interior(pt, L):
    ts = ends[(pt, L)]
    if (pt, L) in term or len(ts) != 2:
        return False
    a, c = ts
    if a.IsLocked() or c.IsLocked() or a.GetWidth() != c.GetWidth() or a.GetNetCode() != c.GetNetCode():
        return False
    for p in pads:          # a chain point inside a pad: keep (the track may be the pad's entry)
        if p.IsOnLayer(L) and p.GetNetCode() == a.GetNetCode() and p.HitTest(VECTOR2I(*pt)):
            return False
    return True


done = set()
removed = added = 0
for t0 in tracks:
    if id(t0) in done or t0.IsLocked():
        continue
    L = t0.GetLayer()
    # walk to one end of the chain
    chain = [t0]
    pts = [key(t0.GetStart()), key(t0.GetEnd())]
    for direction in (0, 1):
        while True:
            pt = pts[-1] if direction == 1 else pts[0]
            if not interior(pt, L):
                break
            nxt = [t for t in ends[(pt, L)] if t not in chain]
            if not nxt:
                break
            t = nxt[0]
            other = key(t.GetEnd()) if key(t.GetStart()) == pt else key(t.GetStart())
            if direction == 1:
                chain.append(t); pts.append(other)
            else:
                chain.insert(0, t); pts.insert(0, other)
    for t in chain:
        done.add(id(t))
    if len(chain) < 2 or any(t.IsLocked() for t in chain):
        continue
    w, net = t0.GetWidth(), t0.GetNetCode()
    own = {id(t) for t in chain}
    P = [VECTOR2I(*p) for p in pts]
    out = [P[0]]
    i = 0
    while i < len(P) - 1:
        j = len(P) - 1
        while j > i + 1:
            if angle_ok(P[i], P[j]) and clear(P[i], P[j], w, L, net, own):
                break
            j -= 1
        out.append(P[j])
        i = j
    if len(out) - 1 >= len(chain):
        continue
    for t in chain:
        b.Remove(t)
    removed += len(chain)
    for a, c in zip(out, out[1:]):
        n = pcbnew.PCB_TRACK(b); n.SetStart(a); n.SetEnd(c); n.SetWidth(w); n.SetLayer(L); n.SetNetCode(net); b.Add(n)
        added += 1
        add(n, L)
b.Save(pcb)
print('simplify: %d segments -> %d (%d chains)' % (removed, added, len(done)))
