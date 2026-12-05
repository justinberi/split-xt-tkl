"""Trim dangling track ends back to the last same-net via / pad the track passes over (instead of deleting the track,
which would cut a live run).  Dangling vias off the interface line are removed.
KiCad python: python3.11 trim_stubs.py BOARD.kicad_pcb DRC.json [Y_IFACE_BOARD_MM=41.2]"""
import sys, json
import pcbnew
from pcbnew import ToMM, VECTOR2I
b = pcbnew.LoadBoard(sys.argv[1]); d = json.load(open(sys.argv[2]))
yi = float(sys.argv[3]) if len(sys.argv) > 3 else 41.2
tracks = {t.m_Uuid.AsString(): t for t in b.GetTracks()}
vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
pads = [p for f in b.GetFootprints() for p in f.Pads()]
todo, n = [], 0
for v in d['violations']:
    if v['type'] not in ('track_dangling', 'via_dangling'):
        continue
    it = v['items'][0]; t = tracks.get(it['uuid'])
    if t is None or t.IsLocked():
        continue
    if t.GetClass() == 'PCB_VIA':
        if abs(ToMM(t.GetY()) - yi) > 0.05:
            todo.append(t)
        continue
    L0, net0 = t.GetLayer(), t.GetNetCode()
    def touched(pt):
        c0 = pcbnew.SHAPE_CIRCLE(pt, t.GetWidth() // 2)
        for o in list(tracks.values()) + pads:
            if o is t or o.GetNetCode() != net0 or not o.IsOnLayer(L0):
                continue
            if o.GetEffectiveShape(L0).Collide(c0, 0):
                return True
        return False
    a, c = t.GetStart(), t.GetEnd()
    ta, tc = touched(a), touched(c)
    if ta == tc:
        continue                              # both or neither end free: leave it
    dang_start = not ta
    far = c if dang_start else a; dang = a if dang_start else c
    L, net = t.GetLayer(), t.GetNetCode()
    best = None
    shape = t.GetEffectiveShape(L)
    for o in vias + pads:
        if o.GetNetCode() != net or not o.IsOnLayer(L):
            continue
        if not o.GetEffectiveShape(L).Collide(shape, 0):
            continue
        p = o.GetPosition()
        dd = (p - dang).EuclideanNorm()
        if (p - far).EuclideanNorm() > 1000 and (best is None or dd < best[0]):
            best = (dd, p)
    if best is None:
        continue
    if dang_start:
        t.SetStart(best[1])
    else:
        t.SetEnd(best[1])
    n += 1
    print('  trimmed %s at (%.2f, %.2f)' % (t.GetNetname().replace('/core/', ''), ToMM(dang.x) - 20, ToMM(dang.y) - 20))
for t in todo:
    b.Remove(t)
b.Save(sys.argv[1]); print('trim_stubs: %d trimmed, %d vias removed' % (n, len(todo)))
