"""Split TKL review 23 (the user's request): the corner locating hole LOC2 goes.

KiCad python:  python3.11 eco_drop_loc2.py BOARD.kicad_pcb

The PCB now sits recessed inside the printed case, whose skirt locates it (with the switches in the top plate), so the
slot pin at the corner isn't needed.  LOC1 (the round hole near the middle) stays for the bottom part's one pin.
Board-only footprint (no symbol): deleting it keeps the schematic parity.  Zones refilled.  Idempotent.
"""
import sys
import pcbnew

PCB = sys.argv[1]
b = pcbnew.LoadBoard(PCB)
f = b.FindFootprintByReference('LOC2')
if f is None:
    print(PCB, 'LOC2 already gone'); sys.exit(0)
assert f.GetFPIDAsString().split(':')[-1].startswith('LocatingHole_NPTH_Slot'), f.GetFPIDAsString()
assert f.GetAttributes() & pcbnew.FP_BOARD_ONLY, 'LOC2 has a symbol'
b.Remove(f)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(PCB)
print(PCB, 'LOC2 removed')
