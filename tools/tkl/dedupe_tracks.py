"""Remove duplicate track segments: same net, layer and width, both ends within 2 µm of another segment's (either way
round).  The first of each pair (a locked one if either is) stays.

KiCad python:  python3.11 dedupe_tracks.py BOARD     (review 26, design review 2: 47 on the left half from 1dc3809)
"""
import sys
import pcbnew

B = sys.argv[1]
b = pcbnew.LoadBoard(B)
T = 2000
key = lambda q: (round(q.x / T), round(q.y / T))
seen = {}
rm = []
tracks = sorted([t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK'], key=lambda t: not t.IsLocked())
for t in tracks:
    a, c = key(t.GetStart()), key(t.GetEnd())
    k = (t.GetNetCode(), t.GetLayer(), t.GetWidth(), min(a, c), max(a, c))
    near = [k] + [(k[0], k[1], k[2], (min(a, c)[0] + i, min(a, c)[1] + j), (max(a, c)[0] + m, max(a, c)[1] + n))
                  for i in (-1, 0, 1) for j in (-1, 0, 1) for m in (-1, 0, 1) for n in (-1, 0, 1)]
    if any(n in seen for n in near):
        rm.append(t)
    else:
        seen[k] = t
for t in rm:
    b.Remove(t)
b.Save(B)
print('dedupe_tracks %s: %d duplicate segments removed' % (B.split('/')[-1], len(rm)))
