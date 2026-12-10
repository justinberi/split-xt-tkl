"""Remove exactly the tracks KiCad's DRC reports as dangling (track_dangling), e.g. a hand fan-out stub the router
did not end up using.  A locked track (a hand-placed lane the router tapped part-way along) is not removed: its loose
end is cut back to the last same-net connection on it (a via, a track end or a pad over it); a locked sliver
(under 0.3 mm) hanging off a connection goes.
KiCad python: python3.11 drop_dangling.py BOARD.kicad_pcb DRC.json"""
import sys, json
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
d = json.load(open(sys.argv[2]))
ids = {it['uuid'] for v in d['violations'] if v['type'] == 'track_dangling' for it in v['items']}
gone, cut = [], 0
for t in [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.m_Uuid.AsString() in ids]:
    if not t.IsLocked():
        gone.append(t)
        continue
    net, lay = t.GetNetCode(), t.GetLayer()
    others = [o for o in b.GetTracks() if o.GetNetCode() == net and o.m_Uuid.AsString() != t.m_Uuid.AsString()]
    pts = []                                              # (point, reach): connection points near the track's line
    for o in others:
        if o.GetClass() == 'PCB_VIA':
            pts.append((o.GetPosition(), o.GetWidth(pcbnew.F_Cu) // 2))
        elif o.GetLayer() == lay:
            pts += [(o.GetStart(), o.GetWidth() // 2), (o.GetEnd(), o.GetWidth() // 2)]
    pads = [p for g in b.GetFootprints() for p in g.Pads() if p.GetNetCode() == net and p.IsOnLayer(lay)]
    def joined(q):
        return any((q - p).EuclideanNorm() <= r for p, r in pts) or any(p.HitTest(q) for p in pads)
    s, e = t.GetStart(), t.GetEnd()
    loose = [q for q in (s, e) if not joined(q)]
    if len(loose) != 1:
        if t.GetLength() < pcbnew.FromMM(0.3):            # a sliver whose far end sits within a neighbour's end
            gone.append(t)
        continue
    q0 = loose[0]
    keep = e if q0 == s else s
    seg = pcbnew.SEG(keep, q0)
    best = None
    for p, r in pts:                                       # the connection on the line nearest the loose end
        if seg.Distance(p) <= r:
            n = seg.NearestPoint(p)
            if best is None or (n - q0).EuclideanNorm() < (best - q0).EuclideanNorm():
                best = n
    if best is None or best == keep:
        if joined(keep) and t.GetLength() < pcbnew.FromMM(0.3):   # a sliver past the last connection: nothing to keep
            gone.append(t)
        continue
    if q0 == s:
        t.SetStart(best)
    else:
        t.SetEnd(best)
    cut += 1
for t in gone:
    b.Remove(t)
b.Save(sys.argv[1])
print('dropped dangling tracks:', len(gone), '; locked ones cut back:', cut)
