"""Review 26, design review 1: part values and notes (idempotent).

  python3 eco_s3_review1.py CORE.kicad_sch...        (plain python: the four core sheets)
  python3.11 eco_s3_review1.py BOARD.kicad_pcb...    (KiCad's python: bars and halves)

- R106 300 kΩ -> 510 kΩ (C23192, R107's part): the battery divider (R106 + R107 over R108 2 MΩ) gives 2.78 V at
  4.20 V, inside the S3's 12 dB ADC range (0-2900 mV; it was 2.99 V).
- TP101-TP103 values (the silk labels) VDD / SWDIO / SWCLK -> 3V3 / TX / RX (the nRF's SWD names).
- Schematic notes that still spoke of the nRF; the cached E73 symbol dropped from the sheet's lib_symbols.
"""
import re
import sys

R106 = {'Value': '510K', 'LCSC': 'C23192', 'MPN': '0603WAF5103T5E'}
TP = {'TP101': '3V3', 'TP102': 'TX', 'TP103': 'RX'}
NOTES = {
    'nRF USB-detect sees only the main port (USB_VBUS).': 'USB detect (IO2, via R126 / R127) sees only the main port (USB_VBUS).',
    'the nRF 3.3 V output is enough': "the S3's 3.3 V output is enough",
    'so the nRF VBUS pin (5.8 V max), U103 and U109 (6 V max) never see':
        'so U103 and U109 (6 V max) and the R126 / R127 divider to IO2 never see',
    'no current into an unpowered nRF.': 'no current into an unpowered module.',
}


def sexpr_end(s, i):
    d = 0
    q = False
    k = i
    while True:
        c = s[k]
        if q:
            if c == '\\':
                k += 1
            elif c == '"':
                q = False
        elif c == '"':
            q = True
        elif c == '(':
            d += 1
        elif c == ')':
            d -= 1
            if d == 0:
                return k + 1
        k += 1


def symbol_block(s, ref):
    i = s.find('(property "Reference" "%s"' % ref)
    assert i > 0, ref
    j = s.rfind('(symbol (lib_id', 0, i)
    return j, sexpr_end(s, j)


def sheet(path):
    s = open(path).read()
    n = 0
    j, k = symbol_block(s, 'R106')
    b = s[j:k]
    for f, v in R106.items():
        b2 = re.sub(r'(\(property "%s" ")[^"]*"' % f, lambda m: m.group(1) + v + '"', b, count=1)
        n += b2 != b
        b = b2
    s = s[:j] + b + s[k:]
    for ref, v in TP.items():
        j, k = symbol_block(s, ref)
        b = s[j:k]
        b2 = re.sub(r'(\(property "Value" ")[^"]*"', lambda m: m.group(1) + v + '"', b, count=1)
        n += b2 != b
        s = s[:j] + b2 + s[k:]
    for o, w in NOTES.items():
        if o in s:
            s = s.replace(o, w)
            n += 1
    i = s.find('(symbol "zx66core:E73-2G4M08S1C"')
    if i > 0:
        k = sexpr_end(s, i)
        while s[k] in ' \t':
            k += 1
        if s[k] == '\n':
            k += 1
        ls = s.rfind('\n', 0, i) + 1
        s = s[:ls] + s[k:] if s[ls:i].strip() == '' else s[:i] + s[k:]
        n += 1
    open(path, 'w').write(s)
    print('%s: %d changes' % (path, n))


def board(path):
    import pcbnew
    b = pcbnew.LoadBoard(path)
    n = 0
    for fp in b.GetFootprints():
        r = fp.GetReference()
        if r == 'R106':
            if fp.GetValue() != R106['Value']:
                fp.SetValue(R106['Value']); n += 1
            for f in ('LCSC', 'MPN'):
                if fp.HasField(f) and fp.GetFieldText(f) != R106[f]:
                    fp.SetField(f, R106[f]); n += 1
        elif r in TP and fp.GetValue() != TP[r]:
            fp.SetValue(TP[r]); n += 1
    b.Save(path)
    print('%s: %d changes' % (path, n))


for p in sys.argv[1:]:
    (board if p.endswith('.kicad_pcb') else sheet)(p)
