"""Replace router staircases (runs of >= 3 tiny segments, each < MAXLEN mm, joined end to end on one layer with
nothing else at the joints) by one straight segment, then keep only the replacements that DRC accepts
(review 16: the autorouter hugs NPTH and track clearance contours with 0.06 mm steps).
KiCad python:  python3.11 destair.py BOARD.kicad_pcb CLI [MAXLEN=0.2]
The board must sit in its project directory (DRC rules)."""
import sys, os, json, math, subprocess, tempfile, collections
import pcbnew
from pcbnew import ToMM, FromMM

path, CLI = sys.argv[1], sys.argv[2]
MAXLEN = float(sys.argv[3]) if len(sys.argv) > 3 else 0.2
key = lambda v: (v.x, v.y)


def find_runs(b):
    pads = collections.defaultdict(set)
    for f in b.GetFootprints():
        for p in f.Pads():
            pads[p.GetNetCode()].add(key(p.GetPosition()))
    vias = {(t.GetNetCode(), key(t.GetPosition())) for t in b.GetTracks() if t.GetClass() == 'PCB_VIA'}
    ends = collections.defaultdict(list)          # (net, layer, point) -> tracks ending there
    tr = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and not t.IsLocked()]
    for t in tr:
        for q in (t.GetStart(), t.GetEnd()):
            ends[(t.GetNetCode(), t.GetLayer(), key(q))].append(t)
    small = {id(t) for t in tr if ToMM(t.GetLength()) < MAXLEN}
    seen, runs = set(), []

    def joint_ok(t, q):
        k = (t.GetNetCode(), t.GetLayer(), key(q))
        return len(ends[k]) == 2 and (t.GetNetCode(), key(q)) not in vias and key(q) not in pads[t.GetNetCode()]

    def other(t, q):
        a, c = t.GetStart(), t.GetEnd()
        return c if key(a) == key(q) else a
    for t in tr:
        if id(t) not in small or id(t) in seen:
            continue
        run = [t]; seen.add(id(t))
        # extend both ways through degree-2 joints into other small segments
        for direction in (0, 1):
            cur = t; q = cur.GetEnd() if direction == 0 else cur.GetStart()
            while joint_ok(cur, q):
                nx = [o for o in ends[(cur.GetNetCode(), cur.GetLayer(), key(q))] if o is not cur][0]
                if id(nx) not in small or id(nx) in seen:
                    break
                seen.add(id(nx)); (run.append if direction == 0 else lambda x: run.insert(0, x))(nx)
                q = other(nx, q); cur = nx
        if len(run) >= 3:
            runs.append(run)
    return runs


def run_ends(run):
    pts = collections.Counter()
    for t in run:
        pts[key(t.GetStart())] += 1; pts[key(t.GetEnd())] += 1
    e = [p for p, n in pts.items() if n == 1]
    return e if len(e) == 2 else None


b = pcbnew.LoadBoard(path)
runs = [r for r in find_runs(b) if run_ends(r)]
KEEP, new = [], []
for r in runs:
    (x1, y1), (x2, y2) = run_ends(r)
    t0 = r[0]
    n = pcbnew.PCB_TRACK(b); n.SetStart(pcbnew.VECTOR2I(x1, y1)); n.SetEnd(pcbnew.VECTOR2I(x2, y2))
    n.SetWidth(max(t.GetWidth() for t in r)); n.SetLayer(t0.GetLayer()); n.SetNet(t0.GetNet())
    for t in r:
        b.Remove(t)
    KEEP += r
    b.Add(n); new.append((n, [(t.GetStart(), t.GetEnd(), t.GetWidth(), t.GetLayer(), t.GetNetname()) for t in r]))
b.Save(path)
print('destair: %d staircases (%d segments) replaced' % (len(new), sum(len(r) for _, r in new)))
new = [((pcbnew.VECTOR2I(n.GetStart()), pcbnew.VECTOR2I(n.GetEnd()), n.GetNetname()), r) for n, r in new]
# DRC: undo the replacements that collide with something
j = tempfile.mktemp(suffix='.json')
subprocess.run([CLI, 'pcb', 'drc', '--format', 'json', '--severity-error', '-o', j, path], capture_output=True, cwd=os.path.dirname(os.path.abspath(path)))
d = json.load(open(j)); os.remove(j)
bad = set()
for v in d['violations']:
    for it in v['items']:
        bad.add((round(it['pos']['x'], 3), round(it['pos']['y'], 3)))
unc = len(d.get('unconnected_items', []))
b = pcbnew.LoadBoard(path)
undo = 0
for (ns, ne, nn), r in new:
    s, e = (round(ToMM(ns.x), 3), round(ToMM(ns.y), 3)), (round(ToMM(ne.x), 3), round(ToMM(ne.y), 3))
    hit = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == nn
           and {(round(ToMM(t.GetStart().x), 3), round(ToMM(t.GetStart().y), 3)), (round(ToMM(t.GetEnd().x), 3), round(ToMM(t.GetEnd().y), 3))} == {s, e}]
    near = any(math.hypot(px - (s[0] + e[0]) / 2, py - (s[1] + e[1]) / 2) < 1.0 + math.hypot(s[0] - e[0], s[1] - e[1]) / 2 for px, py in bad)
    if near and hit:
        b.Remove(hit[0]); KEEP.append(hit[0])
        for st, en, w, lay, net in r:
            c = pcbnew.PCB_TRACK(b); c.SetStart(st); c.SetEnd(en); c.SetWidth(w); c.SetLayer(lay); c.SetNet(b.FindNet(net))
            b.Add(c)
        undo += 1
b.Save(path)
print('destair: %d undone after DRC (%d error items, %d unconnected before undo)' % (undo, len(bad), unc))
