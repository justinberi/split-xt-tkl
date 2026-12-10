"""Split TKL: add the core bar's box (both layers, down to the bottom strip) to an incroute plan's
no-go areas, so a half's own re-routes (reroute_half.sh) reach the bar only in its bottom strip (the lanes' ends and
interface vias, bar y 37.9 .. 41.2) and never wander through the bar's routing (review 26: a ROW4 rejoin did, and boxed two ground pours in).
KiCad python (gen_tkl imports pcbnew): python3.11 bar_nogo.py SPLIT_TKL_DIR SIDE PLAN.json"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout_tkl_split as LY
from gen_tkl import OX, OY

D, side, plan = sys.argv[1:4]
Y_STRIP = 37.9                                             # bar mm: top of the strip where key routing meets the bar
dx, dy = OX[side] + LY.BARS[side] - 20.0, OY - 20.0
x0, y0, x1, y1 = 20 + dx, 20 + dy - 2.0, 20 + dx + LY.BAR_W, Y_STRIP + dy
p = json.load(open(plan))
p.setdefault('nogo', []).extend([[lay, x0, y0, x1, y1] for lay in ('F.Cu', 'B.Cu')])
json.dump(p, open(plan, 'w'), indent=1)
print('bar_nogo: %.2f..%.2f x %.2f..%.2f' % (x0, x1, y0, y1))
