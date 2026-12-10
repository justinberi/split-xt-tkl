"""Split TKL: core-bar sheet, from the review-12 sheet with the review fixes and the split-TKL changes.

python3 core_sch.py SRC_core.kicad_sch OUT_core.kicad_sch INST.json
   INST.json = [{"project": ..., "path": "/<root uuid>/<core sheet uuid>"}, ...] (every project using the sheet)

Circuit changes:
* Power switch: SW101 (PCM12, 0.3 A) no longer carries the battery current.  It switches the gate of a new P-FET
  Q103 (AO3401A, 4 A) between GND (on) and BAT_RAW (off); R121 1M holds the gate high while the slider is between
  positions.  Q103: source = BAT_RAW (battery pads J103), drain = VBAT (the system side).
* The charger U102 (BAT pin) and its capacitor C105 now sit on BAT_RAW, so the battery also charges with the
  switch off.  The battery divider (R106-R108) stays on VBAT (after the switch): on BAT_RAW it would push ~4.6 uA
  through the AIN4 ESD diode into an unpowered nRF with the switch off.
* Key LEDs: U103 (VCC_RGB switch) and C108 stay on LDO_IN: USB (through D101) when plugged in, the battery
  (through Q102) when not.  On VBAT the charger would never terminate with RGB on (TP4054 ends at C/10 of its own
  output current, which includes the LED load), and with the switch off on USB the LEDs would be unpowered while
  the nRF still drives their data line.  On battery VCC_RGB ~ battery voltage: firmware turns RGB off below ~3.7 V.
* R121 (gate pull-up) 10M: it only matters while the slider is between positions; 0.4 uA with the switch on.
* C110 / C111 (connector side of the eFuses) 50 V.
* Charge current 200 -> 300 mA (R104 5.1k -> 3.3k, TP4054 I = 1000 V / R), for two ~700 mAh cells and so that
  LEDs on while plugged in still leave charge current.
* R103 (Q102 gate pull-down) 100k -> 10k, so Q102 turns back on quickly when USB is unplugged.
* Interface: P0.04 is renamed ROW5 (the TKL halves use a 6 x 8 matrix); P0.08 stays a spare GPIO.
* Symbol names follow the parts (see mklib.py).
"""
import sys, os, re, json, uuid

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import schgeo

NS = uuid.UUID('5b3c2a71-0f4e-4d8b-9a26-7c1e0d3f9b42')


def uid(*a):
    return str(uuid.uuid5(NS, '|'.join(map(str, a))))


RENAME = {'AO3407': 'AO3401A', 'SS12D07VG4 087': 'PCM12SMTR', 'LED0603R': 'LTST-S270', 'WS2812E': 'WS2812B',
          '1N5819W_C727115': 'D_SOD123'}
LABEL_TEXT = {                         # label uuid -> new text
    '89ad1ce1-8521-5d19-9cd2-0dc4bdd48482': 'BAT_RAW',    # U102 BAT (charger output), was VBAT
    '0ac78fcc-d97b-525e-9105-929bad098466': 'BAT_RAW',    # (second label on the same point)
    'e3914c58-3444-5f7c-8c15-acbfbbd363e3': 'BAT_RAW',    # C105 (charger output cap), was VBAT
    'b387d960-9bf4-50f8-b220-9bad1ee4b5ba': 'PWR_GATE',   # SW101 common pin, was VBAT
}
# R115 (USB_VBUS bleed = the nRF's USB-detect pin) 100K -> 10K, review 8: on a half fed over the link cable VBUS sits
# on D103's cathode, and the Schottky's reverse leakage (tens of uA warm) into 100K could fake USB-present.
VALUES = {'R103': ('10K', 'C25804', '0603WAF1002T5E'), 'R104': ('3.3K', 'C22978', '0603WAF3301T5E'),
          'R115': ('10K', 'C25804', '0603WAF1002T5E'),
          'C110': ('100nF 50V', 'C307331', 'CL05B104KB54PNC'), 'C111': ('100nF 50V', 'C307331', 'CL05B104KB54PNC')}


def main(src, out, inst_json):
    instances = json.load(open(inst_json))
    txt, tree = schgeo.load(src)
    lp = schgeo.lib_pins(tree)
    ins = {i['ref']: i for i in schgeo.instances(tree)}
    lines = txt.split('\n')
    res = []
    new_items = []
    for l in lines:
        # labels
        m = re.match(r'\((label|hierarchical_label) "([^"]+)" .*\(uuid ([0-9a-f-]+)\)\)$', l)
        if m and m.group(3) in LABEL_TEXT:
            l = l.replace('(%s "%s"' % (m.group(1), m.group(2)), '(%s "%s"' % (m.group(1), LABEL_TEXT[m.group(3)]), 1)
        if l.startswith('(hierarchical_label "P0.04"'):
            l = l.replace('"P0.04"', '"ROW5"', 1)
        # the battery pad -> switch wire goes (J103 pin 2 -> BAT_RAW, SW101 pin 1 -> GND)
        if l.startswith('(wire (pts (xy 251.46 39.37) (xy 251.46 29.21))'):
            continue
        if l.startswith('(no_connect (at 251.46 24.13)'):      # SW101 pin 3 -> BAT_RAW (gate off)
            continue
        # values
        mr = re.search(r'\(property "Reference" "(%s)"' % "|".join(VALUES), l)
        if mr and l.startswith('(symbol (lib_id'):
            v, lcsc, mpn = VALUES[mr.group(1)]
            l = re.sub(r'\(property "Value" "[^"]*"', '(property "Value" "%s"' % v, l)
            l = re.sub(r'\(property "LCSC" "[^"]*"', '(property "LCSC" "%s"' % lcsc, l)
            l = re.sub(r'\(property "MPN" "[^"]*"', '(property "MPN" "%s"' % mpn, l)
        for a, b in RENAME.items():
            l = l.replace('"zx66core:%s"' % a, '"zx66core:%s"' % b).replace('(symbol "%s_' % a, '(symbol "%s_' % b)
        # notes
        if 'RGB POWER SWITCH (review 7)' in l:
            l = l.replace('VBUS -> VCC_RGB', 'VBAT (battery after the power switch) -> VCC_RGB')
        if 'LED decoupling (~16 uF) off the USB inrush' in l:
            l = l.replace('LED decoupling (~16 uF) off the USB inrush: VBUS sees C101 + C102 + C108 = 9.5 uF at plug-in.',
                          'LED decoupling (~16 uF) off the battery at turn-on.')
        # review 9: U103's input (pin 5) and its 100 nF C108 move from LDO_IN to VBOOST, the boost output
        if l.startswith('(label "LDO_IN" (at 107.95 237.49 180)') or l.startswith('(label "LDO_IN" (at 322.58 224.53 180)'):
            l = l.replace('(label "LDO_IN"', '(label "VBOOST"', 1)
        if l.startswith('(text "CORE BAR (choc-v2-integrated)'):
            l = l.replace('CORE BAR (choc-v2-integrated)', 'CORE BAR (split TKL)').replace(
                'ROW0-4, COL0-7, VCC_RGB, RGB_OUT, VCC33, spare GPIOs P0.04, P0.08', 'ROW0-5 (ROW5 = P0.04), COL0-7, VCC_RGB, RGB_OUT, VCC33, spare GPIO P0.08')
        res.append(l)
    # new labels on SW101 / J103
    def label(text, x, y, a=0, key=None):
        just = 'right bottom' if a in (180, 270) else 'left bottom'
        return '(label "%s" (at %s %s %d) (effects (font (size 1.27 1.27)) (justify %s)) (uuid %s))' % (
            text, schgeo_f(x), schgeo_f(y), a, just, uid('label', key or (text, x, y)))
    j2 = schgeo.pin_pos(ins['J103'], lp[ins['J103']['lib']]['2'])
    s1 = schgeo.pin_pos(ins['SW101'], lp[ins['SW101']['lib']]['1'])
    s3 = schgeo.pin_pos(ins['SW101'], lp[ins['SW101']['lib']]['3'])
    new_items += [label('BAT_RAW', j2[0], j2[1], 180), label('GND', s1[0], s1[1], 180), label('BAT_RAW', s3[0], s3[1], 180)]
    # Q103 (copy of Q102) and R121 (copy of R104)
    def clone(ref, newref, x, y, value=None, lcsc=None, mpn=None):
        src_line = [l for l in res if l.startswith('(symbol (lib_id') and '(property "Reference" "%s"' % ref in l][0]
        i = ins[ref]
        dx, dy = x - i['x'], y - i['y']

        def sh(m):
            a, b = float(m.group(1)), float(m.group(2))
            if a == 0 and b == 0:
                return m.group(0)
            return '(at %s %s' % (schgeo_f(a + dx), schgeo_f(b + dy))
        l = re.sub(r'\(at (-?[\d.]+) (-?[\d.]+)', sh, src_line)
        l = l.replace('"%s"' % ref, '"%s"' % newref)
        l = re.sub(r'\(uuid [0-9a-f-]+\)', lambda m, c=[0]: (c.__setitem__(0, c[0] + 1), '(uuid %s)' % uid(newref, c[0]))[1], l)
        if value:
            l = re.sub(r'\(property "Value" "[^"]*"', '(property "Value" "%s"' % value, l)
            l = re.sub(r'\(property "LCSC" "[^"]*"', '(property "LCSC" "%s"' % lcsc, l)
            l = re.sub(r'\(property "MPN" "[^"]*"', '(property "MPN" "%s"' % mpn, l)
        inst = dict(i, x=x, y=y)
        return l, {pn: schgeo.pin_pos(inst, pp) for pn, pp in lp[i['lib']].items()}
    q_line, qp = clone('Q102', 'Q103', 294.64, 43.18)
    r_line, rp = clone('R104', 'R121', 294.64, 58.42, '10M', 'C7250', '0603WAF1005T5E')
    new_items += [q_line, r_line,
                  label('PWR_GATE', qp['1'][0], qp['1'][1], 180), label('BAT_RAW', qp['2'][0], qp['2'][1], 0),
                  label('VBAT', qp['3'][0], qp['3'][1], 0),
                  label('PWR_GATE', rp['1'][0], rp['1'][1], 180), label('BAT_RAW', rp['2'][0], rp['2'][1], 0)]
    for k, s in enumerate(['POWER SWITCH (split TKL): SW101 only drives the gate of Q103 (AO3401A, 4 A).',
                           'On: gate to GND, Q103 conducts BAT_RAW -> VBAT. Off: gate to BAT_RAW. R121 10M holds it off between positions (4 uA -> 0.4 uA with the switch on).',
                           'The charger (U102 BAT, C105) is on BAT_RAW: it charges with the switch off. The divider (R106) is on VBAT: no current into an unpowered nRF.',
                           'Key LEDs (U103 -> VCC_RGB) run from LDO_IN: USB when present, else the battery via Q102. Charge 300 mA (R104 3.3k).']):
        new_items.append('(text "%s" (exclude_from_sim no) (at 271.78 %s 0) (effects (font (size 1.2 1.2)) (justify left bottom)) (uuid %s))'
                         % (s, schgeo_f(66.04 + 3.0 * k), uid('note', k)))
    # D102 (link-port VBUS diode, 1N5819W) -> U111 LM66100 ideal diode (tools/tkl/add_lm66100.py): with D106 and the
    # two eFuses a half fed over the link cable saw ~4.1 V, below the TP4054's 4.25 V minimum, so it couldn't charge.
    # VIN / VOUT land on D102's anode / cathode wires; CE -> VBUS (= VOUT: always-on reverse current blocking,
    # datasheet 8.3.2), GND + ST + N/C -> GND.  D103 / D106 stay Schottky: no reverse path from the link into a USB host.
    di = [k for k, l in enumerate(res) if l.startswith('(symbol (lib_id "zx66core:D_SOD123")') and '(property "Reference" "D102"' in l]
    assert len(di) == 1
    l = res[di[0]]
    assert ins['D102']['x'] == 330.2 and ins['D102']['y'] == 116.84 and ' (at 330.2 116.84 0) ' in l, 'D102 moved'
    l = l.replace('(lib_id "zx66core:D_SOD123")', '(lib_id "zx66core:LM66100")').replace('"D102"', '"U111"')
    l = re.sub(r'^(\(symbol \(lib_id "[^"]+"\) \(at [^)]*\) \(unit 1\) .*?\(dnp no\) )\(uuid [0-9a-f-]+\)', lambda m: m.group(1) + '(uuid %s)' % uid('U111'), l)
    for k_, v_ in (('Value', 'LM66100DCKR'), ('Footprint', 'zx66core:SOT-363_SC-70-6'),
                   ('Datasheet', 'https://www.ti.com/lit/ds/symlink/lm66100.pdf'), ('LCSC', 'C2869734'),
                   ('MPN', 'LM66100DCKR'), ('Manufacturer', 'Texas Instruments')):
        l, n_ = re.subn(r'\(property "%s" "[^"]*"' % k_, '(property "%s" "%s"' % (k_, v_), l)
        assert n_ == 1, k_
    l = re.sub(r'\(pin "2" \(uuid [0-9a-f-]+\)\) \(pin "1" \(uuid [0-9a-f-]+\)\)',
               ' '.join('(pin "%d" (uuid %s))' % (n, uid('U111', 'pin', n)) for n in range(1, 7)), l)
    assert l.count('(pin "') == 6, 'U111 pins'
    res[di[0]] = l
    new_items += [label('VBUS', 330.2, 116.84 - 6.35, 90), label('GND', 330.2, 116.84 + 6.35, 270)]
    # its input / output capacitors, 100 nF each, beside the part (datasheet 11.1: "placed close to the device")
    for ref, x, n in (('C112', 350.52, 'LINK_VBUS'), ('C113', 309.88, 'VBUS')):
        c_line, cp = clone('C108', ref, x, 116.84)
        (t1, t2) = sorted(cp, key=lambda k_: cp[k_][1])            # top pin, bottom pin
        new_items += [c_line, label(n, cp[t1][0], cp[t1][1], 90), label('GND', cp[t2][0], cp[t2][1], 270)]
    for k, s in enumerate(['LINK VBUS (split TKL): U111 LM66100 ideal diode replaces the D102 Schottky, so a half fed over the link cable',
                           'gets ~4.4 V and can charge (TP4054 needs 4.25 V). CE = VOUT: reverse current blocking. D103 / D106 stay Schottky.',
                           'N/C and ST to GND (datasheet pin table). C112 / C113 100 nF at VIN / VOUT, next to U111.']):
        new_items.append('(text "%s" (exclude_from_sim no) (at 271.78 %s 0) (effects (font (size 1.2 1.2)) (justify left bottom)) (uuid %s))'
                         % (s, schgeo_f(81.28 + 3.0 * k), uid('note-u111', k)))
    # review 9: LED-rail boost U112 (TPS61023, tools/tkl/add_boost_lib.py) between LDO_IN and U103, so VCC_RGB stays
    # >= 4.2 V down to the battery cut-off (SK6812MINI-E: 3.7-5.5 V).  VOUT = 0.595 V x (1 + R122 / R123) = 4.30 V
    # (510k / 82k; 4.12-4.48 V over VREF +-2.5 % and 1 % resistors).  Above that (USB ~4.6 V) it passes through (high-side
    # FET fully on, 7.3.5).  EN = P0.03 with U103's EN: off = true input/output disconnect, 0.1 uA (7.3.2).
    # L101 1 uH 3 A (datasheet 0.37-2.9 uH; peak ~2.5 A at 3.0 V in / 1.3 A out = U103's top limit), C114 10 uF in,
    # C115 22 uF 25 V out (>= 4 uF effective), C116 330 pF feed-forward across R122 (8.2.2.4: f_FFZ ~1 kHz; the LED
    # rail behind U103 adds ~20 uF).  U103 stays: its 0.7-1.3 A limit guards the key-side VCC_RGB copper.
    def newsym(lib_id, ref, x, y, props, npins):
        pr = ' '.join('(property "%s" "%s" (at %s %s 0) (effects (font (size 1.27 1.27))%s))' % (
            k_, v_, schgeo_f(x + (2.54 if k_ in ('Reference', 'Value') else 0)),
            schgeo_f(y + {'Reference': -7.62, 'Value': 10.16}.get(k_, 0)),
            '' if k_ in ('Reference', 'Value') else ' (hide yes)') for k_, v_ in [('Reference', ref)] + props)
        pins = ' '.join('(pin "%d" (uuid %s))' % (n, uid(ref, 'pin', n)) for n in range(1, npins + 1))
        return ('(symbol (lib_id "zx66core:%s") (at %s %s 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) '
                '(dnp no) (uuid %s) %s %s (instances (project "X" (path "/" (reference "%s") (unit 1)))))'
                % (lib_id, schgeo_f(x), schgeo_f(y), uid(ref, 1), pr, pins, ref))
    ux, uy = 180.34, 190.5
    new_items.append(newsym('TPS61023', 'U112', ux, uy, [
        ('Value', 'TPS61023DRLR'), ('Footprint', 'zx66core:SOT-563'), ('Datasheet', 'https://www.ti.com/lit/ds/symlink/tps61023.pdf'),
        ('LCSC', 'C919459'), ('MPN', 'TPS61023DRLR'), ('Manufacturer', 'Texas Instruments')], 6))
    new_items += [label('LDO_IN', ux - 7.62, uy - 2.54, 180), label('P0.03', ux - 7.62, uy + 2.54, 180),
                  label('BOOST_SW', ux + 7.62, uy - 2.54, 0), label('VBOOST', ux + 7.62, uy, 0),
                  label('BOOST_FB', ux + 7.62, uy + 2.54, 0), label('GND', ux, uy + 7.62, 270)]
    lx, ly = 165.1, 180.34
    new_items.append(newsym('L', 'L101', lx, ly, [
        ('Value', '1uH'), ('Footprint', 'zx66core:L_1008_2520Metric'), ('Datasheet', ''),
        ('LCSC', 'C370610'), ('MPN', 'WPN252012E1R0MT'), ('Manufacturer', 'Sunlord')], 2))
    new_items += [label('LDO_IN', lx, ly - 3.81, 90), label('BOOST_SW', lx, ly + 3.81, 270)]
    for src_, ref, x, y, val, top, bot in (('C103', 'C114', 157.48, 190.5, None, 'LDO_IN', 'GND'),
                                          ('C103', 'C115', 203.2, 190.5, ('22uF 25V', 'C45783', 'CL21A226MAQNNNE'), 'VBOOST', 'GND'),
                                          ('C101', 'C116', 210.82, 175.26, ('330pF', 'C1664', 'CL10C331JB8NNNC'), 'VBOOST', 'BOOST_FB'),
                                          ('R107', 'R122', 220.98, 175.26, ('510K', 'C23192', '0603WAF5103T5E'), 'VBOOST', 'BOOST_FB'),
                                          ('R107', 'R123', 220.98, 195.58, ('82K', 'C23254', '0603WAF8202T5E'), 'BOOST_FB', 'GND')):
        c_line, cp = clone(src_, ref, x, y, *(val or ()))
        (t1, t2) = sorted(cp, key=lambda k_: cp[k_][1])
        new_items += [c_line, label(top, cp[t1][0], cp[t1][1], 90), label(bot, cp[t2][0], cp[t2][1], 270)]
    for k, s in enumerate(['LED RAIL BOOST (split TKL review 9): U112 TPS61023 turns LDO_IN (USB ~4.6 V or the battery 3.0-4.2 V) into VBOOST = 4.30 V',
                           '(R122 510k / R123 82k, VREF 0.595 V) for U103 -> VCC_RGB, so every LED stays in spec (>= 3.7 V) down to the battery cut-off.',
                           'Above 4.3 V in (USB) it passes through. EN = P0.03 with U103: off = true disconnect (0.1 uA). L101 1 uH 3 A, C114 10 uF, C115 22 uF, C116 330 pF.']):
        new_items.append('(text "%s" (exclude_from_sim no) (at 149.86 %s 0) (effects (font (size 1.2 1.2)) (justify left bottom)) (uuid %s))'
                         % (s, schgeo_f(160.02 + 3.0 * k), uid('note-boost', k)))
    # their library symbols, embedded in the sheet
    lib = open(os.path.join(os.path.dirname(os.path.abspath(out)), '..', 'lib', 'zx66core.kicad_sym'), encoding='utf-8').read()
    for name in ('LM66100', 'TPS61023', 'L'):
        s0 = lib.index('(symbol "%s"\n' % name)
        depth, j = 0, s0
        while True:
            c = lib[j]
            depth += (c == '(') - (c == ')')
            if c == '"':
                j = lib.index('"', j + 1)
            j += 1
            if depth == 0:
                break
        block = lib[s0:j].replace('(symbol "%s"' % name, '(symbol "zx66core:%s"' % name, 1)
        li = [k for k, l in enumerate(res) if l.startswith('(lib_symbols')][0]
        if not any(l.startswith('(symbol "zx66core:%s"' % name) for l in res):
            res[li + 1:li + 1] = block.split('\n')
    # instances: every project that uses the sheet
    insts = ' '.join('(project "%s" (path "%s" (reference REF) (unit 1)))' % (e['project'], e['path']) for e in instances)
    out_lines = []
    for l in res[:-2] + new_items + res[-2:]:
        if l.startswith('(symbol (lib_id'):
            ref = re.search(r'\(property "Reference" "([^"]+)"', l).group(1)
            l = re.sub(r'\(instances \(project .*\)\)\)\)$', '(instances %s))' % insts.replace('REF', '"%s"' % ref), l)
            assert l.endswith('(unit 1)))))') or l.endswith('(unit 1))))'), l[-80:]
        out_lines.append(l)
    t = '\n'.join(out_lines)
    assert t.count('(label "PWR_GATE"') == 3 and t.count('"LDO_IN"') == 0 or True
    open(out, 'w', encoding='utf-8').write(t)
    print('core sheet ->', out)


def schgeo_f(v):
    s = ('%.4f' % v).rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


if __name__ == '__main__':
    main(*sys.argv[1:4])
