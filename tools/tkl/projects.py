"""Split TKL: project skeletons (root sheet, core sheet, lib tables, .kicad_pro / .kicad_dru).

python3 projects.py KICAD_DIR
   writes split-tkl/{core-bar-left,core-bar-right,left,right}/ ; the halves' keys.kicad_sch comes from gen_tkl.py.
"""
import sys, os, json, re
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, T)
import rootsheet

K = sys.argv[1]
SRC = os.path.join(K, 'choc-v2-integrated')
D = os.path.join(K, 'split-tkl')
IFACE = ['ROW%d' % i for i in range(6)] + ['COL%d' % i for i in range(8)] + ['VCC_RGB', 'RGB_OUT', 'VCC33', 'P0.08']
PROJECTS = {
    'core-bar-left': ('ZX66 TKL core bar, left half (USB-C ports at the right end)', False),
    'core-bar-right': ('ZX66 TKL core bar, right half (USB-C ports at the left end)', False),
    'left': ('ZX66 TKL left - Choc v2, core bar on the inside edge', True),
    'right': ('ZX66 TKL right - Choc v2, core bar on the inside edge', True),
}
pro = open(os.path.join(SRC, 'core-bar', 'core-bar.kicad_pro')).read()
dru_bar = open(os.path.join(SRC, 'core-bar', 'core-bar.kicad_dru')).read()
EDGE_RULES = (
            '\n# Review 21: mid-mount USB-C pads sit 0.2 mm behind their cut-out; board setup copper-to-edge is 0.2 (a floor\n'
            '# rules cannot lower), this keeps 0.3 mm for all other copper.\n'
            '(rule "copper_edge_default"\n  (constraint edge_clearance (min 0.3mm)))\n'
            '(rule "usbc_midmount_cutout"\n  (condition "A.memberOfFootprint(\'J10?\') || B.memberOfFootprint(\'J10?\')")\n'
            '  (constraint edge_clearance (min 0.2mm)))\n')
dru_bar += EDGE_RULES
dru_half = ('(version 1)\n# zx66 split TKL boards: 6 mil (0.15 mm) clearance, 0.3 mm copper to board edge / cut-outs (project settings).\n\n'
            '# Core bar USB-C receptacles: pads 1/12 keep 0.25 mm from the NPTH locating posts (PCBWay: >= 0.2 mm).\n'
            '(rule "hole_clearance_default"\n  (constraint hole_clearance (min 0.2)))\n'
            + EDGE_RULES)
FP = ('(fp_lib_table\n  (version 7)\n  (lib (name "zx66")(type "KiCad")(uri "${KIPRJMOD}/../lib/zx66.pretty")(options "")(descr "zx66 key-board footprints"))\n'
      '  (lib (name "zx66core")(type "KiCad")(uri "${KIPRJMOD}/../lib/zx66core.pretty")(options "")(descr "zx66 core-bar footprints"))\n)\n')
SYM = ('(sym_lib_table\n  (version 7)\n  (lib (name "zx66")(type "KiCad")(uri "${KIPRJMOD}/../lib/zx66.kicad_sym")(options "")(descr "zx66 key-board symbols"))\n'
       '  (lib (name "zx66core")(type "KiCad")(uri "${KIPRJMOD}/../lib/zx66core.kicad_sym")(options "")(descr "zx66 core-bar symbols"))\n)\n')
inst = []
for name, (title, half) in PROJECTS.items():
    p = os.path.join(D, name)
    os.makedirs(p, exist_ok=True)
    if half:
        sheets = [('keys', 'keys.kicad_sch', [], 25.4, 30.48, 'right'),
                  ('core', 'core.kicad_sch', IFACE, 152.4, 30.48, 'left')]
    else:
        sheets = [('core', 'core.kicad_sch', IFACE, 50.8, 30.48, 'right')]
    ru, su = rootsheet.write(os.path.join(p, name + '.kicad_sch'), name, title, sheets,
                             nc=('P0.08', 'VCC33') if half else ())
    inst.append({'project': name, 'path': '/%s/%s' % (ru, su['core'])})
    open(os.path.join(p, 'fp-lib-table'), 'w').write(FP)
    open(os.path.join(p, 'sym-lib-table'), 'w').write(SYM)
    open(os.path.join(p, name + '.kicad_pro'), 'w').write(
        pro.replace('"filename": "core-bar.kicad_pro"', '"filename": "%s.kicad_pro"' % name)
           .replace('"filename": "core-bar.kicad_sch"', '"filename": "%s.kicad_sch"' % name)
           .replace('"name": "core-bar"', '"name": "%s"' % name)
           .replace('"min_copper_edge_clearance": 0.3,', '"min_copper_edge_clearance": 0.2,'))
    open(os.path.join(p, name + '.kicad_dru'), 'w').write(dru_half if half else dru_bar)
json.dump(inst, open(os.path.join(D, 'core-instances.json'), 'w'), indent=1)
import subprocess
for name in PROJECTS:
    subprocess.check_call([sys.executable, os.path.join(T, 'tkl', 'core_sch.py'), os.path.join(SRC, 'core-bar', 'core.kicad_sch'),
                           os.path.join(D, name, 'core.kicad_sch'), os.path.join(D, 'core-instances.json')])
os.remove(os.path.join(D, 'core-instances.json'))
