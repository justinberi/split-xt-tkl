"""Split TKL review 23 (design review 1): R124 100k from U113's input (P0.20) to GND.

python3 eco_u113_pulldown_sch.py CORE.kicad_sch     (each of the four identical core sheets; idempotent)

TI (SN74LV1T34, SCLS743 8.3.3): never leave the input floating.  P0.20 is undriven between the RGB rail coming up and
the LED driver starting, and while the driver's sleep pin state disconnects the pin; a floating CMOS input on the
powered buffer draws extra current and can toggle the chain.  100k holds it low (33 uA at 3.3 V while the line is
high, only during data bursts).  The resistor sits above U113 with a P0.20 label and a GND symbol on its pins.
"""
import sys
import uuid

SCH = sys.argv[1]
t = open(SCH).read()
if '"Reference" "R124"' in t:
    print(SCH, 'already done'); sys.exit(0)
U = lambda k: str(uuid.uuid5(uuid.NAMESPACE_URL, 'split-tkl/R124/' + k))
PATHS = [('core-bar-left', '/f4b75046-2487-5ece-a46c-d0a42a4f38e0/d386e815-dce9-55a4-87c1-c7fdd1f89cd5'),
         ('core-bar-right', '/6bde74c6-7573-53a8-9700-51ad4d023335/d386e815-dce9-55a4-87c1-c7fdd1f89cd5'),
         ('left', '/a21cdb34-734c-5aab-b01f-49d96f746b75/d386e815-dce9-55a4-87c1-c7fdd1f89cd5'),
         ('right', '/5786d9ac-b25e-5c20-bfaa-211ed6695d3d/d386e815-dce9-55a4-87c1-c7fdd1f89cd5')]
for _, p in PATHS:
    assert p in t
inst = lambda ref: '(instances ' + ' '.join('(project "%s" (path "%s" (reference "%s") (unit 1)))' % (n, p, ref) for n, p in PATHS) + ')'
X, Y = 160.02, 149.86                     # pins 1 (P0.20) at X-5.08, 2 (GND) at X+5.08
f = lambda k, v, dx, dy, hide: '(property "%s" "%s" (at %g %g 0) (effects (font (size 1.27 1.27))%s))' % (k, v, X + dx, Y + dy, ' (hide yes)' if hide else '')
R = ('(symbol (lib_id "zx66core:Resistor") (at %g %g 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid %s) ' % (X, Y, U('sym'))
     + ' '.join([f('Reference', 'R124', 2.54, -3.81, False), f('Value', '100K', 2.54, 3.81, False),
                 f('Footprint', 'zx66core:R_0402_1005Metric', 0, 0, True), f('Datasheet', '', 0, 0, True),
                 f('KiLib_Generator', 'SMD_2terminal_chip_molded', 0, 0, True), f('LCSC', 'C25741', 0, 0, True),
                 f('MPN', '0402WGF1003TCE', 0, 0, True), f('Manufacturer', 'UNI-ROYAL(Uniroyal Elec)', 0, 0, True)])
     + ' (pin "2" (uuid %s)) (pin "1" (uuid %s)) %s)' % (U('p2'), U('p1'), inst('R124')))
G = ('(symbol (lib_id "zx66core:PWR_GND_Ground-GND") (at %g %g 0) (unit 1) (exclude_from_sim no) (in_bom no) (on_board no) (dnp no) (uuid %s) ' % (X + 5.08, Y, U('gnd'))
     + '(property "Reference" "#PWR021" (at %g %g 0) (effects (font (size 1.27 1.27)) (hide yes))) ' % (X + 5.08, Y - 2.54)
     + '(property "Value" "GND" (at %g %g 0) (effects (font (size 1.27 1.27)))) ' % (X + 5.08, Y + 3.81)
     + '(property "Footprint" "" (at %g %g 0) (effects (font (size 1.27 1.27)) (hide yes))) (property "Datasheet" "" (at %g %g 0) (effects (font (size 1.27 1.27)) (hide yes))) ' % (X + 5.08, Y, X + 5.08, Y)
     + '(pin "1" (uuid %s)) %s)' % (U('gndpin'), inst('#PWR021')))
L = '(label "P0.20" (at %g %g 180) (effects (font (size 1.27 1.27)) (justify right bottom)) (uuid %s))' % (X - 5.08, Y, U('label'))
N = ('(text "R124 100k (review 23): holds U113\'s input low while P0.20 is not driven (TI: never leave it floating)." '
     '(exclude_from_sim no) (at %g %g 0) (effects (font (size 1.016 1.016)) (justify left bottom)) (uuid %s))' % (X - 7.62, Y - 6.35, U('note')))
assert '"#PWR021"' not in t
i = t.rstrip().rfind('\n)')                     # the sheet's closing paren
assert i > 0 and t[i:].strip() == ')'
t = t[:i] + '\n' + R + '\n' + G + '\n' + L + '\n' + N + t[i:]
open(SCH, 'w').write(t)
print(SCH, 'R124 added')
