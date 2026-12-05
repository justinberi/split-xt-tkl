"""Remove dangling track stubs / unconnected vias of the given nets, as KiCad's DRC reports them (track_dangling,
via_dangling), repeating until none are left.  python3 drop_power_stubs.py BOARD PY CLI NET [NET ...]"""
import sys, json, subprocess, os
pcb, PY, CLI = sys.argv[1:4]
nets = sys.argv[4:]
CODE = r'''
import sys, json, pcbnew
from pcbnew import FromMM, VECTOR2I
b = pcbnew.LoadBoard(sys.argv[1]); hits = json.loads(sys.argv[2]); n = 0
for t in list(b.GetTracks()):
    for net, x, y, via in hits:
        if t.GetNetname() == net and (t.GetClass() == 'PCB_VIA') == via and t.HitTest(VECTOR2I(FromMM(x), FromMM(y)), FromMM(0.01)):
            b.Remove(t); n += 1; break
b.Save(sys.argv[1]); print('REMOVED', n)
'''
total = 0
for _ in range(20):
    subprocess.run([CLI, 'pcb', 'drc', '--format', 'json', '-o', pcb + '.j', pcb], capture_output=True)
    d = json.load(open(pcb + '.j')); os.remove(pcb + '.j')
    hits = []
    for v in d['violations']:
        if v['type'] in ('track_dangling', 'via_dangling'):
            it = v['items'][0]
            net = next((n for n in nets if '[%s]' % n in it['description']), None)
            if net:
                hits.append((net, it['pos']['x'], it['pos']['y'], v['type'] == 'via_dangling'))
    if not hits:
        break
    open(pcb + '.py', 'w').write(CODE)
    r = subprocess.run([PY, pcb + '.py', pcb, json.dumps(hits)], capture_output=True, text=True); os.remove(pcb + '.py')
    k = int([l for l in r.stdout.split('\n') if l.startswith('REMOVED')][-1].split()[1]); total += k
    if k == 0:
        break
print('drop_power_stubs: removed %d items' % total)
