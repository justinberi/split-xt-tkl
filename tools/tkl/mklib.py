"""Split TKL: shared library for Hardware/kicad/split-tkl (copied from choc-v2-integrated/lib, then fixed).

python3 mklib.py KICAD_DIR

* LED_LiteOn_LTST-S270: the review-12 footprint was the mirror image of the part (datasheet DS22-2000-210 p.1/p.7:
  seen from the component side with the lens up, the cathode is on the left).  Pad 1 (anode) now at +x, pad 2
  (cathode) at -x, cathode silk mark moved with it; 3D box 1.65 x 1.15 x 0.60 mm (the part's real height).
* symbol names that still carried old part numbers: AO3407 -> AO3401A, SS12D07VG4 087 -> PCM12SMTR,
  LED0603R -> LTST-S270, WS2812E -> WS2812B, 1N5819W_C727115 -> D_SOD123 (used for 1N5819W and SMF5.0A)
* symbols and footprints no design uses any more are dropped (ribbon cable, audio jack, through-hole switch ...)

The source design (choc-v2-integrated) was removed after review 21; check it out first: git worktree add ../old 968ac79,
then set SRC_KICAD=../old/Hardware/kicad/choc-v2-integrated.
"""
import sys, os, re, shutil, subprocess

K = sys.argv[1]
SRC = os.path.join(os.environ.get('SRC_KICAD', os.path.join(K, 'choc-v2-integrated')), 'lib')   # removed: see the docstring
DST = os.path.join(K, 'split-tkl', 'lib')
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RENAME = {'AO3407': 'AO3401A', 'SS12D07VG4 087': 'PCM12SMTR', 'LED0603R': 'LTST-S270', 'WS2812E': 'WS2812B',
          '1N5819W_C727115': 'D_SOD123'}
DROP_SYM = {'1.25-2PWB', 'AFC01-S16FCA-00', 'FPC-05F-6PH20', 'KAIHUA_WS2812_L', 'KAIHUA_WS2812_R', 'M2.0', 'PJ-320D',
            'PZ254V-11-04P', 'SOD4002-SH', 'PWR_VCC_RGB_5-Voltage'}
DROP_FP = {'zx66core.pretty': ['CONN-SMD_2P-P1.25_DEALON_1.25-2PWB', 'LED0603-R-RD', 'SW-TH_SS12D07VG4',
                               'LED-SMD_4P-L5.0-W5.0-BL_TC5050RGB.unused'],
           'zx66.pretty': ['FPC-SMD_P0.50-16P_FGS-XJ-H2.0', 'M2.0']}
DROP_3D = ['SS12D07_box_8.6x3.6x3.5.step', 'SS12D07_box_8.6x3.6x3.5.wrl', 'LTST-S270_box_1.65x1.15x1.2.step']

if os.path.exists(DST):
    shutil.rmtree(DST)
os.makedirs(DST)
for d in ('zx66core.pretty', 'zx66.pretty', '3d'):
    shutil.copytree(os.path.join(SRC, d), os.path.join(DST, d))
for f in ('zx66core.kicad_sym', 'zx66.kicad_sym'):
    shutil.copy(os.path.join(SRC, f), os.path.join(DST, f))
for d, names in DROP_FP.items():
    for n in names:
        p = os.path.join(DST, d, n + '.kicad_mod')
        if os.path.exists(p):
            os.remove(p)
for n in DROP_3D:
    p = os.path.join(DST, '3d', n)
    if os.path.exists(p):
        os.remove(p)


def blocks(txt):
    """top-level (symbol "NAME" ...) blocks of a .kicad_sym, as (name, start, end)"""
    out, i = [], 0
    for m in re.finditer(r'^\t?\(symbol "([^"]+)"', txt, re.M):
        if re.search(r'_\d+_\d+$', m.group(1)):
            continue
        out.append((m.group(1), m.start()))
    res = []
    for k, (name, s) in enumerate(out):
        depth, j = 0, s
        while True:
            c = txt[j]
            if c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0:
                    break
            elif c == '"':
                j = txt.index('"', j + 1)
                while txt[j - 1] == '\\':
                    j = txt.index('"', j + 1)
            j += 1
        res.append((name, s, j + 1))
    return res


p = os.path.join(DST, 'zx66core.kicad_sym')
t = open(p, encoding='utf-8').read()
for name, s, e in reversed(blocks(t)):
    if name in DROP_SYM:
        t = t[:s] + t[e:].lstrip('\n') if t[e:e + 1] == '\n' else t[:s] + t[e:]
for a, b in RENAME.items():
    t = t.replace('(symbol "%s"' % a, '(symbol "%s"' % b)
    t = t.replace('(symbol "%s_' % a, '(symbol "%s_' % b)
open(p, 'w', encoding='utf-8').write(t)
left = [n for n, s, e in blocks(t)]
assert not (set(left) & DROP_SYM), left

# side-view LED footprint (component-side view, lens towards -y): anode pad 1 at +x, cathode pad 2 at -x
fp = os.path.join(DST, 'zx66core.pretty', 'LED_LiteOn_LTST-S270.kicad_mod')
f = open(fp, encoding='utf-8').read()
f = f.replace('(pad "1" smd rect (at -1 0)', '(pad "1" smd rect (at 1 0)').replace('(pad "2" smd rect (at 1 0)', '(pad "2" smd rect (at -1 0)')
f = f.replace('(start 1.3 0.85) (end 1.95 0.85)', '(start -1.3 0.85) (end -1.95 0.85)')
f = f.replace('(start 1.95 0.85) (end 1.95 -0.85)', '(start -1.95 0.85) (end -1.95 -0.85)')
f = f.replace('Pad 1 anode, pad 2 cathode.', 'Seen from the component side with the lens up (-y): cathode (pad 2) left, anode (pad 1) right (datasheet p.1 / p.7). Height 0.60 mm.')
f = f.replace('LTST-S270_box_1.65x1.15x1.2.step', 'LTST-S270_box_1.65x1.15x0.6.step')
assert f.count('(at 1 0)') == 1 and f.count('(at -1 0)') == 1 and '-1.95 -0.85' in f
open(fp, 'w', encoding='utf-8').write(f)
subprocess.check_call([sys.executable, os.path.join(T, 'step_box.py'), os.path.join(DST, '3d', 'LTST-S270_box_1.65x1.15x0.6.step'),
                       'LTST-S270', '1.65', '1.15', '0.6'])
print('lib ->', DST, '; symbols:', len(left))
