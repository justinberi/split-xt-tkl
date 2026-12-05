"""Move a footprint (bar mm): python3.11 move_fp.py BOARD REF X Y ANGLE"""
import sys, pcbnew
from pcbnew import FromMM
b = pcbnew.LoadBoard(sys.argv[1]); f = b.FindFootprintByReference(sys.argv[2])
f.SetPosition(pcbnew.VECTOR2I(FromMM(float(sys.argv[3]) + 20), FromMM(float(sys.argv[4]) + 20)))
f.SetOrientationDegrees(float(sys.argv[5]))
b.Save(sys.argv[1])
print(sys.argv[2], [(p.GetNumber(), round(pcbnew.ToMM(p.GetPosition().x) - 20, 2), round(pcbnew.ToMM(p.GetPosition().y) - 20, 2)) for p in f.Pads()])
