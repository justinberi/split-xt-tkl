"""Split TKL: add the LM66100 ideal diode (link-port VBUS diode, replaces D102) to the split-tkl library.

python3 add_lm66100.py KICAD_DIR KICAD_FOOTPRINT_DIR       (idempotent)
   KICAD_FOOTPRINT_DIR: KiCad's footprint library folder (holds Package_TO_SOT_SMD.pretty)

Symbol "zx66core:LM66100": VOUT (6) and VIN (1) sit where D_SOD123's cathode / anode pins sit (+-5.08, 0), so it drops
onto D102's wires.  Stacked pins (TI LM66100 datasheet SLVSEZ8A, pin table and 8.3.2):
  top    (0, 6.35):  CE (3)             -> label VBUS: CE = VOUT is the "always-on reverse current blocking" connection
  bottom (0, -6.35): GND (2) + ST (5) + N/C (4) -> GND ("ST: connect to GND if not required"; "N/C: not internally
                     connected, can be tied to GND or left floating")
Footprint "zx66core:SOT-363_SC-70-6": KiCad's Package_TO_SOT_SMD footprint (DCK package, 0.65 mm pitch).
"""
import sys, os, re, shutil

K, FPDIR = sys.argv[1], sys.argv[2]
LIB = os.path.join(K, 'split-tkl', 'lib')
SYM = '''(symbol "LM66100"
(pin_names (offset 0.508))
(exclude_from_sim no) (in_bom yes) (on_board yes)
(property "Reference" "U" (at 3.81 3.81 0) (effects (font (size 1.27 1.27)) (justify left)))
(property "Value" "LM66100DCKR" (at 3.81 -3.81 0) (effects (font (size 1.27 1.27)) (justify left)))
(property "Footprint" "zx66core:SOT-363_SC-70-6" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
(property "Datasheet" "https://www.ti.com/lit/ds/symlink/lm66100.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
(property "Description" "Ideal diode, 1.5 A, 1.5-5.5 V, 79 mOhm, SC-70-6" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
(symbol "LM66100_0_1" (rectangle (start -2.54 3.81) (end 2.54 -3.81) (stroke (width 0.254) (type default)) (fill (type background))) (polyline (pts (xy 1.016 0.762) (xy 1.016 -0.762) (xy -0.508 0) (xy 1.016 0.762)) (stroke (width 0.1524) (type default)) (fill (type outline))) (polyline (pts (xy -0.508 0.762) (xy -0.508 -0.762)) (stroke (width 0.1524) (type default)) (fill (type none))))
(symbol "LM66100_1_1" (pin passive line (at -5.08 0 0) (length 2.54) (name "VOUT" (effects (font (size 1.016 1.016)))) (number "6" (effects (font (size 1.016 1.016))))) (pin passive line (at 5.08 0 180) (length 2.54) (name "VIN" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016))))) (pin passive line (at 0 6.35 270) (length 2.54) (name "~{CE}" (effects (font (size 1.016 1.016)))) (number "3" (effects (font (size 1.016 1.016))))) (pin passive line (at 0 -6.35 90) (length 2.54) (hide yes) (name "NC" (effects (font (size 1.016 1.016)))) (number "4" (effects (font (size 1.016 1.016))))) (pin passive line (at 0 -6.35 90) (length 2.54) (name "GND" (effects (font (size 1.016 1.016)))) (number "2" (effects (font (size 1.016 1.016))))) (pin passive line (at 0 -6.35 90) (length 2.54) (hide yes) (name "~{ST}" (effects (font (size 1.016 1.016)))) (number "5" (effects (font (size 1.016 1.016))))))
)'''

p = os.path.join(LIB, 'zx66core.kicad_sym')
t = open(p, encoding='utf-8').read()
if '(symbol "LM66100"' in t:                      # replace the old block (the first ECO tied N/C to VBUS)
    s0 = t.index('(symbol "LM66100"')
    depth, j = 0, s0
    while True:
        c = t[j]
        depth += (c == '(') - (c == ')')
        if c == '"':
            j = t.index('"', j + 1)
        j += 1
        if depth == 0:
            break
    t = t[:s0] + SYM + t[j:]
else:
    i = t.rstrip().rindex(')')
    t = t[:i].rstrip('\n') + '\n' + SYM + '\n)\n'
open(p, 'w', encoding='utf-8').write(t)
src = os.path.join(FPDIR, 'Package_TO_SOT_SMD.pretty', 'SOT-363_SC-70-6.kicad_mod')
dst = os.path.join(LIB, 'zx66core.pretty', 'SOT-363_SC-70-6.kicad_mod')
shutil.copy(src, dst)
print('LM66100 symbol + SOT-363_SC-70-6 footprint ->', LIB)
