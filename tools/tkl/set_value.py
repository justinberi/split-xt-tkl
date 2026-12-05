"""Change a part's value / LCSC / MPN on a routed board (same footprint): python3.11 set_value.py BOARD REF VALUE LCSC MPN"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); f = b.FindFootprintByReference(sys.argv[2]); assert f, sys.argv[2]
old = (f.GetValue(), f.GetFieldText('LCSC'))
f.SetValue(sys.argv[3]); f.SetField('LCSC', sys.argv[4]); f.SetField('MPN', sys.argv[5])
b.Save(sys.argv[1]); print('set_value %s: %s -> %s' % (sys.argv[2], old, (sys.argv[3], sys.argv[4])))
