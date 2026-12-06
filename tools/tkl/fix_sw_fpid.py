"""Review 21 one-off: switches placed by the first eco_solder_switch.py run lack the 'zx66' library nickname.
python3.11 fix_sw_fpid.py BOARD.kicad_pcb"""
import sys
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); n = 0
for f in b.GetFootprints():
    if str(f.GetFPID().GetLibItemName()) == 'SW_Kailh_Choc_V2_Solder':
        f.SetFPID(pcbnew.LIB_ID('zx66', 'SW_Kailh_Choc_V2_Solder')); n += 1
b.Save(sys.argv[1]); print(sys.argv[1], n, 'switch FPIDs set')
