"""Reload footprints from the library in place (position, side, orientation, fields, pad nets kept).
KiCad python:  python3.11 refresh_fp.py BOARD.kicad_pcb PRETTY_DIR REF [REF ...]"""
import sys
import pcbnew
pcb, pretty, refs = sys.argv[1], sys.argv[2], set(sys.argv[3:])
b = pcbnew.LoadBoard(pcb)
olds = [f for f in b.GetFootprints() if f.GetReference() in refs]
data = []
for f in olds:
    data.append(dict(ref=f.GetReference(), val=f.GetValue(), fp=str(f.GetFPID().GetLibItemName()), lib=str(f.GetFPID().GetLibNickname()),
                     pos=f.GetPosition(), rot=f.GetOrientationDegrees(), flip=f.IsFlipped(), path=f.GetPath(),
                     sheet=(f.GetSheetname(), f.GetSheetfile()), attrs=f.GetAttributes(), locked=f.IsLocked(),
                     fields={fl.GetName(): fl.GetText() for fl in f.GetFields() if fl.GetName() not in ('Reference', 'Value', 'Footprint')},
                     nets={p.GetNumber(): p.GetNet() for p in f.Pads() if p.GetNumber()},
                     group=f.GetParentGroup()))
io = pcbnew.PCB_IO_KICAD_SEXPR()
for d, f in zip(data, olds):
    n = io.FootprintLoad(pretty, d['fp'])
    n.SetFPIDAsString('%s:%s' % (d['lib'], d['fp']))
    n.SetReference(d['ref']); n.SetValue(d['val'])
    for k, v in d['fields'].items():
        n.SetField(k, v)
        if n.GetField(k):
            n.GetField(k).SetVisible(False)
    n.SetPath(d['path']); n.SetSheetname(d['sheet'][0]); n.SetSheetfile(d['sheet'][1])
    n.SetAttributes(d['attrs'])
    g = d['group']
    b.Remove(f)
    b.Add(n)
    n.SetPosition(d['pos'])
    if d['flip']:
        n.Flip(n.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    n.SetOrientationDegrees(d['rot'])
    n.SetPosition(d['pos'])
    for p in n.Pads():
        if p.GetNumber() in d['nets']:
            p.SetNet(d['nets'][p.GetNumber()])
    n.SetLocked(d['locked'])
    if g:
        g.AddItem(n)
    print('refreshed', d['ref'])
b.Save(pcb)
