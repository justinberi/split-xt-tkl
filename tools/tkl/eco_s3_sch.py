"""Split TKL review 26 (the user's choice): the core sheet's E73-2G4M08S1C (nRF52840) becomes an Espressif
ESP32-S3-MINI-1-N8 (LCSC C2913206), for RMK firmware.

python3 eco_s3_sch.py CORE.kicad_sch [LIB.kicad_sym]

Why the S3: the user wants the bottom case closed at 7.4 mm.  The E73 is 3.0 mm tall (no floor fits under it); the
S3-MINI-1 is 2.4 +/- 0.15 mm.  The low nRF52840 modules (Raytac MDBT50Q, Minew MS88SF3, Fanstel BT840X) had no stock
at LCSC / JLC on 2026-12-10; the ESP32-C6 has no USB-OTG (no wired USB keyboard), the S3 has.

The new symbol zx66core:ESP32-S3-MINI-1 puts each pin that carries a signal where the E73 pin with that signal was, so
every wire and label stays and the symbol keeps U101's uuid (the boards' footprint keeps its link).  Pin numbers are
Espressif's (datasheet v1.7 table 3-1).  MAP below: E73 pin -> S3 pin.
  * matrix: the module's bottom row (IO12-IO18, IO21, IO26, IO47, IO33, IO34, IO48) and IO35, facing the keys;
  * USB D-/D+ -> IO19/IO20 (fixed); EN <- RESET; 3V3 <- the LDO;
  * battery sense -> IO1 (ADC1_CH0: ADC2 is shared with the radio); USB detect -> IO2 through a new divider;
    RGB enable IO4, RGB data IO5, status LED IO6, link UART TX IO7 / RX IO8, the hierarchical spare P0.08 -> IO9;
  * the SWD pads TP102 / TP103 become UART0 TXD0 / RXD0 (ROM-bootloader flashing and logs; TP101 3V3, TP104 GND);
  * spare GPIOs (IO10, IO11, IO36-IO42) and the strapping pins IO3, IO45, IO46 get no-connect flags;
  * the E73's second supply pin (VDH) has no S3 counterpart: its wire and label go.
Removed: Y101, C106, C107 (32.768 kHz crystal: RMK's ESP32 port runs from the internal RC; the S3's XTAL_32K pins
IO15/IO16 carry matrix lines).  Added (cloned from parts already on the BOM):
  R125 10K 0603 + C117 1uF 0603: EN RC delay (Espressif: R = 10 kOhm, C = 1 uF); SW102 still pulls EN low (reset);
  SW103 TS2306A: BOOT (IO0 low at reset -> download mode; RMK takes the USB PHY for HID, so the USB-Serial-JTAG
    auto-download is not there once RMK runs);
  C118 22uF 0805 + C119 100nF 0402 on 3V3 at the module (Espressif's reference: 22 uF + 0.1 uF);
  R126 300K + R127 510K: USB_VBUS -> VBUS_SENSE (IO2): 5.5 V -> 3.46 V (< VDD + 0.3), 4.75 V -> 2.99 V (> VIH 2.48 V);
    R115 10K stays on USB_VBUS (it holds the Schottky's reverse leakage down on a link-fed half: < 0.5 V there,
    0.3 V at IO2, a clean low);
  C120 100nF 0402 on BATTERY_PIN: the 580 kOhm divider can't drive the ADC's sampling capacitor alone.
Local labels named after nRF pins are renamed (MAP_LABELS); the hierarchical labels (COLn, ROWn, P0.08, ...) stay, so
the root sheets don't change.  Run on each of the four identical core sheets; with LIB, the symbol is also added to the
project library.  Wires, labels and GND symbols left over from the removed parts go too (step 6).  Idempotent.
"""
import sys, re, uuid

SCH = sys.argv[1]
LIB = sys.argv[2] if len(sys.argv) > 2 else None
UX, UY = 58.42, 50.8                       # U101's place on the sheet

# E73 pin -> (S3 pin, S3 name) ; None: no counterpart
MAP = {1: (10, 'IO6'), 2: (21, 'IO17'), 3: (8, 'IO4'), 4: (5, 'IO1'), 5: (1, 'GND'), 6: (25, 'IO21'), 7: (30, 'IO48'),
       8: (20, 'IO16'), 9: (19, 'IO15'), 10: (18, 'IO14'), 11: (35, 'IO39'), 12: (37, 'IO41'), 13: (36, 'IO40'),
       14: (38, 'IO42'), 15: (17, 'IO13'), 16: (13, 'IO9'), 17: (16, 'IO12'), 18: (31, 'IO35'), 19: (3, '3V3'),
       20: (14, 'IO10'), 21: (42, 'GND'), 22: (15, 'IO11'), 23: None, 24: (46, 'GND'), 25: (7, 'IO3'), 26: (45, 'EN'),
       27: (6, 'IO2'), 28: (32, 'IO36'), 29: (23, 'IO19/D-'), 30: (33, 'IO37'), 31: (24, 'IO20/D+'), 32: (9, 'IO5'),
       33: (34, 'IO38'), 34: (11, 'IO7'), 35: (41, 'IO45'), 36: (12, 'IO8'), 37: (39, 'TXD0'), 38: (22, 'IO18'),
       39: (40, 'RXD0'), 40: (29, 'IO34'), 41: (28, 'IO33'), 42: (27, 'IO47'), 43: (26, 'IO26')}
STACK = {1: [2], 42: [43], 46: list(range(47, 66))}          # extra GND pins stacked on the mapped one
EXTRA = [(4, 'IO0', -30.48, -15.24, 0), (44, 'IO46', -30.48, -17.78, 0)]   # pins with no E73 place
MAP_LABELS = {'P1.11': 'LED_R', 'P0.03': 'POWER_PIN', 'P0.20': 'RGB_DIN', 'P0.22': 'LINK_TX', 'P1.00': 'LINK_RX',
              'P0.28': 'BATTERY_PIN', 'NRF_VDD': 'VDD_3V3', 'SWD': 'U0TXD', 'SWC': 'U0RXD',
              'P1.10': 'IO17', 'P1.13': 'IO21', 'P0.02': 'IO48', 'P0.29': 'IO16', 'P0.31': 'IO15', 'P0.30': 'IO14',
              'P0.05': 'IO13', 'P1.09': 'IO12', 'P0.04': 'IO35', 'P1.02': 'IO18', 'P1.04': 'IO34', 'P0.09': 'IO33',
              'P1.06': 'IO47', 'P0.10': 'IO26', 'P0.00': 'IO39', 'P0.01': 'IO40', 'P0.26': 'IO41', 'P0.06': 'IO42',
              'P0.12': 'IO10', 'P0.07': 'IO11', 'P0.15': 'IO36', 'P0.17': 'IO37'}
FONT = '(effects (font (size 1.27 1.27)))'


def block(s, i):
    d = 0
    for k in range(i, len(s)):
        if s[k] == '(':
            d += 1
        elif s[k] == ')':
            d -= 1
            if d == 0:
                return s[i:k + 1]
    raise ValueError


def u():
    return str(uuid.uuid4())


t = open(SCH).read()
if '"zx66core:ESP32-S3-MINI-1"' in t:
    print(SCH, 'already done'); sys.exit()

# ---- 1. the symbol, from the E73's (same body), pins replaced
i = t.find('(symbol "zx66core:E73-2G4M08S1C"'); e73 = block(t, i)
pins = {int(n): (float(x), float(y), r) for x, y, r, n in
        re.findall(r'\(pin \w+ \w+ \(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\).*?\(number "(\d+)"', e73, re.S)}
assert len(pins) == 43
P = lambda x, y, r, name, num: ('(pin passive line (at %g %g %s) (length 2.54) (name "%s" %s) (number "%d" %s))'
                                % (x, y, r, name, FONT, num, FONT))
new_pins = []
for ep, m in MAP.items():
    if m is None:
        continue
    x, y, r = pins[ep]
    new_pins.append(P(x, y, r, m[1], m[0]))
    for extra in STACK.get(m[0], []):
        new_pins.append(P(x, y, r, 'GND', extra))
for num, name, x, y, r in EXTRA:
    new_pins.append(P(x, y, r, name, num))
nums = sorted(int(n) for n in re.findall(r'\(number "(\d+)"', ' '.join(new_pins)))
assert nums == list(range(1, 66)), nums
s3 = e73.replace('E73-2G4M08S1C', 'ESP32-S3-MINI-1')
s3 = re.sub(r'\(pin passive line .*?\(number "\d+" \(effects \(font \(size [\d.]+ [\d.]+\)\)\)\)\)', '', s3, flags=re.S)
assert '(pin ' not in s3, 'E73 pins not all removed'
k = s3.rfind('(symbol "ESP32-S3-MINI-1_1_1"')
if k < 0:                                   # pins went into the _0_1 unit: add a _1_1 unit with them
    s3 = s3[:-1] + '(symbol "ESP32-S3-MINI-1_1_1" ' + ' '.join(new_pins) + '))'
else:
    kb = block(s3, k)
    s3 = s3.replace(kb, kb[:-1] + ' ' + ' '.join(new_pins) + ')')
s3 = re.sub(r'\(property "Footprint" "[^"]*"', '(property "Footprint" "zx66core:ESP32-S3-MINI-1"', s3)
t = t.replace(e73, e73 + '\n' + s3)

# ---- 2. the instance: lib_id, value, fields, pin list
i = t.find('(property "Reference" "U101"'); j = t.rfind('(symbol (lib_id', 0, i); inst = block(t, j)
ni = inst.replace('"zx66core:E73-2G4M08S1C"', '"zx66core:ESP32-S3-MINI-1"', 1)
ni = re.sub(r'\(property "Value" "[^"]*"', '(property "Value" "ESP32-S3-MINI-1-N8"', ni)
for f, v in (('Footprint', 'zx66core:ESP32-S3-MINI-1'), ('LCSC', 'C2913206'), ('MPN', 'ESP32-S3-MINI-1-N8'),
             ('Manufacturer', 'Espressif Systems'),
             ('Datasheet', 'https://www.espressif.com/sites/default/files/documentation/esp32-s3-mini-1_mini-1u_datasheet_en.pdf')):
    if '(property "%s"' % f in ni:
        ni = re.sub(r'\(property "%s" "[^"]*"' % f, '(property "%s" "%s"' % (f, v), ni)
    else:
        ni = ni.replace('(pin "', '(property "%s" "%s" (at %g %g 0) (effects (font (size 1.27 1.27)) (hide yes))) (pin "'
                        % (f, v, UX, UY), 1)
ni = re.sub(r'\(pin "\d+" \(uuid [0-9a-f-]+\)\)\s*', '', ni)
ni = ni.replace('(instances', ' '.join('(pin "%d" (uuid %s))' % (n, u()) for n in range(1, 66)) + ' (instances', 1)
t = t.replace(inst, ni)

# ---- 3. labels: USB_VBUS at the E73's VBS pin -> VBUS_SENSE; nRF-named local labels renamed
t, n = re.subn(r'\(label "USB_VBUS" \(at 96\.52 67\.31 ', '(label "VBUS_SENSE" (at 96.52 67.31 ', t)
assert n == 1, n
for a, b in MAP_LABELS.items():
    t = t.replace('(label "%s" ' % a, '(label "%s" ' % b)

# ---- 4. pins with no E73 place: IO0 -> BOOT label, IO46 no-connect; the removed crystal
sx = lambda x: round(UX + x, 4)
sy = lambda y: round(UY - y, 4)
LABEL = '(label "%s" (at %g %g %d) (effects (font (size 1.27 1.27)) (justify %s bottom)) (uuid %s))'
add = [LABEL % ('BOOT', sx(-30.48), sy(-15.24), 0, 'left', u()),
       '(no_connect (at %g %g) (uuid %s))' % (sx(-30.48), sy(-17.78), u())]
for ref in ('Y101', 'C106', 'C107'):
    i = t.find('(property "Reference" "%s"' % ref); j = t.rfind('(symbol (lib_id', 0, i)
    t = t.replace(block(t, j), '', 1)


# ---- 5. new parts, cloned from instances with the same LCSC part
def clone(lcsc, ref, x, y, rot=0):
    m = None
    for mm in re.finditer(r'\(symbol \(lib_id "[^"]+"\) \(at ', t):
        b = block(t, mm.start())
        if '(property "LCSC" "%s"' % lcsc in b:
            m = b; break
    assert m, lcsc
    ox, oy = map(float, re.match(r'\(symbol \(lib_id "[^"]+"\) \(at ([-\d.]+) ([-\d.]+)', m).groups())
    old = re.search(r'\(property "Reference" "([^"]+)"', m).group(1)
    c = re.sub(r'\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)', lambda g: '(at %g %g %s)' % (
        round(float(g.group(1)) - ox + x, 4), round(float(g.group(2)) - oy + y, 4), g.group(3)), m)
    c = re.sub(r'\(uuid [0-9a-f-]+\)', lambda g: '(uuid %s)' % u(), c)
    c = c.replace('"%s"' % old, '"%s"' % ref)
    c = re.sub(r'(\(symbol \(lib_id "[^"]+"\) \(at [-\d.]+ [-\d.]+ )[-\d.]+\)', r'\g<1>%d)' % rot, c, count=1)
    return c


pwr = max(int(n) for n in re.findall(r'"#PWR0*(\d+)"', t))
gsrc = block(t, t.find('(symbol (lib_id "zx66core:PWR_GND_Ground-GND")'))
gref = re.search(r'\(property "Reference" "([^"]+)"', gsrc).group(1)
gx, gy = map(float, re.match(r'\(symbol \(lib_id "[^"]+"\) \(at ([-\d.]+) ([-\d.]+)', gsrc).groups())


def gnd(x, y, rot=0):
    global pwr
    pwr += 1
    c = re.sub(r'\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)', lambda g: '(at %g %g %s)' % (
        round(float(g.group(1)) - gx + x, 4), round(float(g.group(2)) - gy + y, 4), g.group(3)), gsrc)
    c = re.sub(r'\(uuid [0-9a-f-]+\)', lambda g: '(uuid %s)' % u(), c)
    c = c.replace('"%s"' % gref, '"#PWR%03d"' % pwr)
    return re.sub(r'(\(symbol \(lib_id "[^"]+"\) \(at [-\d.]+ [-\d.]+ )[-\d.]+\)', r'\g<1>%d)' % rot, c, count=1)


X0, Y0 = 20.32, 190.5                      # free area (bottom left of the sheet)
parts = []
# horizontal R / SW: pin 1 at (x - 5.08, y), pin 2 at (x + 5.08, y)
def horiz(lcsc, ref, x, y, n1, n2):
    parts.append(clone(lcsc, ref, x, y))
    for (px, name) in ((x - 5.08, n1), (x + 5.08, n2)):
        if name == 'GND':
            parts.append(gnd(px, y, 90))
        else:
            parts.append(LABEL % (name, px, y, 0, 'left', u()))
# vertical C: pin 1 at (x, y - 3.81) (top), pin 2 at (x, y + 3.81)
def vert(lcsc, ref, x, y, n1):
    parts.append(clone(lcsc, ref, x, y))
    parts.append(LABEL % (n1, x, y - 3.81, 0, 'left', u()))
    parts.append(gnd(x, y + 3.81, 0))
horiz('C25804', 'R125', X0, Y0, 'VDD_3V3', 'RESET')
vert('C15849', 'C117', X0 + 17.78, Y0, 'RESET')
horiz('C5363482', 'SW103', X0, Y0 + 15.24, 'BOOT', 'GND')
vert('C45783', 'C118', X0 + 33.02, Y0, 'VDD_3V3')
vert('C1525', 'C119', X0 + 43.18, Y0, 'VDD_3V3')
horiz('C23024', 'R126', X0, Y0 + 30.48, 'USB_VBUS', 'VBUS_SENSE')
horiz('C23192', 'R127', X0 + 22.86, Y0 + 30.48, 'VBUS_SENSE', 'GND')
vert('C1525', 'C120', X0 + 43.18, Y0 + 20.32, 'BATTERY_PIN')
note = ('(text "Review 26: ESP32-S3-MINI-1-N8 (was E73 / nRF52840). EN RC R125 / C117, BOOT SW103 on IO0, 3V3 at the '
        'module C118 / C119, USB detect R126 / R127 -> IO2, ADC filter C120. Use the N8: on the N4R2, IO26 (a matrix line) '
        'goes to the PSRAM." (exclude_from_sim no) (at %g %g 0) (effects (font (size 1.27 1.27)) (justify left bottom)) '
        '(uuid %s))' % (X0 - 5.08, Y0 - 10.16, u()))
# ---- 6. leftovers: spare-pin labels -> no-connect; the crystal's wires / labels / GNDs; VDH's wire and label
WIRE = r'\(wire \(pts \(xy %g %g\) \(xy %g %g\)\)\s*\(stroke \(width [\d.]+\) \(type \w+\)\)\s*\(uuid [0-9a-f-]+\)\)\n?'
def drop_wire(a, b):
    global t
    for p, q in ((a, b), (b, a)):
        t, n = re.subn(WIRE % (p + q), '', t)
        if n:
            return
    raise AssertionError(('wire', a, b))
def drop_label(name, x, y):
    global t
    t, n = re.subn(r'\(label "%s" \(at %g %g [-\d.]+\) [^\n]*?\(uuid [0-9a-f-]+\)\)' % (re.escape(name), x, y), '', t)
    assert n == 1, (name, x, y, n)
def drop_symbol_at(x, y):
    global t
    m = re.search(r'\(symbol \(lib_id "zx66core:PWR_GND_Ground-GND"\) \(at %g %g ' % (x, y), t)
    t = t.replace(block(t, m.start()), '', 1)
NC = '(no_connect (at %g %g) (uuid %s))'
SPARE = {'IO39': ((38.1, 85.09), (38.1, 76.2)), 'IO41': ((40.64, 85.09), (40.64, 76.2)),
         'IO42': ((45.72, 85.09), (45.72, 76.2)), 'IO10': ((60.96, 85.09), (60.96, 76.2)),
         'IO11': ((66.04, 85.09), (66.04, 76.2)), 'IO37': ((96.52, 59.69), (87.63, 59.69)),
         'IO36': ((96.52, 64.77), (87.63, 64.77))}
for name, (lab, pin) in SPARE.items():
    drop_label(name, *lab); drop_wire(lab, pin); add.append(NC % (pin[0], pin[1], u()))
drop_wire((43.18, 95.25), (38.1, 95.25)); drop_wire((43.18, 95.25), (43.18, 76.2))
drop_label('IO40', 43.18, 76.2); add.append(NC % (43.18, 76.2, u()))
drop_wire((68.58, 76.2), (68.58, 85.09)); drop_label('VDD_3V3', 68.58, 85.09)
for x, name in ((287.02, 'IO39'), (304.8, 'IO40')):
    drop_label(name, x, 224.53); drop_wire((x, 227.07), (x, 224.53)); drop_symbol_at(x, 234.69)
for pin_num, (x, y) in ((7, (sx(15.24), sy(-25.4))), (41, (sx(29.21), sy(3.81))), (34, (sx(29.21), sy(-1.27)))):
    if '(no_connect (at %g %g)' % (x, y) not in t:
        add.append(NC % (x, y, u()))

k = t.rfind('(sheet_instances')
if k < 0:
    k = t.rstrip().rfind(')')
t = t[:k] + '\n'.join(add + parts + [note]) + '\n' + t[k:]
open(SCH, 'w').write(t)
print(SCH, 'U101 -> ESP32-S3-MINI-1; removed Y101 C106 C107; added R125 C117 SW103 C118 C119 R126 R127 C120; #PWR up to', pwr)

if LIB:
    L = open(LIB).read()
    if '"ESP32-S3-MINI-1"' not in L:
        sym = s3.replace('"zx66core:ESP32-S3-MINI-1"', '"ESP32-S3-MINI-1"', 1)
        L = L.rstrip()[:-1] + sym + '\n)\n'
        open(LIB, 'w').write(L)
        print(LIB, 'symbol added')
