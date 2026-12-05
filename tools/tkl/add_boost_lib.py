"""Split TKL review 9: the LED-rail boost (TI TPS61023) and its inductor in the split-tkl library.

python3 add_boost_lib.py KICAD_DIR KICAD_FOOTPRINT_DIR       (idempotent)
Symbols (all pins passive, as the other zx66core power parts, so ERC needs no power flags):
  "zx66core:TPS61023": DRL / SOT-563 pinout (datasheet SLVSF14B section 5): 1 FB, 2 EN, 3 VIN, 4 GND, 5 SW, 6 VOUT.
      left  VIN (-7.62, 2.54), EN (-7.62, -2.54); right SW (7.62, 2.54), VOUT (7.62, 0), FB (7.62, -2.54);
      bottom GND (0, -7.62)
  "zx66core:L": inductor, pin 1 (0, 3.81) top, pin 2 (0, -3.81) bottom (same pin places as "C").
Footprints copied from KiCad: Package_TO_SOT_SMD/SOT-563, Inductor_SMD/L_1008_2520Metric.
"""
import sys, os, shutil

K, FPDIR = sys.argv[1], sys.argv[2]
LIB = os.path.join(K, 'split-tkl', 'lib')
F = '(effects (font (size 1.016 1.016)))'


def pin(name, num, x, y, a, hide=False):
    return '(pin passive line (at %g %g %d) (length 2.54)%s (name "%s" %s) (number "%s" %s))' % (
        x, y, a, ' (hide yes)' if hide else '', name, F, num, F)


SYMS = {
 'TPS61023': '''(symbol "TPS61023"
(pin_names (offset 0.508))
(exclude_from_sim no) (in_bom yes) (on_board yes)
(property "Reference" "U" (at 0 6.35 0) (effects (font (size 1.27 1.27))))
(property "Value" "TPS61023DRLR" (at 0 -10.16 0) (effects (font (size 1.27 1.27))))
(property "Footprint" "zx66core:SOT-563" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
(property "Datasheet" "https://www.ti.com/lit/ds/symlink/tps61023.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
(property "Description" "Synchronous boost, 0.5-5.5 V in, 2.2-5.5 V out, valley switch current limit 2.7 A min / 3.7 A typ, pass-through, true disconnect, SOT-563" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
(symbol "TPS61023_0_1" (rectangle (start -5.08 5.08) (end 5.08 -5.08) (stroke (width 0.254) (type default)) (fill (type background))))
(symbol "TPS61023_1_1" %s %s %s %s %s %s)
)''' % (pin('VIN', '3', -7.62, 2.54, 0), pin('EN', '2', -7.62, -2.54, 0), pin('SW', '5', 7.62, 2.54, 180),
        pin('VOUT', '6', 7.62, 0, 180), pin('FB', '1', 7.62, -2.54, 180), pin('GND', '4', 0, -7.62, 90)),
 'L': '''(symbol "L"
(pin_numbers (hide yes)) (pin_names (offset 0) (hide yes))
(exclude_from_sim no) (in_bom yes) (on_board yes)
(property "Reference" "L" (at 1.27 0 90) (effects (font (size 1.27 1.27))))
(property "Value" "L" (at -1.27 0 90) (effects (font (size 1.27 1.27))))
(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
(symbol "L_0_1" (arc (start 0 2.54) (mid 0.6323 1.905) (end 0 1.27) (stroke (width 0.254) (type default)) (fill (type none))) (arc (start 0 1.27) (mid 0.6323 0.635) (end 0 0) (stroke (width 0.254) (type default)) (fill (type none))) (arc (start 0 0) (mid 0.6323 -0.635) (end 0 -1.27) (stroke (width 0.254) (type default)) (fill (type none))) (arc (start 0 -1.27) (mid 0.6323 -1.905) (end 0 -2.54) (stroke (width 0.254) (type default)) (fill (type none))))
(symbol "L_1_1" (pin passive line (at 0 3.81 270) (length 1.27) (name "1" %s) (number "1" %s)) (pin passive line (at 0 -3.81 90) (length 1.27) (name "2" %s) (number "2" %s)))
)''' % (F, F, F, F),
}


def block_span(t, start):
    depth, j = 0, start
    while True:
        c = t[j]
        depth += (c == '(') - (c == ')')
        if c == '"':
            j = t.index('"', j + 1)
        j += 1
        if depth == 0:
            return j


p = os.path.join(LIB, 'zx66core.kicad_sym')
t = open(p, encoding='utf-8').read()
for name, sym in SYMS.items():
    key = '(symbol "%s"\n' % name
    if key in t or '(symbol "%s" ' % name in t:
        s0 = t.index(key) if key in t else t.index('(symbol "%s" ' % name)
        t = t[:s0] + sym + t[block_span(t, s0):]
    else:
        i = t.rstrip().rindex(')')
        t = t[:i].rstrip('\n') + '\n' + sym + '\n)\n'
open(p, 'w', encoding='utf-8').write(t)
for lib, fp in (('Package_TO_SOT_SMD', 'SOT-563'), ('Inductor_SMD', 'L_1008_2520Metric')):
    shutil.copy(os.path.join(FPDIR, lib + '.pretty', fp + '.kicad_mod'), os.path.join(LIB, 'zx66core.pretty', fp + '.kicad_mod'))
print('TPS61023 + L symbols, SOT-563 + L_1008_2520Metric footprints ->', LIB)
