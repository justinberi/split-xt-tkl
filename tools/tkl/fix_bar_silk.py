"""Re-apply the core bar's generated silk labels (bar_pcb.py rules) on a bar or a half: the power-switch 'ON' arrow
and the battery-pad 'BAT+ / BAT-' labels.  Both are mirrored B.SilkS text, read from the back, where top-view -x is
on the reader's right.  Idempotent.  KiCad python: python3.11 fix_bar_silk.py BOARD.kicad_pcb"""
import sys, pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

b = pcbnew.LoadBoard(sys.argv[1])
fp = {f.GetReference(): f for f in b.GetFootprints()}
pad = lambda r, n: [p for p in fp[r].Pads() if p.GetNumber() == n][0].GetPosition()
sw, q, j = fp['SW101'].GetPosition(), fp['Q103'].GetPosition(), fp['J103'].GetPosition()
s = 1 if pad('SW101', '1').x > pad('SW101', '3').x else -1
tx = ToMM(sw.x) + s * 2.6
if abs(tx - ToMM(q.x)) < 3.0:
    tx = ToMM(sw.x)
want = {'on': ('< ON' if s > 0 else 'ON >', VECTOR2I(FromMM(tx), sw.y + FromMM(5.2))),
        'bat': ('BAT+ BAT-' if pad('J103', '1').x < pad('J103', '2').x else 'BAT- BAT+', VECTOR2I(j.x, j.y + FromMM(3.4)))}
# review 11: J103 turned 90 degrees (pads stacked): a side-by-side 'BAT- BAT+' label would mislabel them; the
# footprint's own '+' / 'BAT' marks remain
vertical = abs(ToMM(pad('J103', '1').x) - ToMM(pad('J103', '2').x)) < 0.1
drop = []
for d in b.GetDrawings():
    if d.GetClass() != 'PCB_TEXT':
        continue
    k = 'on' if d.GetText() in ('ON >', '< ON') else 'bat' if d.GetText() in ('BAT- BAT+', 'BAT+ BAT-') else None
    if k == 'bat' and vertical:
        drop.append(d); print('bat: %r at (%.2f, %.2f) removed (J103 vertical)' % (d.GetText(), ToMM(d.GetPosition().x), ToMM(d.GetPosition().y)))
        continue
    if k:
        txt, pos = want[k]
        print('%s: %r at (%.2f, %.2f) -> %r at (%.2f, %.2f)' % (k, d.GetText(), ToMM(d.GetPosition().x), ToMM(d.GetPosition().y), txt, ToMM(pos.x), ToMM(pos.y)))
        d.SetText(txt); d.SetPosition(pos)
for d in drop:
    b.Remove(d)
b.Save(sys.argv[1])
