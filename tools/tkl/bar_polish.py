"""Finishing pass on routed copper (layout review 2 of the split-TKL bars).  Every change is checked with KiCad's
shape collision against other-net copper (board clearance + margin), keep-outs and the board edge, and skipped
if it would violate them.  Locked items are left alone unless ALL=1.

1. weak joints: a track end that only grazes a same-net track (overlap < half the width) is moved onto that track's
   centre line; one that stops outside a same-net pad is moved into the pad.
2. duplicate vias: a via whose hole comes closer than 0.25 mm to a same-net via's hole is removed (the one with
   fewer track ends on it).
3. power widths: segments of the power nets are widened to the first of 0.6 / 0.5 / 0.4 mm that fits.
4. vias in SMD pads: a via overlapping a small SMD pad of its own net (not the module, test pads, thermal pads) moves
   out to a dog-bone position: hole edge >= 0.1 mm off the pad, joined to the pad by a short track on the pad's
   layer; tracks of the other layer that ended at the old position are extended to the new one.

Env: SKIP / ONLY pad lists for step 4; NOT_IN=OTHER.kicad_pcb skips every footprint of that board (in a half, its
bar's: the bar's copper must stay the master's, bar_match.py).
KiCad python: python3.11 bar_polish.py BOARD.kicad_pcb [steps, default 1234]"""
import sys, os, re, math, collections
import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

pcb = sys.argv[1]
STEPS = sys.argv[2] if len(sys.argv) > 2 else '1234'
CLR = FromMM(0.165)
EDGE = FromMM(0.32)
ALL = os.environ.get('ALL') == '1'
SKIP = set(filter(None, os.environ.get('SKIP', '').split(',')))      # pads to leave alone in step 4, e.g. U103.5
ONLY = set(filter(None, os.environ.get('ONLY', '').split(',')))      # step 4 on these pads only (e.g. a bar fix redone in a half)
NOT_IN = os.environ.get('NOT_IN')                                    # step 4 leaves every footprint of this board alone
NOT_REFS = set(re.findall(r'\(property "Reference" "([^"]+)"', open(NOT_IN).read())) if NOT_IN else set()   # (a half: its bar's)
POWER = ['VBUS', 'USB_VBUS', 'LINK_VBUS', 'USB_VBUS_IN', 'LINK_VBUS_IN', 'VBAT', 'BAT_RAW', 'LDO_IN', 'VCC_RGB', 'LINK_SRC', 'GND']
b = pcbnew.LoadBoard(pcb)
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)
pads = [p for fp in b.GetFootprints() for p in fp.Pads()]
keepouts = [z for z in b.Zones() if z.GetIsRuleArea() and (z.GetDoNotAllowTracks() or z.GetDoNotAllowVias())]
edges = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
for fp in b.GetFootprints():
    edges += [g for g in fp.GraphicalItems() if g.GetLayer() == pcbnew.Edge_Cuts]
CELL = FromMM(2.0)
grid = collections.defaultdict(set)
items = {}


def cells(bb):
    for cx in range(bb.GetLeft() // CELL, bb.GetRight() // CELL + 1):
        for cy in range(bb.GetTop() // CELL, bb.GetBottom() // CELL + 1):
            yield (cx, cy)


def index(it, add=True):
    k = id(it)
    if add:
        items[k] = it
    for L in LAYERS:
        if it.IsOnLayer(L) or (isinstance(it, pcbnew.PAD) and it.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)):
            for c in cells(it.GetBoundingBox()):
                (grid[(L, c)].add if add else grid[(L, c)].discard)(k)


def tracks():
    return [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']


def vias():
    return [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']


for t in b.GetTracks():
    index(t)
for p in pads:
    index(p)


def free(shape, layer, net, own=(), bb=None, hole=None):
    """shape on layer clear of other-net copper, keep-outs and edges"""
    bb = bb or shape.BBox()
    bb = pcbnew.BOX2I(bb.GetPosition(), bb.GetSize()); bb.Inflate(CLR + FromMM(1.0))
    seen = set()
    for c in cells(bb):
        for k in grid.get((layer, c), ()):
            if k in seen or k in own:
                continue
            seen.add(k)
            it = items[k]
            if hole is not None and (isinstance(it, pcbnew.PCB_VIA) or (isinstance(it, pcbnew.PAD) and it.HasHole())) \
                    and it.GetEffectiveHoleShape().Collide(hole, FromMM(0.5)):
                return False
            if ((isinstance(it, pcbnew.PAD) and it.HasHole()) or isinstance(it, pcbnew.PCB_VIA)) and hole is None and it.GetNetCode() != net \
                    and it.GetEffectiveHoleShape().Collide(shape, FromMM(0.21)):      # NPTH holes have no copper shape
                return False
            if it.GetNetCode() == net and net != 0:
                continue
            if it.GetEffectiveShape(layer).Collide(shape, CLR):
                return False
    for z in keepouts:
        if z.IsOnLayer(layer) and z.Outline().Collide(shape, 0):
            return False
    for e in edges:
        if e.GetEffectiveShape().Collide(shape, EDGE):
            return False
    return True


def seg_ok(a, c, w, L, net, own=()):
    return free(pcbnew.SHAPE_SEGMENT(a, c, w), L, net, own)


def locked(t):
    return t.IsLocked() and not ALL


def dist_seg(p, a, c):
    ax, ay, cx, cy, px, py = a.x, a.y, c.x, c.y, p.x, p.y
    dx, dy = cx - ax, cy - ay
    L2 = dx * dx + dy * dy
    u = 0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    q = VECTOR2I(int(ax + u * dx), int(ay + u * dy))
    return math.hypot(px - q.x, py - q.y), q


def endpoints_at():
    m = collections.defaultdict(list)
    for t in tracks():
        m[((t.GetStart().x, t.GetStart().y), t.GetLayer())].append((t, 0))
        m[((t.GetEnd().x, t.GetEnd().y), t.GetLayer())].append((t, 1))
    return m


def move_end(t, which, p):
    index(t, False)
    (t.SetStart if which == 0 else t.SetEnd)(p)
    index(t)


stats = collections.Counter()
# ---------------------------------------------------------------- 1. weak joints
if '1' in STEPS:
    # plan every move on the original geometry; a track that is the target of a move is never moved itself
    vpos = {(v.GetPosition().x, v.GetPosition().y) for v in vias()}
    ends = endpoints_at()
    plan = []
    for t in tracks():
        if locked(t) or t.GetLength() < FromMM(0.3):
            continue
        L, net, w = t.GetLayer(), t.GetNetCode(), t.GetWidth()
        for which, p in ((0, t.GetStart()), (1, t.GetEnd())):
            if len(ends[((p.x, p.y), L)]) > 1 or (p.x, p.y) in vpos:
                continue
            if any(q.GetNetCode() == net and q.IsOnLayer(L) and q.HitTest(p) for q in pads):
                continue
            other = t.GetStart() if which == 1 else t.GetEnd()
            best = None
            for o in tracks():
                if o is t or o.GetNetCode() != net or o.GetLayer() != L or o.GetLength() < FromMM(0.3):
                    continue
                d, q = dist_seg(p, o.GetStart(), o.GetEnd())
                overlap = (w + o.GetWidth()) / 2 - d
                if 0 <= overlap < FromMM(0.05) and (best is None or d < best[0]):
                    best = (d, q, o)
            if best:
                plan.append((t, which, other, best[1], best[2]))
                continue
            for q in pads:
                if q.GetNetCode() != net or not q.IsOnLayer(L):
                    continue
                if q.GetEffectiveShape(L).Collide(pcbnew.SHAPE_CIRCLE(p, w // 2), 0):
                    c = q.GetPosition()
                    for s_ in (0.25, 0.5, 0.75, 1.0):
                        n = VECTOR2I(int(p.x + (c.x - p.x) * s_), int(p.y + (c.y - p.y) * s_))
                        if q.HitTest(n):
                            plan.append((t, which, other, n, q))
                            break
                    break
    targets = {id(o) for *_, o in plan}
    for t, which, other, n, o in plan:
        if id(t) in targets:
            continue
        if seg_ok(other, n, t.GetWidth(), t.GetLayer(), t.GetNetCode(), {id(t), id(o)}):
            move_end(t, which, n); stats['joint->' + ('pad' if isinstance(o, pcbnew.PAD) else 'track')] += 1
# ---------------------------------------------------------------- 2. duplicate vias
if '2' in STEPS:
    ends = endpoints_at()
    vs = vias()
    gone = set()
    for i, v in enumerate(vs):
        for u in vs[i + 1:]:
            if id(v) in gone or id(u) in gone or v.GetNetCode() != u.GetNetCode():
                continue
            gap = ToMM((v.GetPosition() - u.GetPosition()).EuclideanNorm()) - ToMM(v.GetDrillValue() + u.GetDrillValue()) / 2
            if gap < 0.25:
                deg = lambda x: sum(len(ends[((x.GetPosition().x, x.GetPosition().y), L)]) for L in LAYERS)
                cand = [x for x in (v, u) if not locked(x)]
                if not cand:
                    continue
                drop = min(cand, key=deg)
                keep = u if drop is v else v
                # re-point the dropped via's tracks to the kept one when that stays clear
                okk = True
                moves = []
                for L in LAYERS:
                    for t, which in ends[((drop.GetPosition().x, drop.GetPosition().y), L)]:
                        other = t.GetStart() if which == 1 else t.GetEnd()
                        if not seg_ok(other, keep.GetPosition(), t.GetWidth(), L, t.GetNetCode(), {id(t)}):
                            okk = False
                        moves.append((t, which))
                if not okk:
                    continue
                for t, which in moves:
                    move_end(t, which, keep.GetPosition())
                index(drop, False); b.Remove(drop); gone.add(id(drop)); stats['dup via'] += 1
# ---------------------------------------------------------------- 3. power widths
if '3' in STEPS:
    want = {('/core/' + n if n not in ('GND', 'VCC_RGB') else n) for n in POWER}
    for t in tracks():
        if locked(t) or t.GetNetname() not in want or t.GetNetname() == 'GND':
            continue
        for w in (0.6, 0.5, 0.4):
            W = FromMM(w)
            if W <= t.GetWidth():
                break
            if seg_ok(t.GetStart(), t.GetEnd(), W, t.GetLayer(), t.GetNetCode(), {id(t)}):
                index(t, False); t.SetWidth(W); index(t); stats['widened %.1f' % w] += 1
                break
# ---------------------------------------------------------------- 4. vias out of SMD pads
if '4' in STEPS:
    ends = endpoints_at()
    for v in vias():
        if locked(v):
            continue
        P = v.GetPosition()
        net = v.GetNetCode()
        hit = None
        for q in pads:
            if q.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or q.GetNetCode() != net:
                continue
            ref = q.GetParentFootprint().GetReference()
            if ONLY and '%s.%s' % (ref, q.GetNumber()) not in ONLY:
                continue
            if ref in NOT_REFS:
                continue
            if '%s.%s' % (ref, q.GetNumber()) in SKIP or ref.startswith(('U101', 'TP', 'J10')) or (ref in ('U107', 'U108') and q.GetNumber() == '7') or \
                    ToMM(q.GetSize().x) * ToMM(q.GetSize().y) > 1.6:      # module, test pads, eFuse thermal pads
                continue
            L = pcbnew.B_Cu if q.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu
            if q.GetEffectiveShape(L).Collide(pcbnew.SHAPE_CIRCLE(P, v.GetWidth(L) // 2), 0):
                hit = (q, L)
                break
        if not hit:
            continue
        q, PL = hit
        OL = pcbnew.F_Cu if PL == pcbnew.B_Cu else pcbnew.B_Cu
        c = q.GetPosition()
        base = math.atan2(P.y - c.y, P.x - c.x) if (P.x, P.y) != (c.x, c.y) else 0.0
        own = {id(v)}
        # track ends anywhere on the via's copper (not only at its centre) were joined through it: they are snapped
        # to the centre when the via moves, so the links below keep them connected
        rv = max(v.GetWidth(pcbnew.F_Cu), v.GetWidth(pcbnew.B_Cu)) // 2
        near = [(t, which) for t in tracks() if t.GetNetCode() == net and not locked(t)
                for which, e in ((0, t.GetStart()), (1, t.GetEnd())) if (e.x, e.y) != (P.x, P.y) and (e - P).EuclideanNorm() <= rv]
        other_tracks = ends[((P.x, P.y), OL)] + [x for x in near if x[0].GetLayer() == OL]
        same_tracks = ends[((P.x, P.y), PL)] + [x for x in near if x[0].GetLayer() == PL]
        same_out = bool(same_tracks) and not q.GetEffectiveShape(PL).Collide(pcbnew.SHAPE_CIRCLE(P, 0), 0)
        own |= {id(t) for t, _ in other_tracks + same_tracks}
        done = False
        for k in range(16):
            ang = base + (k + 1) // 2 * (math.pi / 8) * (1 if k % 2 else -1)
            for r in [x * 0.05 for x in range(4, 30)]:
                N = VECTOR2I(int(c.x + FromMM(r) * math.cos(ang)), int(c.y + FromMM(r) * math.sin(ang)))
                hole = pcbnew.SHAPE_CIRCLE(N, v.GetDrillValue() // 2)
                if q.GetEffectiveShape(PL).Collide(pcbnew.SHAPE_CIRCLE(N, v.GetDrillValue() // 2 + FromMM(0.1)), 0) or \
                   q.GetEffectiveShape(PL).Collide(pcbnew.SHAPE_CIRCLE(N, v.GetWidth(PL) // 2), 0) and r < 0.2:
                    continue
                # the via must not sit on another pad of its own net either (would just move the problem)
                if any(o is not q and o.GetNetCode() == net and o.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and
                       o.GetEffectiveShape(PL if o.IsOnLayer(PL) else OL).Collide(pcbnew.SHAPE_CIRCLE(N, v.GetWidth(PL) // 2), 0) for o in pads):
                    continue
                vs = pcbnew.SHAPE_CIRCLE(N, v.GetWidth(PL) // 2)
                if not (free(vs, PL, net, own, hole=hole) and free(pcbnew.SHAPE_CIRCLE(N, v.GetWidth(OL) // 2), OL, net, own, hole=hole)):
                    continue
                wd = FromMM(0.3)
                if not seg_ok(c, N, wd, PL, net, own):
                    continue
                if other_tracks and not seg_ok(P, N, max(t.GetWidth() for t, _ in other_tracks), OL, net, own):
                    continue
                if same_out and not seg_ok(P, N, max(t.GetWidth() for t, _ in same_tracks), PL, net, own):
                    continue
                # apply
                for t, which in near:
                    move_end(t, which, P)
                index(v, False); v.SetPosition(N); index(v)
                nt = pcbnew.PCB_TRACK(b); nt.SetStart(c); nt.SetEnd(N); nt.SetWidth(wd); nt.SetLayer(PL); nt.SetNetCode(net); b.Add(nt); index(nt)
                if other_tracks:                  # one link on the other layer, as wide as the widest track that met there
                    w2 = max(t.GetWidth() for t, _ in other_tracks)
                    e = pcbnew.PCB_TRACK(b); e.SetStart(P); e.SetEnd(N); e.SetWidth(w2); e.SetLayer(OL); e.SetNetCode(net); b.Add(e); index(e)
                if same_out:                      # tracks on the pad's layer that met the via outside the pad
                    w3 = max(t.GetWidth() for t, _ in same_tracks)
                    e = pcbnew.PCB_TRACK(b); e.SetStart(P); e.SetEnd(N); e.SetWidth(w3); e.SetLayer(PL); e.SetNetCode(net); b.Add(e); index(e)
                stats['via out of %s.%s' % (q.GetParentFootprint().GetReference(), q.GetNumber())] += 1
                done = True
                break
            if done:
                break
        if not done:
            stats['via in pad kept'] += 1
            print('  kept via in pad %s.%s at (%.2f, %.2f)' % (q.GetParentFootprint().GetReference(), q.GetNumber(), ToMM(P.x), ToMM(P.y)))
    for t in [t for t in tracks() if t.GetLength() == 0]:     # stubs that lay wholly on a moved via
        b.Remove(t); stats['zero-length track removed'] += 1
b.Save(pcb)
print('bar_polish:', dict(stats))
