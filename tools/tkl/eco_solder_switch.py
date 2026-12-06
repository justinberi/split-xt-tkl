"""Review 21: hot-swap sockets (SW_Kailh_Choc_V2_Hotswap_CPG135001S30) -> soldered Choc v2 (SW_Kailh_Choc_V2_Solder).

KiCad python:  python3.11 eco_solder_switch.py BOARD.kicad_pcb LIB.pretty
Every SWn footprint is replaced in place: same position, side, angle, reference, sheet link, pad nets by number,
'Key' field.  Value becomes PG1353 (the Kailh Choc v2 part number; the switches are hand-soldered, not in the
assembly BOM).  The new footprint keeps the socket pads' copper where the old ones were, so the routing is untouched;
checks that pads 1/2 land where the old socket pads were."""
import sys
import pcbnew
from pcbnew import ToMM

NEW = 'SW_Kailh_Choc_V2_Solder'
path, lib = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(path)
KEEP = []
n = 0
for old in list(b.GetFootprints()):
    if not (old.GetReference().startswith('SW') and 'CPG135001S30' in str(old.GetFPID().GetLibItemName())):
        continue
    new = pcbnew.FootprintLoad(lib, NEW)
    assert new is not None
    b.Add(new); KEEP.append(new)                    # flip only once it is on the board (KiCad 10 crashes otherwise)
    pos = old.GetPosition()
    new.SetPosition(pos)
    if old.IsFlipped():
        new.Flip(pos, pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    new.SetOrientation(old.GetOrientation())
    new.SetReference(old.GetReference())
    new.SetFPID(pcbnew.LIB_ID('zx66', NEW))           # FootprintLoad leaves the library nickname empty
    new.SetValue('PG1353')
    new.SetPath(old.GetPath()); new.SetSheetname(old.GetSheetname()); new.SetSheetfile(old.GetSheetfile())
    key = old.GetFieldText('Key') if old.HasField('Key') else ''
    new.SetField('Key', key)
    new.Reference().SetVisible(False)
    nets = {p.GetNumber(): p.GetNet() for p in old.Pads() if p.GetNumber()}
    for p in new.Pads():
        if p.GetNumber():
            p.SetNet(nets[p.GetNumber()])
    oldsmd = {p.GetNumber(): p.GetPosition() for p in old.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD}
    for p in new.Pads():
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.GetNumber() in oldsmd and p.GetSizeX() > pcbnew.FromMM(2):
            d = p.GetPosition() - oldsmd[p.GetNumber()]
            assert abs(d.x) < 1000 and abs(d.y) < 1000, (old.GetReference(), p.GetNumber(), ToMM(d.x), ToMM(d.y))
    new.SetLocked(old.IsLocked())
    b.Remove(old); KEEP.append(old)
    n += 1
b.Save(path)
print(path, n, 'switches ->', NEW)
