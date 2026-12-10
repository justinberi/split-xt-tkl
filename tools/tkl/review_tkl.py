"""Electrical / layout review of the split-TKL boards (Hardware/kicad/split-tkl), from the netlists exported by
kicad-cli and the PCB files.   python3 review_tkl.py CLI KICAD_DIR

Netlist (both halves and both bars):
  * matrix: every switch pin 1 on COL0-7, its diode cathode on ROW0-5, pin 2 tied to the diode anode, each (row,
    column) used once; prints the matrix (README table)
  * module pins (review 26: ESP32-S3-MINI-1-N8, S3_PINS below): matrix, USB, EN / BOOT, battery and VBUS sense,
    RGB, link UART, UART0 test pads; strapping pins IO3 / IO45 / IO46 unconnected; EN RC, 3V3 caps, ADC filter;
    LED chain RGB_DIN -> U113 buffer -> R116 -> RGB_OUT -> every key LED
  * core bar circuit net by net, with the split-TKL power path: P-FET switch Q103 (SW101 drives its gate, R121
    pull-up), charger on BAT_RAW, divider + system on VBAT, LED rail boost U112 (TPS61023, LDO_IN -> VBOOST 4.3 V)
    feeding the LED switch U103, 300 mA charge (R104 3.3k)
Layout (halves and bars):
  * no copper (tracks, vias) under the module's antenna (Espressif: 15.4 x 5.05 mm at its top end)
  * sides: every core-bar part and key part on the back (single-sided assembly), the test pads on the top
  * boost cell: C115 / L101 / C114 close to U112, its switch node away from the module
  * battery pads J103 vertical; the halves' mounting holes where the case has them (board_facts.json)
"""
import sys, os, re, subprocess, tempfile, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import netcmp

CLI, K = sys.argv[1], sys.argv[2]
D = os.path.join(K, 'split-tkl')
issues = []


def check(cond, msg):
    if not cond:
        issues.append(msg)
    return cond


def net(path):
    out = tempfile.mktemp(suffix='.net')
    subprocess.run([CLI, 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', out, path], capture_output=True, check=True)
    n = netcmp.kicad_net(out)
    tree = netcmp.sexp_parse(open(out).read())
    comps = {}
    for node in tree:
        if isinstance(node, list) and node and node[0] == 'components':
            for c in node[1:]:
                ref = [x for x in c if isinstance(x, list) and x[0] == 'ref'][0][1]
                val = [x for x in c if isinstance(x, list) and x[0] == 'value'][0][1]
                for fl in [x for x in c if isinstance(x, list) and x[0] == 'fields']:
                    for fd in fl[1:]:
                        if isinstance(fd, list) and len(fd) >= 3 and fd[1] == ['name', 'Key']:
                            val = fd[2]
                comps[ref] = val
    os.remove(out)
    return n, {p: k for k, ps in n.items() for p in ps}, comps


def bare(nm):
    for p in ('/core/', '/keys/', '/'):
        if nm.startswith(p):
            return nm[len(p):]
    return nm


def uf(v):
    m = re.match(r'([\d.]+)\s*(u|n|p)F', v or '')
    return float(m.group(1)) * {'u': 1, 'n': 1e-3, 'p': 1e-6}[m.group(2)] if m else 0.0


def ohm(v):
    m = re.fullmatch(r'([\d.]+)\s*([kKM]?)', v or '')
    return float(m.group(1)) * {'': 1, 'k': 1e3, 'K': 1e3, 'M': 1e6}[m.group(2)] if m else 0.0


def low(r):
    m = re.fullmatch(r'[A-Z]+(\d+)', r)
    return m and int(m.group(1)) < 100


# review 26: U101 ESP32-S3-MINI-1 pad -> net (eco_s3_sch.py)
# matrix pins in the order of the bar's interface vias (review 26, eco_s3_pins.py)
S3_PINS = {'34': 'ROW0', '33': 'ROW1', '32': 'ROW2', '31': 'ROW3', '18': 'ROW4', '29': 'ROW5',
           '17': 'COL0', '30': 'COL1', '16': 'COL2', '19': 'COL3', '20': 'COL4', '21': 'COL5', '26': 'COL6', '28': 'COL7',
           '23': 'D-', '24': 'D+', '45': 'RESET', '4': 'BOOT', '5': 'BATTERY_PIN', '6': 'VBUS_SENSE', '8': 'POWER_PIN',
           '9': 'RGB_DIN', '10': 'LED_R', '11': 'LINK_TX', '12': 'LINK_RX', '27': 'P0.08', '39': 'U0TXD', '40': 'U0RXD'}
S3_GND = ['1', '2', '42', '43'] + [str(k) for k in range(46, 66)]
S3_STRAP = {'7': 'IO3', '41': 'IO45', '44': 'IO46'}
total = 0
matrices = {}
for proj, half in (('left', True), ('right', True), ('core-bar-left', False), ('core-bar-right', False)):
    side = proj
    n, pin2, comps = net(os.path.join(D, proj, proj + '.kicad_sch'))

    def nn(ref, pin):
        return bare(pin2.get((ref, pin), ''))

    if half:
        sws = sorted([r for r in comps if re.fullmatch(r'SW\d+', r) and low(r)], key=lambda r: int(r[2:]))
        pos = {}
        for sw in sws:
            k = sw[2:]
            col, row = nn(sw, '1'), nn('D' + k, '1')
            check(pin2.get((sw, '2')) == pin2.get(('D' + k, '2')), '%s %s: switch pin 2 not tied to the diode anode' % (side, sw))
            check(re.fullmatch(r'ROW[0-5]', row), '%s D%s cathode not on ROW0-5 (%s)' % (side, k, row))
            check(re.fullmatch(r'COL[0-7]', col), '%s %s pin 1 not on COL0-7 (%s)' % (side, sw, col))
            check((row, col) not in pos, '%s: matrix position %s used twice' % (side, (row, col)))
            pos[(row, col)] = comps[sw]
        total += len(sws)
        matrices[side] = pos
        leds = {r for r in comps if re.fullmatch(r'LED\d+', r) and low(r)}
        din = {nn(l, '4'): l for l in leds}
        cur, seen = 'RGB_OUT', []
        while cur in din and din[cur] not in seen:
            seen.append(din[cur]); cur = nn(din[cur], '2')
        check(len(seen) == len(leds) == len(sws), '%s: LED chain covers %d of %d key LEDs (%d keys)' % (side, len(seen), len(leds), len(sws)))
        for l in leds:
            check(nn(l, '1') == 'VCC_RGB' and nn(l, '3') == 'GND', '%s %s power pins wrong' % (side, l))
    # module pins (ESP32-S3-MINI-1-N8)
    check(comps.get('U101') == 'ESP32-S3-MINI-1-N8', '%s: U101 is %s' % (side, comps.get('U101')))
    for pin, b in S3_PINS.items():
        check(nn('U101', pin) == b, '%s U101 pad %s: %s (want %s)' % (side, pin, nn('U101', pin), b))
    for pin in S3_GND:
        check(nn('U101', pin) == 'GND', '%s U101 pad %s not on GND' % (side, pin))
    v33 = nn('U101', '3')
    check(v33 == nn('U110', '5') and v33 in ('VCC33', 'VDD_3V3'), '%s: U101 3V3 pad on %s, not the LDO output' % (side, v33))
    for pin, nm in S3_STRAP.items():
        check(nn('U101', pin).startswith('unconnected-'), '%s: strapping pin %s (pad %s) on %s' % (side, nm, pin, nn('U101', pin)))
    check({nn('R125', '1'), nn('R125', '2')} == {v33, 'RESET'} and comps.get('R125') == '10K', '%s: EN pull-up R125 10K' % side)
    check({nn('C117', '1'), nn('C117', '2')} == {'RESET', 'GND'} and uf(comps.get('C117')) == 1, '%s: EN delay C117 1 uF' % side)
    check({nn('SW102', '1'), nn('SW102', '2')} == {'RESET', 'GND'} and {nn('SW103', '1'), nn('SW103', '2')} == {'BOOT', 'GND'},
          '%s: RESET / BOOT buttons' % side)
    check({nn('C118', '1'), nn('C118', '2')} == {v33, 'GND'} and uf(comps.get('C118', '').split()[0]) >= 22
          and {nn('C119', '1'), nn('C119', '2')} == {v33, 'GND'} and comps.get('C119') == '100nF', '%s: 3V3 22 uF + 100 nF at the module' % side)
    check({nn('C120', '1'), nn('C120', '2')} == {'BATTERY_PIN', 'GND'}, '%s: ADC filter C120 on BATTERY_PIN' % side)
    # LED chain start: U113 SN74LV1T34 buffer (review 23)
    check(nn('U113', '2') == 'RGB_DIN' and nn('U113', '5') == 'VCC_RGB' and nn('U113', '3') == 'GND', '%s: U113 not driven by RGB_DIN / not on VCC_RGB' % side)
    check({nn('R116', '1'), nn('R116', '2')} == {nn('U113', '4'), 'RGB_OUT'}, '%s: U113 Y -> R116 -> RGB_OUT wrong' % side)
    # USB / link / protection
    check({nn('R126', '1'), nn('R126', '2')} == {'USB_VBUS', 'VBUS_SENSE'} and {nn('R127', '1'), nn('R127', '2')} == {'VBUS_SENSE', 'GND'},
          '%s: VBUS sense divider R126 / R127' % side)
    rt = ohm(comps.get('R127')) / (ohm(comps.get('R126')) + ohm(comps.get('R127')))
    check(5.5 * rt <= 3.6 and 4.75 * rt >= 0.75 * 3.3, '%s: VBUS sense %.2f V at 5.5 V, %.2f V at 4.75 V (want <= 3.6, >= VIH 2.48)' % (side, 5.5 * rt, 4.75 * rt))
    check(nn('J101', '2') == nn('J101', '11') == 'USB_VBUS_IN', '%s: J101 VBUS' % side)
    check(nn('J102', '2') == nn('J102', '11') == 'LINK_VBUS_IN', '%s: J102 VBUS' % side)
    check(nn('J102', '6') == nn('J102', '8') == 'LINK_DP' and nn('J102', '5') == nn('J102', '7') == 'LINK_DN', '%s: J102 data pins' % side)
    check(nn('J101', '6') == nn('J101', '8') == 'D+' == nn('U106', '1') == nn('U106', '6') == nn('U101', '24'), '%s: D+ path' % side)
    check(nn('J101', '5') == nn('J101', '7') == 'D-' == nn('U106', '3') == nn('U106', '4') == nn('U101', '23'), '%s: D- path' % side)
    for u in ('U105', 'U106'):
        check(comps.get(u) == 'USBLC6-2SC6' and nn(u, '2') == 'GND', '%s: %s USBLC6-2SC6, GND on pin 2' % (side, u))
    check(nn('D103', '2') == 'USB_VBUS' and nn('D103', '1') == 'VBUS', '%s: D103' % side)
    # link VBUS: U111 LM66100 ideal diode (was the D102 Schottky): VIN = LINK_VBUS, VOUT = CE = VBUS (reverse blocking), GND / ST
    check('D102' not in comps, '%s: D102 still present (replaced by U111)' % side)
    check(comps.get('U111') == 'LM66100DCKR' and nn('U111', '1') == 'LINK_VBUS' and nn('U111', '6') == nn('U111', '3') == 'VBUS'
          and nn('U111', '2') == nn('U111', '5') == nn('U111', '4') == 'GND', '%s: U111 ideal diode (VIN LINK_VBUS, VOUT = CE VBUS, GND / ST / N/C)' % side)
    for c_, v_ in (('C112', 'LINK_VBUS'), ('C113', 'VBUS')):
        check({nn(c_, '1'), nn(c_, '2')} == {v_, 'GND'} and comps.get(c_) == '100nF', '%s: %s 100 nF on U111 %s' % (side, c_, v_))
    check(nn('D105', '1') == 'USB_VBUS_IN' and nn('D104', '1') == 'LINK_VBUS_IN', '%s: TVS diodes' % side)
    for r, v in (('R111', 'LINK_CC1'), ('R112', 'LINK_CC2')):
        check(nn(r, '2') == v and nn(r, '1') == 'GND' and comps.get(r) == '5.1K', '%s: %s pull-down' % (side, r))
    check({nn('R113', '1'), nn('R113', '2')} == {'LINK_TX', 'LINK_DP'} and {nn('R114', '1'), nn('R114', '2')} == {'LINK_RX', 'LINK_DN'},
          '%s: UART series resistors' % side)
    ef = {'U107': ('USB_VBUS_IN', 'USB_VBUS', 'R117', '82K', 'R119', 'C110'), 'U108': ('LINK_VBUS_IN', 'LINK_VBUS', 'R118', '100K', 'R120', 'C111')}
    for u, (vin, vout, rl, rv, re_, cin) in ef.items():
        check(comps.get(u) == 'TPS25200DRVR' and nn(u, '6') == vin and nn(u, '1') == vout and nn(u, '5') == nn(u, '7') == 'GND', '%s: %s eFuse' % (side, u))
        check({nn(rl, '1'), nn(rl, '2')} == {nn(u, '2'), 'GND'} and comps.get(rl) == rv, '%s: %s ILIM' % (side, u))
        check({nn(re_, '1'), nn(re_, '2')} == {nn(u, '4'), vin} and comps.get(re_) == '300K', '%s: %s EN' % (side, u))
        check({nn(cin, '1'), nn(cin, '2')} == {vin, 'GND'} and '50V' in comps.get(cin, ''), '%s: %s input cap (50 V)' % (side, u))
    lowv = {'U101', 'U102', 'U103', 'U109', 'U110', 'Q102', 'Q103', 'LED103', 'U105', 'U106', 'U112', 'C114', 'C115'}
    for vin in ('USB_VBUS_IN', 'LINK_VBUS_IN'):
        on = {r for r, p in n.get('/core/' + vin, set())}
        check(not (on & lowv), '%s: low-voltage parts %s on %s' % (side, sorted(on & lowv), vin))
    check(nn('U109', '5') == nn('U109', '4') == 'USB_VBUS' and nn('U109', '1') == nn('D106', '2') and nn('D106', '1') == 'LINK_VBUS_IN', '%s: link source' % side)
    # power path (split TKL)
    check(nn('J103', '1') == 'GND' and nn('J103', '2') == 'BAT_RAW', '%s: J103 pad 1 GND, pad 2 BAT_RAW' % side)
    check(comps.get('Q103') == 'AO3401A' and nn('Q103', '1') == 'PWR_GATE' and nn('Q103', '2') == 'BAT_RAW' and nn('Q103', '3') == 'VBAT',
          '%s: Q103 battery switch (G PWR_GATE, S BAT_RAW, D VBAT)' % side)
    check(comps.get('SW101') == 'PCM12SMTR' and nn('SW101', '2') == 'PWR_GATE' and nn('SW101', '1') == 'GND' and nn('SW101', '3') == 'BAT_RAW',
          '%s: SW101 (1 GND = on, 2 gate, 3 BAT_RAW = off)' % side)
    check({nn('R121', '1'), nn('R121', '2')} == {'PWR_GATE', 'BAT_RAW'} and ohm(comps.get('R121')) >= 4.7e6, '%s: R121 gate pull-up >= 4.7M' % side)
    check(nn('U102', '3') == 'BAT_RAW' and {nn('C105', '1'), nn('C105', '2')} == {'BAT_RAW', 'GND'}, '%s: charger output on BAT_RAW' % side)
    check(comps.get('R104') == '3.3K' and {nn('R104', '1'), nn('R104', '2')} == {nn('U102', '5'), 'GND'}, '%s: PROG 3.3k (300 mA)' % side)
    check(nn('U103', '5') == 'VBOOST' and nn('U103', '1') == 'VCC_RGB' and nn('U103', '4') == nn('U101', '8'), '%s: U103 LED switch (IN on VBOOST)' % side)
    check({nn('C108', '1'), nn('C108', '2')} == {'VBOOST', 'GND'}, '%s: C108 at the U103 input' % side)
    # review 9: LED rail boost U112 TPS61023 (DRL: 1 FB, 2 EN, 3 VIN, 4 GND, 5 SW, 6 VOUT)
    check(comps.get('U112') == 'TPS61023DRLR' and nn('U112', '3') == 'LDO_IN' and nn('U112', '2') == nn('U101', '8')
          and nn('U112', '4') == 'GND' and nn('U112', '5') == 'BOOST_SW' and nn('U112', '6') == 'VBOOST' and nn('U112', '1') == 'BOOST_FB',
          '%s: U112 boost pins (VIN LDO_IN, EN = U103 EN, SW, VOUT VBOOST, FB)' % side)
    check({nn('L101', '1'), nn('L101', '2')} == {'LDO_IN', 'BOOST_SW'} and comps.get('L101') == '1uH', '%s: L101 1 uH LDO_IN -> SW' % side)
    check({nn('C114', '1'), nn('C114', '2')} == {'LDO_IN', 'GND'} and uf(comps.get('C114')) >= 10, '%s: C114 >= 10 uF boost input' % side)
    check({nn('C115', '1'), nn('C115', '2')} == {'VBOOST', 'GND'} and uf(comps.get('C115', '').split()[0]) >= 22 and '25V' in comps.get('C115', ''),
          '%s: C115 22 uF 25 V boost output (>= 4 uF effective at 4.3 V)' % side)
    check({nn('R122', '1'), nn('R122', '2')} == {'VBOOST', 'BOOST_FB'} and {nn('R123', '1'), nn('R123', '2')} == {'BOOST_FB', 'GND'}
          and {nn('C116', '1'), nn('C116', '2')} == {'VBOOST', 'BOOST_FB'}, '%s: boost divider R122 / R123, feed-forward C116' % side)
    r1, r2 = ohm(comps.get('R122')), ohm(comps.get('R123'))
    # VREF 580 / 595 / 610 mV (SLVSF14B 6.5, +-2.5 %); 4.0 V floor keeps >= 3.7 V at the far LED, 4.6 V ceiling the
    # WS2812B-B-V6 data threshold (0.55 x VDD) under 3.3 V logic
    vo = 0.595 * (1 + r1 / r2); vlo = 0.580 * (1 + r1 * 0.99 / (r2 * 1.01)); vhi = 0.610 * (1 + r1 * 1.01 / (r2 * 0.99))
    check(r2 < 300e3 and 4.0 <= vlo and vhi <= 4.6, '%s: VBOOST %.2f V (%.2f-%.2f) outside 4.0-4.6 V or R123 >= 300k' % (side, vo, vlo, vhi))
    print('%s: VBOOST %.2f V nominal (%.2f-%.2f V over VREF and 1 %% resistors)' % (side, vo, vlo, vhi))
    check({nn('R109', '1'), nn('R109', '2')} == {nn('U101', '8'), 'GND'}, '%s: U103 EN pull-down' % side)
    check(comps.get('Q102') == 'AO3401A' and nn('Q102', '2') == 'LDO_IN' and nn('Q102', '3') == 'VBAT', '%s: Q102 battery -> LDO_IN' % side)
    check(uf(comps.get('C103')) >= 10 and uf(comps.get('C104')) >= 4.7, '%s: LDO caps' % side)
    check(nn('R107', '1') == 'BATTERY_PIN' == nn('U101', '5') and nn('R108', '2') == 'BATTERY_PIN' and nn('R108', '1') == 'GND', '%s: divider nets' % side)
    check({nn('R106', '1'), nn('R106', '2')} == {'VBAT', nn('R107', '2')}, '%s: R106 not between VBAT and R107' % side)
    ratio = ohm(comps.get('R108')) / (ohm(comps.get('R108')) + ohm(comps.get('R107')) + ohm(comps.get('R106')))
    # 4.20 V must read inside the S3's accurate 12 dB ADC range (<= 2.9 V) with 1 % parts (design review 1: R106 510k)
    check(4.2 * ratio * 1.01 <= 2.9 and 3.0 * ratio >= 1.5, '%s: battery divider ratio %.4f (4.20 V reads %.2f V)' % (side, ratio, 4.2 * ratio))
    check(4.2 * 1.01 * ratio <= 3.1, '%s: BATTERY_PIN %.2f V at 4.24 V, over the S3 ADC range (12 dB: 3.1 V)' % (side, 4.24 * ratio))
    check(not ({'Y101', 'C106', 'C107'} & set(comps)), '%s: the nRF crystal parts are still there' % side)
    for t, v in (('TP101', v33), ('TP102', 'U0TXD'), ('TP103', 'U0RXD'), ('TP104', 'GND')):
        check(nn(t, '1') == v, '%s: test pad %s on %s (want %s)' % (side, t, nn(t, '1'), v))
    for l in ('LED101', 'LED103'):
        check(comps.get(l) == 'LTST-S270KRKT', '%s: %s should be the LTST-S270KRKT' % (side, l))

    # ---- layout
    pcb = open(os.path.join(D, proj, proj + '.kicad_pcb')).read()
    segs = [(float(a), float(b_), float(c), float(d), L, nm) for a, b_, c, d, L, nm in re.findall(
        r'\(segment\s+\(start ([\d.-]+) ([\d.-]+)\)\s+\(end ([\d.-]+) ([\d.-]+)\)\s+\(width [\d.]+\)\s+(?:\(locked yes\)\s+)?\(layer "([^"]+)"\)\s+\(net "([^"]*)"\)', pcb)]
    check(len(segs) > 100, '%s: segment regex found only %d segments' % (side, len(segs)))
    vias = re.findall(r'\(via\s+\(at ([\d.-]+) ([\d.-]+)\)[^)]*\)[^()]*(?:\([^()]*\)[^()]*)*?\(net "([^"]*)"\)', pcb)
    for m in re.finditer(r'\n\t\(footprint "([^"]+)"', pcb):
        blk = pcb[m.start():m.start() + 3000]
        lay = re.search(r'\(layer "([^"]+)"\)', blk).group(1)
        ref = re.search(r'\(property "Reference" "([^"]+)"', blk).group(1)
        mm = re.fullmatch(r'([A-Z]+)(\d+)', ref)
        if not mm or ref.startswith('H') or ref.startswith('K'):
            continue
        if int(mm.group(2)) >= 100:
            want = 'F.Cu' if mm.group(1) == 'TP' else 'B.Cu'
        else:
            want = 'B.Cu' if mm.group(1) in ('D', 'LED', 'SW', 'C') else None
        if want:
            check(lay == want, '%s: %s on %s (want %s)' % (side, ref, lay, want))
    def fpat(ref):
        k = re.search(r'\(property "Reference" "%s"' % ref, pcb)
        s0 = pcb.rfind('(footprint ', 0, k.start())
        return tuple(map(float, re.search(r'\(at ([\d.-]+) ([\d.-]+)', pcb[s0:]).groups()))
    ux, uy = fpat('U111')
    for c_ in ('C112', 'C113'):
        if not re.search(r'\(property "Reference" "%s"' % c_, pcb):
            check(False, '%s: %s missing from the PCB' % (side, c_))
            continue
        d_ = math.dist((ux, uy), fpat(c_))
        check(d_ <= 3.0, '%s: %s %.1f mm from U111 (datasheet: close to the device)' % (side, c_, d_))
    bx, by = fpat('U112')
    for c_, lim in (('C115', 2.8), ('L101', 4.0), ('C114', 5.0), ('R123', 6.5)):
        d_ = math.dist((bx, by), fpat(c_))
        check(d_ <= lim, '%s: %s %.1f mm from U112 (limit %.1f)' % (side, c_, d_, lim))
    ax, ay = fpat('U101')
    check(math.dist((bx, by), (ax, ay)) > 20, '%s: boost U112 %.1f mm from the module' % (side, math.dist((bx, by), (ax, ay))))
    print('%s: boost U112 %.1f mm from the module centre' % (side, math.dist((bx, by), (ax, ay))))
    # antenna: no tracks or vias in the module's top 5.05 mm (footprint origin 12.8 below its top end, on B)
    ant = (ax - 7.7, ay - 12.8, ax + 7.7, ay - 7.7)
    inant = lambda x, y, r=0: ant[0] - r <= x <= ant[2] + r and ant[1] - r <= y <= ant[3] + r
    bad = [(nm, L) for x1, y1, x2, y2, L, nm in segs if any(inant(x1 + (x2 - x1) * t / 10, y1 + (y2 - y1) * t / 10, 0.1) for t in range(11))]
    bad += [(nm, 'via') for x, y, nm in vias if inant(float(x), float(y), 0.3)]
    check(not bad, '%s: copper under the antenna: %s' % (side, bad[:6]))
    k = re.search(r'\(property "Reference" "J103"', pcb); s0 = pcb.rfind('(footprint ', 0, k.start())
    ang = float((re.search(r'\(at [\d.-]+ [\d.-]+ ?([\d.-]*)\)', pcb[s0:]).group(1) or 0))
    check(round(ang) % 180 == 90, '%s: J103 at %g deg (want vertical, 90 / 270)' % (side, ang))
    if side in ('left', 'right'):
        hs = {m.group(1): tuple(map(float, re.search(r'\(at ([\d.-]+) ([\d.-]+)', pcb[pcb.rfind('(footprint ', 0, m.start()):]).groups()))
              for m in re.finditer(r'\(property "Reference" "(H\d+)"', pcb)}
        # review 23's hole set (eco_fasteners_sym.py), as the case has it: Hardware/case/board_facts.json, case frame
        # (case x = KiCad x + SHIFT, case y = 20 - KiCad y; tools/tkl/plates/extract.py)
        SHIFT = {'left': -20.0, 'right': 166.7375}[side]
        want = json.load(open(os.path.join(K, '..', 'case', 'board_facts.json')))[side]['holes']
        check(sorted(hs) == sorted(want), '%s: holes %s, the case has %s' % (side, sorted(hs), sorted(want)))
        for h, (cx, cy) in sorted(want.items()):
            check(h in hs and math.dist(hs[h], (cx - SHIFT, 20 - cy)) < 0.05, '%s: %s not at the case\'s (%.3f, %.3f)' % (side, h, cx, cy))
        print('%s: %d mounting holes' % (side, len(hs)))

import layout_tkl_split as LY          # review 16: 90 keys (Fn2 retired); the layout is the reference
check(total == len(LY.K), 'key count %d != %d (layout)' % (total, len(LY.K)))
# pin budget: rows / columns used per half against the 6 x 8 grid and the module GPIOs
n, pin2, comps = net(os.path.join(D, 'core-bar-right', 'core-bar-right.kicad_sch'))
gpio = {bare(k): sorted(p for r, p in v if r == 'U101') for k, v in n.items()}
print('\npin budget (6 rows x 8 columns = 48 positions per half, COL2ROW)')
for side, pos in matrices.items():
    rows = sorted({r for r, c in pos}); cols = sorted({c for r, c in pos})
    per_row = {r: sum(1 for rr, c in pos if rr == r) for r in rows}
    print('  %s: %d keys in %d of 48 positions; rows used %s, columns used %s; keys per row %s' % (
        side, len(pos), len(pos), ','.join(rows), ','.join(cols), per_row))
    check(len(pos) <= 48 and all(v <= 8 for v in per_row.values()), '%s: more keys than matrix positions' % side)
for nm in ['ROW%d' % i for i in range(6)] + ['COL%d' % i for i in range(8)]:
    check(len(gpio.get(nm, [])) == 1, 'matrix net %s on module pins %s (want exactly one)' % (nm, gpio.get(nm)))
used = {p for k, v in gpio.items() for p in v}
print('  matrix GPIOs: ' + ', '.join('%s=pad %s' % (nm, gpio[nm][0]) for nm in ['ROW%d' % i for i in range(6)] + ['COL%d' % i for i in range(8)] if gpio.get(nm)))
print('  spare GPIO at the interface: P0.08 (pad %s)' % (gpio.get('P0.08') or ['-'])[0])
for side, pos in matrices.items():
    print('\n%s matrix (row: COL0 .. COL7)' % side)
    for r in range(6):
        print('  ROW%d: %s' % (r, ' | '.join(pos.get(('ROW%d' % r, 'COL%d' % c), '-') for c in range(8))))
print('\nISSUES (%d):' % len(issues))
for i in issues:
    print('  -', i)
