"""List GND items cut off from the main ground, using KiCad's own connectivity (clusters of pads, vias, tracks and
zone fills).  KiCad python: python3.11 gnd_groups.py BOARD [OFFSET_X OFFSET_Y]"""
import sys
import pcbnew
from pcbnew import ToMM
b = pcbnew.LoadBoard(sys.argv[1])
ox, oy = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (0.0, 0.0)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.BuildConnectivity()
c = b.GetConnectivity()
items = [t for t in b.GetTracks() if t.GetNetname() == 'GND']
items += [p for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetname() == 'GND']
seen, clusters = set(), []
for it in items:
    k = it.m_Uuid.AsString()
    if k in seen:
        continue
    conn = [x for x in c.GetConnectedItems(it) if x.GetNetname() == 'GND']
    cl = {k: it}
    for x in conn:
        cl[x.m_Uuid.AsString()] = x
    seen |= set(cl)
    clusters.append(list(cl.values()))
clusters.sort(key=len, reverse=True)
def desc(x):
    p = x.GetPosition()
    if isinstance(x, pcbnew.PAD):
        n = 'pad %s.%s' % (x.GetParentFootprint().GetReference(), x.GetNumber())
    else:
        n = x.GetClass()
    return '%s (%.2f,%.2f)' % (n, ToMM(p.x) - ox, ToMM(p.y) - oy)
print('GND clusters: %d; main has %d items' % (len(clusters), len(clusters[0]) if clusters else 0))
for cl in clusters[1:]:
    print(' cut off:', '; '.join(desc(x) for x in cl[:8]))
