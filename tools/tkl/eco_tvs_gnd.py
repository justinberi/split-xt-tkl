"""Review 23 rev10-3: the VBUS TVS diodes' GND pads (D104.2, D105.2) join the GND pour solidly (they had thermal
spokes only: the surge current's path).  KiCad python:  python3.11 eco_tvs_gnd.py BOARD.kicad_pcb ...  Zones refilled.
Idempotent."""
import sys
import pcbnew
for path in sys.argv[1:]:
    b = pcbnew.LoadBoard(path); n = 0
    for r in ('D104', 'D105'):
        p = next(p for p in b.FindFootprintByReference(r).Pads() if p.GetNumber() == '2')
        assert p.GetNetname() == 'GND', (path, r, p.GetNetname())
        if p.GetLocalZoneConnection() != pcbnew.ZONE_CONNECTION_FULL:
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL); n += 1
    if n:
        b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(path)
    print(path, 'pads set solid', n)
