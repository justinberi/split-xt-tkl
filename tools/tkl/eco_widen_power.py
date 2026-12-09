"""Review 23 rev10-3: widen the 0.25 mm power necks (left VBUS between D103 / U111 and D101, LINK_SRC on both halves).

KiCad python:  python3.11 eco_widen_power.py HALF.kicad_pcb MASTER.kicad_pcb DX   (DX: left 101.2625, right 12.525)
Each 0.25 mm segment of /core/VBUS and /core/LINK_SRC in the half gets the widest of WIDTHS that keeps CLR to every
other-net track, via and pad on its layer and EDGE to the board edge (the pour refills round it); the same widths go
on the bar master's matching segments (half = master + DX in x).  Zones refilled on both.  Idempotent.
"""
import sys
import pcbnew
from pcbnew import FromMM, ToMM

HALF, MASTER, DX = sys.argv[1], sys.argv[2], float(sys.argv[3])
NETS = ('/core/VBUS', '/core/LINK_SRC')
WIDTHS = (0.5, 0.45, 0.4, 0.35, 0.3)
CLR, EDGE = 0.2, 0.35


def widen(b):
    others = [t for t in b.GetTracks()]
    pads = [p for f in b.GetFootprints() for p in f.Pads()]
    edges = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
    for f in b.GetFootprints():
        edges += [g for g in f.GraphicalItems() if g.GetLayer() == pcbnew.Edge_Cuts]
    done = {}
    for t in b.GetTracks():
        if t.GetClass() != 'PCB_TRACK' or t.GetNetname() not in NETS or ToMM(t.GetWidth()) > 0.26:
            continue
        lay = t.GetLayer(); w0 = t.GetWidth(); best = None
        for w in WIDTHS:
            t.SetWidth(FromMM(w)); sh = t.GetEffectiveShape(lay)
            bad = any(o is not t and o.GetNetCode() != t.GetNetCode() and o.IsOnLayer(lay) and sh.Collide(o.GetEffectiveShape(lay), FromMM(CLR))
                      for o in others) or \
                  any(p.GetNetCode() != t.GetNetCode() and p.IsOnLayer(lay) and sh.Collide(p.GetEffectiveShape(lay), FromMM(CLR)) for p in pads) or \
                  any(sh.Collide(e.GetEffectiveShape(), FromMM(EDGE)) for e in edges)
            if not bad:
                best = w; break
        t.SetWidth(FromMM(best) if best else w0)
        if best:
            k = (round(ToMM(t.GetStart().x), 4), round(ToMM(t.GetStart().y), 4), round(ToMM(t.GetEnd().x), 4), round(ToMM(t.GetEnd().y), 4), lay)
            done[k] = best
    return done


def fill_save(b, path):
    b.BuildConnectivity()
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(path)


h = pcbnew.LoadBoard(HALF)
done = widen(h)
fill_save(h, HALF)
m = pcbnew.LoadBoard(MASTER); n = 0
hw = [(ToMM(t.GetStart().x), ToMM(t.GetStart().y), ToMM(t.GetEnd().x), ToMM(t.GetEnd().y), t.GetLayer(), ToMM(t.GetWidth()))
      for t in h.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetNetname() in NETS]
for t in m.GetTracks():                                 # the master takes the half's widths, segment by segment
    if t.GetClass() != 'PCB_TRACK' or t.GetNetname() not in NETS:
        continue
    q = (ToMM(t.GetStart().x) + DX, ToMM(t.GetStart().y), ToMM(t.GetEnd().x) + DX, ToMM(t.GetEnd().y))
    hit = [s for s in hw if s[4] == t.GetLayer() and max(abs(s[i] - q[i]) for i in range(4)) < 0.003]
    if len(hit) == 1 and abs(ToMM(t.GetWidth()) - hit[0][5]) > 1e-4:
        t.SetWidth(FromMM(hit[0][5])); n += 1
fill_save(m, MASTER)
from collections import Counter
print(HALF, 'widened', len(done), dict(Counter(done.values())), 'master matched', n)
