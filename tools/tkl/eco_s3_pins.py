"""Review 26: matrix GPIOs of the ESP32-S3 put in the order of the bar's interface vias.

python3 eco_s3_pins.py CORE.kicad_sch [LIB.kicad_sym]

The interface vias (bar y 41.2, fixed by the halves) run ROW0 ROW1 ROW2 ROW3 COL1 ROW5 COL7 P0.08 COL6 left of the
module's centre and COL5 COL4 COL3 ROW4 COL0 COL2 right of it.  The E73-era assignment put them on the module's
bottom pads in another order, so the escapes had to cross each other under the module.  This change order renumbers
the symbol's pins at each matrix position (the wiring stays) so that, walking the module's pads from the left
column's bottom (pins 34..31) along the bottom row (30..16), the nets come in the vias' order:

    34 ROW0  33 ROW1  32 ROW2  31 ROW3  30 COL1  29 ROW5  28 COL7  27 P0.08  26 COL6  (25 spare)  24 D+  23 D-
    (22 spare)  21 COL5  20 COL4  19 COL3  18 ROW4  17 COL0  16 COL2          (13, IO9, spare)

The local labels that pair a module pin with the matrix block (named after the GPIO) are renamed to the new GPIO.
Idempotent per sheet (a sheet with an IO38 label is left alone); give LIB with one sheet only."""
import re, sys

SCH = sys.argv[1]
LIB = sys.argv[2] if len(sys.argv) > 2 else None
NAME = {13: 'IO9', 16: 'IO12', 17: 'IO13', 18: 'IO14', 19: 'IO15', 20: 'IO16', 21: 'IO17', 22: 'IO18', 25: 'IO21',
        26: 'IO26', 27: 'IO47', 28: 'IO33', 29: 'IO34', 30: 'IO48', 31: 'IO35', 32: 'IO36', 33: 'IO37', 34: 'IO38'}
# old pin number at a symbol position -> new number (net at that position in the comment)
PERM = {16: 28,   # COL7
        17: 26,   # COL6
        18: 21,   # COL5
        19: 20,   # COL4
        20: 19,   # COL3
        21: 16,   # COL2
        22: 30,   # COL1
        25: 17,   # COL0
        26: 34,   # ROW0
        27: 33,   # ROW1
        28: 32,   # ROW2
        29: 31,   # ROW3
        30: 18,   # ROW4
        31: 29,   # ROW5 (hierarchical label on the pin)
        13: 27,   # P0.08 (hierarchical label on the pin)
        32: 22, 33: 25, 34: 13}   # spares (no-connect flags)
assert sorted(PERM) == sorted(PERM.values())
LABELS = {NAME[o]: NAME[n] for o, n in PERM.items() if o not in (31, 13, 32, 33, 34)}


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


def renumber(sym):
    def one(m):
        pin = m.group(0)
        num = int(re.search(r'\(number "(\d+)"', pin).group(1))
        if num not in PERM:
            return pin
        new = PERM[num]
        pin = re.sub(r'\(number "\d+"', '(number "%d"' % new, pin)
        return re.sub(r'\(name "[^"]+"', '(name "%s"' % NAME[new], pin)
    return re.sub(r'\(pin passive line \(at [^)]*\) \(length [\d.]+\) \(name "[^"]+".*?\(number "\d+" \(effects \(font \(size [\d.]+ [\d.]+\)\)\)\)\)',
                  one, sym, flags=re.S)


t = open(SCH).read()
i = t.find('(symbol "zx66core:ESP32-S3-MINI-1"')
assert i >= 0, 'run eco_s3_sch.py first'
sym = block(t, i)
if '(label "IO38" ' in t:                                    # ROW0's pair carries the new GPIO name: done
    print(SCH, 'already done'); sys.exit()
t = t.replace(sym, renumber(sym))
for a, b in LABELS.items():                                # two passes: the renames overlap
    t = t.replace('(label "%s" ' % a, '(label "@%s" ' % b)
t = t.replace('(label "@', '(label "')
open(SCH, 'w').write(t)
print(SCH, 'matrix pins renumbered; labels', ', '.join('%s->%s' % kv for kv in sorted(LABELS.items())))

if LIB:
    L = open(LIB).read()
    k = L.find('(symbol "ESP32-S3-MINI-1"')
    ls = block(L, k)
    nl = renumber(ls)
    if nl != ls:
        open(LIB, 'w').write(L.replace(ls, nl))
        print(LIB, 'symbol renumbered')
