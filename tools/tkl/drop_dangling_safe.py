"""Remove copper DRC reports as dangling (track_dangling / via_dangling), except the bar interface vias (y = 21.2 bar mm)
and everything locked.  KiCad python: python3.11 drop_dangling_safe.py BOARD.kicad_pcb DRC.json [Y_IFACE_BOARD_MM=41.2]"""
import sys, json
import pcbnew
from pcbnew import FromMM, ToMM
b = pcbnew.LoadBoard(sys.argv[1]); d = json.load(open(sys.argv[2]))
yi = float(sys.argv[3]) if len(sys.argv) > 3 else 41.2
uu = {}
for t in b.GetTracks():
    uu[t.m_Uuid.AsString()] = t
n = 0
for v in d['violations']:
    if v['type'] not in ('track_dangling', 'via_dangling'):
        continue
    for it in v['items']:
        t = uu.get(it['uuid'])
        if t is None or t.IsLocked():
            continue
        if t.GetClass() == 'PCB_VIA' and abs(ToMM(t.GetY()) - yi) < 0.05:
            continue
        b.Remove(t); uu.pop(it['uuid']); n += 1
b.Save(sys.argv[1]); print('drop_dangling_safe: removed %d' % n)
