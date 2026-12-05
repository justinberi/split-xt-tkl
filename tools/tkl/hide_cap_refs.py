"""Hide the reference text of the key-side LED decoupling caps (C1..C99, LCSC C14663, on VCC_RGB/GND): next to the
LED the 0603's reference lands on the LED's pads and the switch's centre hole (silk_over_copper).  JLC places by the
CPL file; the bar's references are hidden the same way.
KiCad python: python3.11 hide_cap_refs.py BOARD.kicad_pcb"""
import sys
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
n = 0
for f in list(b.GetFootprints()):
    r = f.GetReference()
    if not (r.startswith('C') and r[1:].isdigit() and int(r[1:]) < 100):
        continue
    if sorted(p.GetNetname() for p in list(f.Pads())) != ['GND', 'VCC_RGB'] or f.GetFieldText('LCSC') != 'C14663':
        continue                               # only the per-LED caps (gen_tkl LED_CAP_FIELDS)
    f.Reference().SetVisible(False); n += 1
b.Save(sys.argv[1]); print('hide_cap_refs: %d references hidden' % n)
