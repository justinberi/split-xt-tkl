"""Split TKL review 23: the core sheet's LED102 (WS2812B-B-V6 level shifter) becomes U113 SN74LV1T34DBVR.

python3 eco_led102_sch.py CORE.kicad_sch [LIB.kicad_sym]

The new symbol zx66core:SN74LV1T34 puts VCC, Y, GND and A where the WS2812B had VDD, DOUT, VSS and DIN (and NC,
pin 1, off to the top as a no-connect pin), so every wire stays and the symbol keeps LED102's uuid (the boards'
footprint U113 keeps its link: tools/tkl/eco_led102_buffer.py).  The two notes that named LED102 are updated.  The
net label LED102_DOUT stays (renaming it would rename the boards' net).  Run on each of the four identical core
sheets; with LIB, the symbol is also added to the project library.  Idempotent.
"""
import re
import sys
import uuid

SCH = sys.argv[1]
SYM = '''(symbol "{name}" (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes) (property "Reference" "U" (at 0 5.08 0) (effects (font (size 1.27 1.27)))) (property "Value" "SN74LV1T34" (at 0 -7.62 0) (effects (font (size 1.27 1.27)))) (property "Footprint" "zx66core:SOT-23-5" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))) (property "Datasheet" "https://www.ti.com/lit/ds/symlink/sn74lv1t34.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))) (property "Description" "Single-supply translating buffer, 1.6-5.5 V, input VIH ~2.0 V at 5 V, 5.5 V tolerant input" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))) (symbol "SN74LV1T34_0_1" (rectangle (start -10.16 -5.08) (end 10.16 2.54) (stroke (width 0.1524) (type default)) (fill (type none)))) (symbol "SN74LV1T34_1_1" (pin no_connect line (at 0 5.08 270) (length 2.54) (name "NC" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016))))) (pin input line (at 12.7 0 180) (length 2.54) (name "A" (effects (font (size 1.016 1.016)))) (number "2" (effects (font (size 1.016 1.016))))) (pin passive line (at 12.7 -2.54 180) (length 2.54) (name "GND" (effects (font (size 1.016 1.016)))) (number "3" (effects (font (size 1.016 1.016))))) (pin output line (at -12.7 -2.54 0) (length 2.54) (name "Y" (effects (font (size 1.016 1.016)))) (number "4" (effects (font (size 1.016 1.016))))) (pin passive line (at -12.7 0 0) (length 2.54) (name "VCC" (effects (font (size 1.016 1.016)))) (number "5" (effects (font (size 1.016 1.016)))))))'''
t = open(SCH).read()
if '"zx66core:SN74LV1T34"' in t:
    print(SCH, 'already done')
else:
    # 1. the symbol into the sheet's embedded library, right after the WS2812B one's start
    i = t.find('(symbol "zx66core:WS2812B"')
    assert i > 0
    t = t[:i] + SYM.format(name='zx66core:SN74LV1T34') + '\n' + t[i:]
    # 2. the instance
    m = re.search(r'\(symbol \(lib_id "zx66core:WS2812B"\)[^\n]*\n', t)
    line = m.group(0)
    assert '"Reference" "LED102"' in line and line.count('(reference "LED102")') == 4
    new = line.replace('(lib_id "zx66core:WS2812B")', '(lib_id "zx66core:SN74LV1T34")')
    new = new.replace('"Reference" "LED102"', '"Reference" "U113"').replace('(reference "LED102")', '(reference "U113")')
    for k, old, val in (('Value', 'WS2812B-B-V6', 'SN74LV1T34DBVR'), ('Footprint', 'zx66core:LED-SMD_4P-L5.0-W5.0-BL_TC5050RGB', 'zx66core:SOT-23-5'),
                        ('Datasheet', 'https://item.szlcsc.com/datasheet/WS2812E/150448.html', 'https://www.ti.com/lit/ds/symlink/sn74lv1t34.pdf'),
                        ('LCSC', 'C52941391', 'C100024'), ('MPN', 'WS2812B-B-V6', 'SN74LV1T34DBVR'), ('Manufacturer', 'Worldsemi', 'Texas Instruments')):
        a = '(property "%s" "%s"' % (k, old)
        assert new.count(a) == 1, (k, old)
        new = new.replace(a, '(property "%s" "%s"' % (k, val))
    p4 = re.search(r'\(pin "4" \(uuid [^)]*\)\)', new).group(0)
    new = new.replace(p4, p4 + ' (pin "5" (uuid %s))' % uuid.uuid5(uuid.NAMESPACE_URL, 'split-tkl/U113/pin5'))
    t = t.replace(line, new)
    # 3. the notes
    for a, c in (('RGB_OUT: LED102 (WS2812B-V6 on VCC_RGB, input threshold 0.55 x VDD: the nRF 3.3 V output is enough) re-drives the data at VCC_RGB level (via R116 330R) to the key LEDs.',
                  'RGB_OUT: U113 SN74LV1T34 (on VCC_RGB, input threshold ~2.0 V: the nRF 3.3 V output is enough; review 23, was the WS2812B LED102) re-drives the data at VCC_RGB level (via R116 330R) to the key LEDs.'),
                 ('(key-board LEDs via the VCC_RGB sheet pin, LED102)', '(key-board LEDs via the VCC_RGB sheet pin, U113)')):
        assert t.count(a) == 1, a[:40]
        t = t.replace(a, c)
    open(SCH, 'w').write(t)
    print(SCH, 'LED102 -> U113')
if len(sys.argv) > 2:
    L = open(sys.argv[2]).read()
    if '(symbol "SN74LV1T34"' not in L:
        i = L.find('(symbol "WS2812B"'); assert i > 0
        L = L[:i] + SYM.format(name='SN74LV1T34') + '\n' + L[i:]
        open(sys.argv[2], 'w').write(L); print(sys.argv[2], 'symbol added')
