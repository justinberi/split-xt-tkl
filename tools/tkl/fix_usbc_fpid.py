"""Review 21 one-off: J101/J102 placed by the first eco_usbc_mid.py runs lack the 'zx66core' library nickname and keep
the library's Description; set both as the schematic has them.  python3.11 fix_usbc_fpid.py BOARD.kicad_pcb"""
import sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
for r in ('J101', 'J102'):
    f = b.FindFootprintByReference(r)
    f.SetFPID(pcbnew.LIB_ID('zx66core', 'USB-C-SMD_TYPE-C-16P-CB1.6-073'))
    f.SetField('Description', '')                 # the schematic's (empty)
b.Save(sys.argv[1])
