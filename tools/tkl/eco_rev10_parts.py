"""Split TKL ECO (rev10-8, rev10-10): part swaps in the same footprints, on a core sheet or a routed board.

python3 eco_rev10_parts.py FILE.kicad_sch [...]      (plain python: text edit of the D101/D103/D104/D105/D106/Y101 symbols)
python3.11 eco_rev10_parts.py FILE.kicad_pcb [...]   (KiCad's python: the footprints' Value / LCSC / MPN / Manufacturer)

* D104, D105 (VBUS TVS): SMF5.0A -> SMF12A (Littelfuse, C207255; rev10-8: a 5 V TVS burns on a > 7 V supply, which
  the TPS25200 alone blocks up to 20 V).
* D101, D103, D106 (Schottky): 1N5819W C727115 (Extended) -> B5819W SL C8598 (Basic; rev10-10).
* Y101 (32.768 kHz): DF2032K76812001 C7294751 (Extended) -> Epson Q13FC13500004 C32346 (Basic, FC-135; rev10-10).
Idempotent: a part already swapped is left alone; any other value is an error."""
import sys, re

CJ = 'Jiangsu Changjing Electronics Technology Co., Ltd.'
SWAPS = {  # ref: (old value, new value, new LCSC, new MPN, new manufacturer)
    'D104': ('SMF5.0A', 'SMF12A', 'C207255', 'SMF12A', 'Littelfuse'),
    'D105': ('SMF5.0A', 'SMF12A', 'C207255', 'SMF12A', 'Littelfuse'),
    'D101': ('1N5819W', 'B5819W SL', 'C8598', 'B5819W SL', CJ),
    'D103': ('1N5819W', 'B5819W SL', 'C8598', 'B5819W SL', CJ),
    'D106': ('1N5819W', 'B5819W SL', 'C8598', 'B5819W SL', CJ),
    'Y101': ('DF2032K76812001', 'Q13FC13500004', 'C32346', 'Q13FC13500004', 'Seiko Epson'),
}


def prop(l, name, val):
    l2, n = re.subn(r'\(property "%s" "[^"]*"' % name, '(property "%s" "%s"' % (name, val), l)
    assert n == 1, name
    return l2


def sch(path):
    L = open(path).read().split('\n'); done = changed = 0
    for i, l in enumerate(L):
        m = re.search(r'\(property "Reference" "(D10[13456]|Y101)"', l)
        if not m or not l.startswith('(symbol (lib_id'):
            continue
        old, new, lcsc, mpn, mf = SWAPS[m.group(1)]
        val = re.search(r'\(property "Value" "([^"]*)"', l).group(1)
        if val == new:
            done += 1; continue
        assert val == old, (path, m.group(1), val)
        for k, v in (('Value', new), ('LCSC', lcsc), ('MPN', mpn), ('Manufacturer', mf)):
            l = prop(l, k, v)
        L[i] = l; changed += 1
    assert done + changed == len(SWAPS), (path, done, changed)
    if changed:
        open(path, 'w').write('\n'.join(L))
    print('%s: %d swapped, %d already' % (path, changed, done))


def pcb(path):
    import pcbnew
    b = pcbnew.LoadBoard(path); done = changed = 0
    for ref, (old, new, lcsc, mpn, mf) in SWAPS.items():
        f = b.FindFootprintByReference(ref); assert f, (path, ref)
        want = {'LCSC': lcsc, 'MPN': mpn, 'Manufacturer': mf}
        if f.GetValue() == new and all(f.GetFieldText(k) == v for k, v in want.items()):
            done += 1; continue
        assert f.GetValue() in (old, new), (path, ref, f.GetValue())
        f.SetValue(new)
        for k, v in want.items():
            f.SetField(k, v)
        changed += 1
    if changed:
        b.Save(path)
    print('%s: %d swapped, %d already' % (path, changed, done))


for p in sys.argv[1:]:
    (sch if p.endswith('.kicad_sch') else pcb)(p)
