"""List a net's tracks / vias in bar mm (board - 20): python3.11 net_tracks.py BOARD NET [X0 Y0 X1 Y1]"""
import sys, pcbnew
from pcbnew import ToMM
b = pcbnew.LoadBoard(sys.argv[1]); net = sys.argv[2]
box = [float(v) for v in sys.argv[3:7]] if len(sys.argv) > 6 else None
names = {net, '/core/' + net}
f = lambda p: (round(ToMM(p.x) - 20, 2), round(ToMM(p.y) - 20, 2))
inb = lambda p: box is None or (box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3])
for t in b.GetTracks():
    if t.GetNetname() not in names:
        continue
    if t.GetClass() == 'PCB_VIA':
        if inb(f(t.GetPosition())):
            print('via', f(t.GetPosition()), 'L' if t.IsLocked() else '')
    elif inb(f(t.GetStart())) or inb(f(t.GetEnd())):
        print(b.GetLayerName(t.GetLayer()), f(t.GetStart()), f(t.GetEnd()), round(ToMM(t.GetWidth()), 3), 'L' if t.IsLocked() else '')
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname() in names and inb(f(p.GetPosition())):
            print('pad', fp.GetReference() + '.' + p.GetNumber(), f(p.GetPosition()))
