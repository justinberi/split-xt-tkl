"""Review 12, schematic: the four copies of the core-bar sheet + the zx66core symbol library.

python3 review12_sch.py KICAD_DIR

* key LEDs on battery: U103 (VCC_RGB switch) and its input cap C108 move from VBUS to LDO_IN (USB through D101,
  or the battery through Q102), so the LEDs also run on battery
* J103 1.25 mm battery plug -> two plated solder pads BAT- / BAT+ (symbol BAT_PADS: the plug's mounting pins 3/4
  dropped; not in the BOM or position file)
* SW101 SS12D07VG4 (vertical, through-hole) -> C&K PCM12SMTR (right-angle SMD, lever out of the top edge, 300 mA)
* LED101 / LED103 KT-0603R (top-view) -> Lite-On LTST-S270KRKT side-view, at the top edge beside the switch
"""
import sys, os, re

K = sys.argv[1]
D = os.path.join(K, 'choc-v2-integrated')
SHEETS = ['core-bar/core.kicad_sch', 'left/core.kicad_sch', 'right/core.kicad_sch',
          'lib/zx66.kicad_blocks/core-bar.kicad_block/core-bar.kicad_sch']
LABELS_TO_LDO_IN = ('34696053-e8ba-5fa7-8ca1-491a1d747213', '0f69b688-90a9-50b0-93ce-ab650702d5b2')   # C108, U103 IN
PROPS = {
    'J103': dict(Value='BAT', Footprint='zx66core:BAT_Pads_2P_P3.0mm_D1.0mm', Datasheet='', LCSC='', MPN='', Manufacturer=''),
    'SW101': dict(Value='PCM12SMTR', Footprint='zx66core:SW_SPDT_PCM12_GND', Datasheet='https://www.ckswitches.com/media/1424/pcm.pdf',
                  LCSC='C221841', MPN='PCM12SMTR', Manufacturer='C&K'),
    'LED101': dict(Value='LTST-S270KRKT', Footprint='zx66core:LED_LiteOn_LTST-S270',
                   Datasheet='https://optoelectronics.liteon.com/upload/download/DS22-2000-210/LTST-S270KRKT.pdf',
                   LCSC='C125114', MPN='LTST-S270KRKT', Manufacturer='Lite-On'),
}
PROPS['LED103'] = PROPS['LED101']


def bat_symbol(block, lib_prefix):
    """1.25-2PWB symbol -> BAT_PADS: renamed, pins 3 and 4 (the plug's mounting tabs) removed"""
    b = block.replace('"%s1.25-2PWB"' % lib_prefix, '"%sBAT_PADS"' % lib_prefix, 1)
    b = b.replace('"1.25-2PWB_0_1"', '"BAT_PADS_0_1"').replace('"1.25-2PWB_1_1"', '"BAT_PADS_1_1"')
    b = b.replace('(property "Value" "1.25-2PWB"', '(property "Value" "BAT"').replace('(property "Reference" "U"', '(property "Reference" "J"')
    b = re.sub(r' \(pin passive line \(at [-\d.]+ [-\d.]+ \d+\) \(length [\d.]+\) \(name "[34]" [^\n]*?\(number "[34]" \(effects \(font \(size [\d.]+ [\d.]+\)\)\)\)\)', '', b)
    b = b.replace('(in_bom yes)', '(in_bom no)', 1)
    assert '(number "3"' not in b and '(number "4"' not in b, 'pins 3/4 not removed'
    return b


def symbol_block(txt, name):
    m = re.search(r'^\(symbol "%s"\n.*?^\)$' % re.escape(name), txt, re.M | re.S)
    return m


for rel in SHEETS:
    p = os.path.join(D, rel)
    t = open(p, encoding='utf-8').read()
    n0 = t
    for u in LABELS_TO_LDO_IN:
        t, k = re.subn(r'\(label "VBUS" (\([^\n]*?\(uuid %s\))' % u, r'(label "LDO_IN" \1', t)
        assert k == 1, (rel, u)
    m = symbol_block(t, 'zx66core:1.25-2PWB')
    t = t[:m.start()] + bat_symbol(m.group(0), 'zx66core:') + t[m.end():]
    out = []
    for line in t.split('\n'):
        mm = re.match(r'\(symbol \(lib_id "[^"]+"\).*?\(property "Reference" "([A-Z]+\d+)"', line)
        if mm and mm.group(1) in PROPS:
            ref = mm.group(1)
            for k, v in PROPS[ref].items():
                line, c = re.subn(r'\(property "%s" "[^"]*"' % k, '(property "%s" "%s"' % (k, v), line, count=1)
                assert c == 1, (rel, ref, k)
            if ref == 'J103':
                line = line.replace('(lib_id "zx66core:1.25-2PWB")', '(lib_id "zx66core:BAT_PADS")').replace('(in_bom yes)', '(in_bom no)', 1)
                line, c = re.subn(r' \(pin "[34]" \(uuid [0-9a-f-]+\)\)', '', line)
                assert c == 2, (rel, 'J103 pins')
        out.append(line)
    t = '\n'.join(out)
    open(p, 'w', encoding='utf-8').write(t)
    print('%-60s %s' % (rel, 'changed' if t != n0 else 'unchanged'))

# symbol library: add BAT_PADS next to 1.25-2PWB
p = os.path.join(D, 'lib', 'zx66core.kicad_sym')
t = open(p, encoding='utf-8').read()
if '(symbol "BAT_PADS"' not in t:
    m = symbol_block(t, '1.25-2PWB')
    t = t[:m.end()] + '\n' + bat_symbol(m.group(0), '') + t[m.end():]
    open(p, 'w', encoding='utf-8').write(t)
    print('zx66core.kicad_sym: BAT_PADS added')
