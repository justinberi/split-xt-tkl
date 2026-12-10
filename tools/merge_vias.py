"""Merge same-net vias closer than 0.35 mm centre to centre (KiCad's hole_to_hole warning: two router or stitching
passes dropping a via at nearly the same spot): the tracks ending at the second move onto the first, which stays;
the second goes, and so does any track left with no length.  With DRC.json: a signal via KiCad calls dangling (an
escape via the route ended up passing on one layer) goes too, its tracks meeting at its centre as before; GND vias
(the pours are their other layer) and vias within 1.2 mm of the board's outline (a bar's interface vias, met by the
next board) stay.
KiCad python: python3.11 merge_vias.py BOARD.kicad_pcb [DRC.json]"""
import sys
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
tracks = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
lim = pcbnew.FromMM(0.35)
gone, done = [], set()
for i, a in enumerate(vias):
    if a.m_Uuid.AsString() in done:
        continue
    for v in vias[i + 1:]:
        if v.m_Uuid.AsString() in done or v.GetNetCode() != a.GetNetCode():
            continue
        if (v.GetPosition() - a.GetPosition()).EuclideanNorm() >= lim:
            continue
        keep, drop = (v, a) if v.IsLocked() and not a.IsLocked() else (a, v)
        if drop.IsLocked():
            continue
        r = drop.GetWidth(pcbnew.F_Cu) // 2
        for t in tracks:
            if t.GetNetCode() != drop.GetNetCode():
                continue
            if (t.GetStart() - drop.GetPosition()).EuclideanNorm() <= r:
                t.SetStart(keep.GetPosition())
            if (t.GetEnd() - drop.GetPosition()).EuclideanNorm() <= r:
                t.SetEnd(keep.GetPosition())
        gone.append(drop); done.add(drop.m_Uuid.AsString())
        if keep is v:
            break
import json
flag = set()
if len(sys.argv) > 2:
    flag = {it['uuid'] for x in json.load(open(sys.argv[2]))['violations'] if x['type'] == 'via_dangling' for it in x['items']}
eb = b.GetBoardEdgesBoundingBox()
edge = pcbnew.FromMM(1.2)
lone = 0
for v in vias:
    q = v.GetPosition()
    if v.m_Uuid.AsString() in done or v.m_Uuid.AsString() not in flag or v.GetNetname() == 'GND':
        continue
    if min(q.x - eb.GetX(), eb.GetRight() - q.x, q.y - eb.GetY(), eb.GetBottom() - q.y) < edge:
        continue
    r = v.GetWidth(pcbnew.F_Cu) // 2
    at = [t for t in tracks if t.GetNetCode() == v.GetNetCode() and
          ((t.GetStart() - v.GetPosition()).EuclideanNorm() <= r or (t.GetEnd() - v.GetPosition()).EuclideanNorm() <= r)]
    if len({t.GetLayer() for t in at}) > 1:
        continue
    for t in at:                                          # the tracks keep meeting: all onto the via's centre
        if (t.GetStart() - v.GetPosition()).EuclideanNorm() <= r:
            t.SetStart(v.GetPosition())
        if (t.GetEnd() - v.GetPosition()).EuclideanNorm() <= r:
            t.SetEnd(v.GetPosition())
    gone.append(v); done.add(v.m_Uuid.AsString()); lone += 1
short = [t for t in tracks if t.GetStart() == t.GetEnd()]
for t in gone + short:
    b.Remove(t)
b.Save(sys.argv[1])
print('merged vias:', len(gone) - lone, '; one-layer signal vias dropped:', lone, '; zero-length tracks dropped:', len(short))
