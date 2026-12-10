"""Split TKL review 26, the halves (after refresh_half.sh, before reroute_half.sh): the one key-side join the new bar
leaves no way to.  Right half: ROW4's interface via (half x 89.025) was reached from above, through the old bar's free
space; the S3 bar fills it, and from below COL3's run from its own via (x 88.025) crossed under it.  So ROW4 gets a
locked B.Cu stub straight down from its via into the free corridor between COL4 and the VCC_RGB trunk (to y 46.0),
COL3's unlocked copper by the via goes (rerouted around the stub), and so does any ROW4 copper of the half's own left
above y 76 (an earlier rejoin through the bar).  OLD_HALF (the half before the S3 change, git 57c6fac): its ROW4 run
from the key matrix up to y 44.5 (clear then, trimmed as dangling once its bar end went) comes back, so the router
only has the short gap along the bar's foot to close; locked, so the runs that took its place since give way.  Left half: nothing.
--join (after reroute_half.sh): ROW4's last gap, from the old run's top to the stub's foot, as one explicit incroute
pair (the ratsnest pairs it with U101's pad 18 instead, nearer but walled off by the interface vias); run
reroute_half.sh again afterwards (trim, ground rescue).
KiCad python: python3.11 eco_s3_halves.py SPLIT_TKL_DIR SIDE [OLD_HALF.kicad_pcb | --join]"""
import sys, os
import pcbnew
from pcbnew import FromMM, ToMM

D, side = sys.argv[1:3]
if side != 'right':
    print('eco_s3_halves: nothing on the', side); sys.exit()
B = os.path.join(D, side, '%s.kicad_pcb' % side)
b = pcbnew.LoadBoard(B)
VX, VY, Y_END = 89.025, 41.2, 46.0
TOP = (71.1375, 45.2625, 73.7, 47.825)                   # the old run's top track (F.Cu)
if sys.argv[3:] == ['--join']:
    import json, subprocess, tempfile
    tk = lambda t: t.GetClass() == 'PCB_TRACK' and t.GetNetname() == 'ROW4'
    stub = [t for t in b.GetTracks() if tk(t) and abs(ToMM(t.GetStart().x) - VX) < 0.01 and abs(ToMM(t.GetEnd().y) - Y_END) < 0.01]
    top = [t for t in b.GetTracks() if tk(t) and all(abs(a - c) < 0.01 for a, c in zip(
        (ToMM(t.GetStart().x), ToMM(t.GetStart().y), ToMM(t.GetEnd().x), ToMM(t.GetEnd().y)), TOP))]
    assert len(stub) == 1 and len(top) == 1, (len(stub), len(top))
    T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    plan = tempfile.mktemp(suffix='.json')
    json.dump({'rip': [], 'route': [], 'connect': {}, 'width': {},
               'pairs': [['ROW4', top[0].m_Uuid.AsString(), stub[0].m_Uuid.AsString()]]}, open(plan, 'w'))
    for cmd in ([sys.executable, os.path.join(T, 'add_nogo.py'), B, plan],
                [sys.executable, os.path.join(T, 'tkl', 'bar_nogo.py'), D, side, plan],
                [sys.executable, os.path.join(T, 'incroute.py'), B, plan, B]):
        r = subprocess.run(cmd, capture_output=True, text=True,
                           env=dict(os.environ, GR_GRID='0.0625', GR_EDGE='0.3', GR_CLR='0.165', GR_MAXEXP='3000000'))
        print(''.join(l + '\n' for l in (r.stdout + r.stderr).splitlines() if 'FAIL' in l or 'incremental' in l), end='')
    os.remove(plan)
    b = pcbnew.LoadBoard(B)                               # the old run's lock has done its job: unlocked, so the
    n = 0                                                 # clean-up may trim what of it now hangs
    for t in b.GetTracks():
        ps = [t.GetPosition()] if t.GetClass() == 'PCB_VIA' else [t.GetStart(), t.GetEnd()]
        if t.GetNetname() == 'ROW4' and t.IsLocked() and all(44.5 < ToMM(p.y) < 101.5 for p in ps):
            t.SetLocked(False); n += 1
    b.Save(B)
    print('eco_s3_halves: ROW4 joined; %d items of the old run unlocked' % n)
    sys.exit()
via = [v for v in b.GetTracks() if v.GetClass() == 'PCB_VIA' and abs(ToMM(v.GetPosition().x) - VX) < 0.01
       and abs(ToMM(v.GetPosition().y) - VY) < 0.01]
assert len(via) == 1 and via[0].GetNetname() == 'ROW4', [v.GetNetname() for v in via]
row4 = via[0].GetNet()
has_stub = any(t.GetClass() == 'PCB_TRACK' and t.IsLocked() and t.GetNetname() == 'ROW4' and abs(ToMM(t.GetStart().x) - VX) < 0.01
       and abs(ToMM(t.GetEnd().y) - Y_END) < 0.01 for t in b.GetTracks())
if has_stub and len(sys.argv) <= 3:
    print('eco_s3_halves: already done'); sys.exit()
gone = []
for t in b.GetTracks():
    if t.IsLocked():
        continue
    ps = [t.GetPosition()] if t.GetClass() == 'PCB_VIA' else [t.GetStart(), t.GetEnd()]
    if t.GetNetname() == 'COL3' and all(86 < ToMM(p.x) < 92 and 41 < ToMM(p.y) < 44.5 for p in ps):
        gone.append(t)
    elif t.GetNetname() == 'ROW4' and all(32 < ToMM(p.x) < 125 and ToMM(p.y) < 76 for p in ps) \
            and not (ToMM(ps[0].y) < 41.3 and ToMM(ps[-1].y) < 41.3):     # (the bar's own lane stays: it is locked anyway)
        gone.append(t)
for t in gone:
    b.Remove(t)
back = 0
if len(sys.argv) > 3:                                     # the old ROW4 run below the bar
    have = {(t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetLayer()) if t.GetClass() == 'PCB_TRACK'
            else (t.GetPosition().x, t.GetPosition().y) for t in b.GetTracks() if t.GetNetname() == 'ROW4'}
    for o in pcbnew.LoadBoard(sys.argv[3]).GetTracks():
        if o.GetNetname() != 'ROW4':
            continue
        ps = [o.GetPosition()] if o.GetClass() == 'PCB_VIA' else [o.GetStart(), o.GetEnd()]
        if not all(44.5 < ToMM(p.y) < 101.5 for p in ps):
            continue
        k = (o.GetStart().x, o.GetStart().y, o.GetEnd().x, o.GetEnd().y, o.GetLayer()) if o.GetClass() == 'PCB_TRACK' \
            else (o.GetPosition().x, o.GetPosition().y)
        if k in have:
            continue
        if o.GetClass() == 'PCB_VIA':
            n = pcbnew.PCB_VIA(b); n.SetPosition(o.GetPosition()); n.SetWidth(o.GetWidth(pcbnew.F_Cu)); n.SetDrill(o.GetDrill())
        else:
            n = pcbnew.PCB_TRACK(b); n.SetLayer(o.GetLayer()); n.SetWidth(o.GetWidth()); n.SetStart(o.GetStart()); n.SetEnd(o.GetEnd())
        n.SetNet(row4); n.SetLocked(True); b.Add(n); back += 1      # locked: what crosses it now gives way
if not has_stub:
    t = pcbnew.PCB_TRACK(b); t.SetLayer(pcbnew.B_Cu); t.SetWidth(FromMM(0.254)); t.SetNet(row4)
    t.SetStart(pcbnew.VECTOR2I(FromMM(VX), FromMM(VY))); t.SetEnd(pcbnew.VECTOR2I(FromMM(VX), FromMM(Y_END)))
    t.SetLocked(True); b.Add(t)
b.Save(B)
print('eco_s3_halves: right ROW4 stub down from its via; %d items of COL3 / ROW4 out; %d of the old ROW4 run back' % (len(gone), back))
