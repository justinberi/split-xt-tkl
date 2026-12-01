"""Core board rev B schematic: edit the ported core schematic (one item per line) for the USB-C link port.

python3 core_usbc_sch.py IN.kicad_sch OUT.kicad_sch PCB_FIELDS.json
 * paper A4 -> A3, new "USB-C link port" block on the right
 * CN1 (TRRS) and its labels removed
 * main USB VBUS + nRF VBUS-detect labels renamed VBUS -> USB_VBUS (VBUS is now the diode-OR rail)
"""
import sys, os, json, re, uuid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import schgeo

NS = uuid.UUID('9d6f0f7c-2b8b-4b5e-8a0e-5b3c1c2f7e21')


def uid(*a):
    return str(uuid.uuid5(NS, '|'.join(map(str, a))))


def q(s):
    return '"' + str(s).replace('\\', '\\\\').replace('"', '\\"') + '"'


def f(v):
    s = ('%.4f' % v).rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


USBLC6 = '''(symbol "zx66:USBLC6-2SC6" (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes)
 (property "Reference" "U" (at 0 7.62 0) (effects (font (size 1.27 1.27))))
 (property "Value" "USBLC6-2SC6" (at 0 -7.62 0) (effects (font (size 1.27 1.27))))
 (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
 (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
 (symbol "USBLC6-2SC6_0_1" (rectangle (start -5.08 5.08) (end 5.08 -5.08) (stroke (width 0.254) (type default)) (fill (type background))))
 (symbol "USBLC6-2SC6_1_1"
  (pin passive line (at -7.62 2.54 0) (length 2.54) (name "I/O1" (effects (font (size 1.016 1.016)))) (number "1" (effects (font (size 1.016 1.016)))))
  (pin passive line (at -7.62 0 0) (length 2.54) (name "GND" (effects (font (size 1.016 1.016)))) (number "2" (effects (font (size 1.016 1.016)))))
  (pin passive line (at -7.62 -2.54 0) (length 2.54) (name "I/O2" (effects (font (size 1.016 1.016)))) (number "3" (effects (font (size 1.016 1.016)))))
  (pin passive line (at 7.62 -2.54 180) (length 2.54) (name "I/O2" (effects (font (size 1.016 1.016)))) (number "4" (effects (font (size 1.016 1.016)))))
  (pin passive line (at 7.62 0 180) (length 2.54) (name "VBUS" (effects (font (size 1.016 1.016)))) (number "5" (effects (font (size 1.016 1.016)))))
  (pin passive line (at 7.62 2.54 180) (length 2.54) (name "I/O1" (effects (font (size 1.016 1.016)))) (number "6" (effects (font (size 1.016 1.016)))))))'''


def main(inp, out, fields_json):
    pcbf = json.load(open(fields_json))       # ref -> {value, footprint, fields{}}
    lines = open(inp, encoding='utf-8').read().split('\n')
    txt = '\n'.join(lines)
    tree = schgeo.sexp_parse(txt)
    lp = schgeo.lib_pins(tree)
    lp['zx66:USBLC6-2SC6'] = {'1': (-7.62, 2.54), '2': (-7.62, 0), '3': (-7.62, -2.54), '4': (7.62, -2.54), '5': (7.62, 0), '6': (7.62, 2.54)}
    root = re.search(r'^\(uuid ([0-9a-f-]+)\)', txt, re.M).group(1)
    project = re.search(r'\(instances \(project "([^"]+)"', txt).group(1)
    out_lines = []
    removed = 0
    for l in lines:
        s = l.strip()
        if s.startswith('(paper '):
            out_lines.append('(paper "A3")'); continue
        if s.startswith('(symbol (lib_id "zx66:PJ-320D")'):
            removed += 1; continue
        if s.startswith('(global_label') and re.search(r'\(at 261\.62 (68\.58|71\.12|73\.66) ', s):
            removed += 1; continue
        if s.startswith('(symbol (lib_id "zx66:PWR_GND') and '"#PWR019"' in s:
            removed += 1; continue
        if s.startswith('(global_label "VBUS"') and (re.search(r'\(at 179\.07 34\.29 ', s) or re.search(r'\(at 96\.52 67\.31 ', s)):
            l = l.replace('(global_label "VBUS"', '(global_label "USB_VBUS"', 1)
        if s.startswith('(lib_symbols'):
            out_lines.append(l)
            continue
        out_lines.append(l)
    # insert USBLC6 lib symbol right after "(lib_symbols"
    i = out_lines.index('(lib_symbols')
    out_lines.insert(i + 1, USBLC6)
    # new block
    items = []
    gx, gy = 299.72, 30.48

    def sym(lib, ref, x, y, ang=0):
        info = pcbf[ref]
        u = uid('sym', ref)
        props = ['(property "Reference" %s (at %s %s 0) (effects (font (size 1.27 1.27))))' % (q(ref), f(x + 2.54), f(y - 3.81)),
                 '(property "Value" %s (at %s %s 0) (effects (font (size 1.27 1.27))))' % (q(info['value']), f(x + 2.54), f(y + 3.81)),
                 '(property "Footprint" %s (at %s %s 0) (effects (font (size 1.27 1.27)) (hide yes)))' % (q(info['footprint']), f(x), f(y)),
                 '(property "Datasheet" %s (at %s %s 0) (effects (font (size 1.27 1.27)) (hide yes)))' % (q(info['fields'].get('Datasheet', '')), f(x), f(y))]
        for k, v in info['fields'].items():
            if k in ('Datasheet', 'Description'):
                continue
            props.append('(property %s %s (at %s %s 0) (effects (font (size 1.27 1.27)) (hide yes)))' % (q(k), q(v), f(x), f(y)))
        pins = lp[lib]
        pu = ' '.join('(pin %s (uuid %s))' % (q(n), uid('pin', ref, n)) for n in pins)
        items.append('(symbol (lib_id %s) (at %s %s %d) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid %s) %s %s '
                     '(instances (project %s (path %s (reference %s) (unit 1)))))'
                     % (q(lib), f(x), f(y), ang, u, ' '.join(props), pu, q(project), q('/' + root), q(ref)))
        inst = dict(ref=ref, lib=lib, x=x, y=y, a=float(ang), mirror=None)
        return {n: schgeo.pin_pos(inst, pp) for n, pp in pins.items()}, u

    def glabel(net, x, y, ang=180):
        items.append('(global_label %s (shape passive) (at %s %s %d) (fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify %s)) (uuid %s))'
                     % (q(net), f(x), f(y), ang, 'right' if ang == 180 else 'left', uid('gl', net, x, y)))

    def wire(x1, y1, x2, y2):
        items.append('(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid %s))' % (f(x1), f(y1), f(x2), f(y2), uid('w', x1, y1, x2, y2)))

    gnd_lib = 'zx66:PWR_GND_Ground-GND'
    npwr = [0]

    def gnd(x, y):
        npwr[0] += 1
        ref = '#PWR_L%02d' % npwr[0]
        u = uid('pwr', ref)
        items.append('(symbol (lib_id %s) (at %s %s 0) (unit 1) (exclude_from_sim no) (in_bom no) (on_board no) (dnp no) (uuid %s) '
                     '(property "Reference" %s (at %s %s 0) (effects (font (size 1.27 1.27)) (hide yes))) '
                     '(property "Value" "GND" (at %s %s 0) (effects (font (size 1.27 1.27)))) '
                     '(property "Footprint" "" (at %s %s 0) (effects (font (size 1.27 1.27)) (hide yes))) '
                     '(property "Datasheet" "" (at %s %s 0) (effects (font (size 1.27 1.27)) (hide yes))) '
                     '(pin "1" (uuid %s)) (instances (project %s (path %s (reference %s) (unit 1)))))'
                     % (q(gnd_lib), f(x), f(y), u, q(ref), f(x), f(y), f(x), f(y + 5), f(x), f(y), f(x), f(y), uid('pwrpin', ref), q(project), q('/' + root), q(ref)))

    def tie(pinxy, net, side=-1, length=5.08):
        x, y = pinxy
        x2 = x + side * length
        wire(x, y, x2, y)
        if net == 'GND':
            gnd(x2, y)
        else:
            glabel(net, x2, y, 180 if side < 0 else 0)

    def text(s, x, y, size=1.5):
        items.append('(text %s (exclude_from_sim no) (at %s %s 0) (effects (font (size %s %s)) (justify left bottom)) (uuid %s))' % (q(s), f(x), f(y), f(size), f(size), uid('t', s, x, y)))

    text('USB-C LINK PORT (wired split: UART over the D+/D- pins, identical on both halves)', gx - 12.7, gy - 10, 1.5)
    text('Central: P0.22 = TX, P1.00 = RX. Peripheral: swapped in firmware (UARTE pins remappable).', gx - 12.7, gy - 6.5, 1.2)
    text('A charger/host plugged in here only supplies 5 V (CC 5.1k = sink); D58 diode-OR into VBUS, no back-feed;', gx - 12.7, gy - 3.5, 1.2)
    text('nRF USB-detect sees only the main port (USB_VBUS). USBLC6 + 1k series protect the GPIOs.', gx - 12.7, gy - 0.5, 1.2)
    # J2
    jp, _ = sym('zx66:TYPE-C 16PIN 2MD(073)', 'J2', gx + 30.48, gy + 40.64)
    jn = {'1': 'GND', '12': 'GND', '13': 'GND', '14': 'GND', '2': 'LINK_VBUS', '11': 'LINK_VBUS', '4': 'LINK_CC1', '10': 'LINK_CC2',
          '6': 'LINK_DP', '8': 'LINK_DP', '5': 'LINK_DN', '7': 'LINK_DN'}
    xs = sorted(set(round(p[0], 2) for p in jp.values()))
    for n, (x, y) in jp.items():
        side = -1 if x <= (min(xs) + max(xs)) / 2 else 1
        if n in jn:
            tie((x, y), jn[n], side)
        else:
            items.append('(no_connect (at %s %s) (uuid %s))' % (f(x), f(y), uid('nc', 'J2', n)))
    # CC resistors
    for k, (ref, net) in enumerate((('R11', 'LINK_CC1'), ('R12', 'LINK_CC2'))):
        rp, _ = sym('zx66:电阻', ref, gx + 78.74, gy + 25.4 + k * 12.7, 0)
        tie(rp['2'], net, 1 if rp['2'][0] > rp['1'][0] else -1)
        tie(rp['1'], 'GND', 1 if rp['1'][0] > rp['2'][0] else -1)
    # series resistors
    for k, (ref, a, bnet) in enumerate((('R13', 'P0.22', 'LINK_DP'), ('R14', 'P1.00', 'LINK_DN'))):
        rp, _ = sym('zx66:电阻', ref, gx + 78.74, gy + 55.88 + k * 12.7, 0)
        tie(rp['1'], a, 1 if rp['1'][0] > rp['2'][0] else -1)
        tie(rp['2'], bnet, 1 if rp['2'][0] > rp['1'][0] else -1)
    # ESD
    up, _ = sym('zx66:USBLC6-2SC6', 'U5', gx + 78.74, gy + 88.9)
    for n, net in (('1', 'LINK_DP'), ('6', 'LINK_DP'), ('3', 'LINK_DN'), ('4', 'LINK_DN'), ('2', 'GND'), ('5', 'NRF_VDD')):
        x, y = up[n]
        tie((x, y), net, -1 if x < gx + 78.74 else 1)
    # diodes: Schottky diode-OR and TVS
    dlib = 'zx66:1N5819W_C727115'
    for k, (ref, a, kk) in enumerate((('D58', 'LINK_VBUS', 'VBUS'), ('D59', 'USB_VBUS', 'VBUS'), ('D60', 'LINK_VBUS', 'GND'), ('D61', 'USB_VBUS', 'GND'))):
        dp, _ = sym(dlib, ref, gx + 30.48, gy + 86.36 + k * 12.7, 0)
        # pin 2 = anode, pin 1 = cathode (matches the PCB footprints)
        if ref in ('D60', 'D61'):
            tie(dp['1'], a, 1 if dp['1'][0] > dp['2'][0] else -1)       # TVS cathode on the rail it protects
            tie(dp['2'], 'GND', 1 if dp['2'][0] > dp['1'][0] else -1)
        else:
            tie(dp['2'], a, 1 if dp['2'][0] > dp['1'][0] else -1)
            tie(dp['1'], kk, 1 if dp['1'][0] > dp['2'][0] else -1)
    text('D58/D59: 1N5819W diode-OR (USB_VBUS, LINK_VBUS -> VBUS rail).  D60/D61: SMF5.0A TVS.', gx - 10, gy + 140)
    end = out_lines.index('(sheet_instances (path "/" (page "1")))')
    out_lines[end:end] = items
    open(out, 'w', encoding='utf-8').write('\n'.join(out_lines))
    print('removed', removed, 'items; added', len(items), 'items')
    return {r: uid('sym', r) for r in pcbf}


if __name__ == '__main__':
    m = main(*sys.argv[1:4])
    json.dump(m, open(sys.argv[2] + '.uuids.json', 'w'), indent=1)
