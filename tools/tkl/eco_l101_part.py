"""Review 26 stock check: L101 (the boost inductor) Sunlord WPN252012H1R0MT (C98348) -> WPN252012E1R0MT (C370610).

python3 eco_l101_part.py FILE...   (core sheets and boards: the LCSC / MPN fields)

C98348 was gone from LCSC ("part not found") and at 0 in JLC's assembly stock on 2026-12-10; C370610 had 5647 at
JLC.  Same Sunlord 2.5 x 2.0 x 1.2 mm 1008 body and footprint, 1 uH +-20 %, rated 3.5 A (was 3 A), Isat 5 A (was 4.2 A),
DCR 37 mOhm (was 54): every figure the TPS61023 cell needs is equal or better (its switch current limit is 3.7 A
typical).  Idempotent.
"""
import sys
for p in sys.argv[1:]:
    s = open(p).read()
    n = s.count('"C98348"') + s.count('"WPN252012H1R0MT"')
    s = s.replace('"C98348"', '"C370610"').replace('"WPN252012H1R0MT"', '"WPN252012E1R0MT"')
    open(p, 'w').write(s)
    print(p, n, 'fields')
