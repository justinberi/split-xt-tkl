#!/bin/bash
# Hardware/case/img/layers-left.png: KiCad renders of the left half's layers, top to bottom, with captions.
# Usage (repo root):  tools/tkl/plates/layers_img.sh KICAD_CLI PIL_PYTHON
set -e
CLI=$1; PY=$2; K=Hardware/kicad/split-tkl; R=.work/plates/render; mkdir -p $R
for spec in "top-plate:case-plates/top-plate/top-plate-left:top" "spacer:case-plates/spacer/spacer-left:top" \
            "pcb-bottom:left/left:bottom" "bottom-plate:case-plates/bottom-plate/bottom-plate-left:top"; do
  IFS=: read n p sd <<< "$spec"
  $CLI pcb render --side $sd --width 1400 --height 860 --quality basic -o $R/L-$n.png $K/$p.kicad_pcb >/dev/null 2>&1
  echo "render $n $?"
done
$PY - <<'EOF'
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageChops
R = '.work/plates/render/'
rows = [('L-top-plate', 'Top plate   FR4 1.2 mm   z 1.0 .. 2.2   switch plate, countersunk M2.5', False),
        ('L-spacer', 'Spacer   FR4   z 0 .. 1.0 (1.0), -2.8 .. -1.6 (1.2), -4.0 .. -2.8 (1.2), -5.0 .. -4.0 (1.0)', False),
        ('L-pcb-bottom', 'PCB   1.6 mm   z -1.6 .. 0   underside, mirrored; edge flush with the plates', True),
        ('L-bottom-plate', 'Bottom plate   FR4 1.0 mm   z -6.0 .. -5.0   solid, SMT-nut pads, reset pin hole', False)]
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 19)
ims = []
for n, label, mir in rows:
    im = Image.open(R + n + '.png').convert('RGB')
    if mir:
        im = ImageOps.mirror(im)
    im = im.crop(ImageChops.difference(im, Image.new('RGB', im.size, im.getpixel((2, 2)))).getbbox())
    ims.append((im.resize((1000, int(im.height * 1000 / im.width))), label))
out = Image.new('RGB', (1020, sum(i.height + 46 for i, _ in ims) + 10), 'white'); d = ImageDraw.Draw(out); y = 10
for im, label in ims:
    assert d.textlength(label, font=f) < 1000, label
    d.text((10, y), label, fill='black', font=f); y += 32; out.paste(im, (10, y)); y += im.height + 14
out.save('Hardware/case/img/layers-left.png'); print('layers-left.png', out.size)
EOF
