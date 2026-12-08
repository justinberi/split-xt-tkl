"""Split TKL review 23: give each bought part its maker's (exact-part) 3D model.

python3 eco_models.py FILE.kicad_pcb|FILE.kicad_mod ...

The models are LCSC/EasyEDA's STEP models of the exact parts (free download from the part's LCSC page), turned and
moved in SolidCraft so they sit on the footprint origin with z 0 at the pad face: every one is used with offset 0 0 0,
scale 1, rotation 0.  The EasyEDA files are SolidWorks exports with +y up, and their maker's logo (1 um thick bodies)
was deleted.  Placement, worked out against each footprint's pads:

  footprint                          model                                  from the EasyEDA file
  USB-C-SMD_TYPE-C-16P-CB1.6-073     USB-C-SMD_SHOU_TYPE-C-16P-CB1.6.step   y -0.75, z -0.02 (shell front at the edge)
  WIRELM-SMD_E73-2G4M08S1C           E73-2G4M08S1C.step                     y -1.985 (castellated end at pads 11-25)
  SW_SPDT_PCM12_GND                  SW-SMD_PCM12SMTR.step                  y -0.33 (pegs on the NPTH), z +0.724
  LED_LiteOn_LTST-S270               LTST-S270KRKT.step                     -90 deg about x (lens to -y), y -0.57, z +0.3
  SW-SMD_L3.0-W2.0-LS3.5             TS2306A.step                           z +0.265
  LED-SMD_4P-L5.0-W5.0-BL_TC5050RGB  WS2812B-B-V6.step                      z +0.1 (cut corner at pad 3, VSS)

Footprints are matched by name; their model blocks are replaced (one is added where there was none).  Idempotent.
"""
import re, sys

D = '${KIPRJMOD}/../lib/3d/'
MODELS = {
    'USB-C-SMD_TYPE-C-16P-CB1.6-073': 'USB-C-SMD_SHOU_TYPE-C-16P-CB1.6.step',
    'WIRELM-SMD_E73-2G4M08S1C': 'E73-2G4M08S1C.step',
    'SW_SPDT_PCM12_GND': 'SW-SMD_PCM12SMTR.step',
    'LED_LiteOn_LTST-S270': 'LTST-S270KRKT.step',
    'SW-SMD_L3.0-W2.0-LS3.5': 'TS2306A.step',
    'LED-SMD_4P-L5.0-W5.0-BL_TC5050RGB': 'WS2812B-B-V6.step',
}


def span(t, s):
    """end (exclusive) of the s-expression that opens at t[s] == '('"""
    depth, j = 0, s
    while True:
        c = t[j]
        if c == '"':
            j += 1
            while t[j] != '"':
                j += 2 if t[j] == '\\' else 1
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1


def fix_fp(t, name, ind):
    """t: one footprint's text; returns it with exactly one model block for MODELS[name]"""
    blk = ('(model "{p}"\n{i}\t(offset\n{i}\t\t(xyz 0 0 0)\n{i}\t)\n{i}\t(scale\n{i}\t\t(xyz 1 1 1)\n{i}\t)\n'
           '{i}\t(rotate\n{i}\t\t(xyz 0 0 0)\n{i}\t)\n{i})').format(p=D + MODELS[name], i=ind)
    ms = [m.start() for m in re.finditer(r'\(model "', t)]
    for s in reversed(ms[1:]):                       # drop all but the first, then replace that one
        e = span(t, s)
        a = t.rfind('\n', 0, s)
        t = t[:a] + t[e:]
    if ms:
        s = ms[0]
        return t[:s] + blk + t[span(t, s):]
    e = t.rstrip().rfind(')')
    return t[:e].rstrip() + '\n' + ind + blk + '\n' + t[e:]


for path in sys.argv[1:]:
    t = open(path, encoding='utf-8').read()
    n = 0
    if path.endswith('.kicad_mod'):
        m = re.match(r'\s*\(footprint "([^"]+)"', t)
        if m and m.group(1) in MODELS:
            t = fix_fp(t, m.group(1), '\t')
            n = 1
    else:
        out, i = [], 0
        for m in re.finditer(r'^(\t*)\(footprint "(?:[^":]*:)?([^"]+)"', t, re.M):
            if m.group(2) not in MODELS or m.start() < i:
                continue
            e = span(t, m.start() + len(m.group(1)))
            out.append(t[i:m.start()])
            out.append(fix_fp(t[m.start():e], m.group(2), m.group(1) + '\t'))
            i = e
            n += 1
        out.append(t[i:])
        t = ''.join(out)
    open(path, 'w', encoding='utf-8').write(t)
    print(path, 'footprints', n)
