"""Readable close-up of one copper layer around a point, for hand ECOs.

Two steps (KiCad's python has no PIL):
  KiCad python:   python3.11 zoom_png.py dump BOARD.kicad_pcb LAYER CX CY R OUT.json      (board mm)
  python + PIL:   python zoom_png.py draw OUT.json OUT.png [PX_PER_MM=60]
Pads (that layer), tracks, vias and board edges inside the square CX +- R; every item is coloured by net and pads are
labelled REF.PIN NET.  A 0.5 mm grid with board-mm labels helps read coordinates off the picture.
"""
import sys, json


def dump(path, layer, cx, cy, R, out):
    import pcbnew
    from pcbnew import ToMM
    b = pcbnew.LoadBoard(path)
    L = b.GetLayerID(layer)
    inwin = lambda x, y: abs(x - cx) <= R + 1 and abs(y - cy) <= R + 1
    items = []
    for f in b.GetFootprints():
        for p in f.Pads():
            if not p.IsOnLayer(L):
                continue
            q = p.GetPosition()
            if not inwin(ToMM(q.x), ToMM(q.y)):
                continue
            poly = pcbnew.SHAPE_POLY_SET()
            p.TransformShapeToPolygon(poly, L, 0, pcbnew.FromMM(0.01), pcbnew.ERROR_INSIDE)
            o = poly.Outline(0)
            items.append(dict(k='pad', net=p.GetNetname().replace('/core/', '').replace('/keys/', ''),
                              lab='%s.%s' % (f.GetReference(), p.GetNumber()), c=[ToMM(q.x), ToMM(q.y)],
                              pts=[[ToMM(o.CPoint(i).x), ToMM(o.CPoint(i).y)] for i in range(o.PointCount())]))
    for t in b.GetTracks():
        n = t.GetNetname().replace('/core/', '').replace('/keys/', '')
        if t.GetClass() == 'PCB_VIA':
            q = t.GetPosition()
            if inwin(ToMM(q.x), ToMM(q.y)):
                items.append(dict(k='via', net=n, c=[ToMM(q.x), ToMM(q.y)], d=ToMM(t.GetWidth(pcbnew.F_Cu))))
        elif t.GetLayer() == L:
            a, z = t.GetStart(), t.GetEnd()
            if inwin(ToMM(a.x), ToMM(a.y)) or inwin(ToMM(z.x), ToMM(z.y)):
                items.append(dict(k='trk', net=n, a=[ToMM(a.x), ToMM(a.y)], z=[ToMM(z.x), ToMM(z.y)], w=ToMM(t.GetWidth())))
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            items.append(dict(k='edge', a=[ToMM(d.GetStart().x), ToMM(d.GetStart().y)], z=[ToMM(d.GetEnd().x), ToMM(d.GetEnd().y)]))
    json.dump(dict(cx=cx, cy=cy, R=R, layer=layer, items=items), open(out, 'w'))


def draw(js, png, S=60.0):
    from PIL import Image, ImageDraw
    import hashlib
    d = json.load(open(js))
    cx, cy, R = d['cx'], d['cy'], d['R']
    W = int(2 * R * S)
    im = Image.new('RGB', (W, W), (250, 250, 248))
    g = ImageDraw.Draw(im)
    P = lambda x, y: ((x - cx + R) * S, (y - cy + R) * S)
    k = 0.5
    import math
    x = math.floor((cx - R) / k) * k
    while x <= cx + R:
        g.line([P(x, cy - R), P(x, cy + R)], fill=(225, 225, 225) if abs(x / 1.0 - round(x)) > 1e-6 else (200, 200, 200))
        if abs(x - round(x)) < 1e-6:
            g.text(P(x + 0.03, cy - R + 0.05), '%g' % x, fill=(120, 120, 120))
        x += k
    y = math.floor((cy - R) / k) * k
    while y <= cy + R:
        g.line([P(cx - R, y), P(cx + R, y)], fill=(225, 225, 225) if abs(y - round(y)) > 1e-6 else (200, 200, 200))
        if abs(y - round(y)) < 1e-6:
            g.text(P(cx - R + 0.05, y + 0.03), '%g' % y, fill=(120, 120, 120))
        y += k
    col = {}

    def C(n, a=255):
        if n in ('GND',):
            return (90, 140, 90)
        if n not in col:
            h = hashlib.md5(n.encode()).digest()
            col[n] = (60 + h[0] % 160, 60 + h[1] % 160, 60 + h[2] % 160)
        return col[n]
    for it in d['items']:
        if it['k'] == 'edge':
            g.line([P(*it['a']), P(*it['z'])], fill=(230, 180, 0), width=3)
    for it in d['items']:
        if it['k'] == 'pad':
            g.polygon([P(*p) for p in it['pts']], fill=C(it['net']), outline=(0, 0, 0))
    for it in d['items']:
        if it['k'] == 'trk':
            w = max(1, int(it['w'] * S))
            g.line([P(*it['a']), P(*it['z'])], fill=C(it['net']), width=w)
            for e in (it['a'], it['z']):
                (ex, ey) = P(*e)
                g.ellipse([ex - w / 2, ey - w / 2, ex + w / 2, ey + w / 2], fill=C(it['net']))
    for it in d['items']:
        if it['k'] == 'via':
            (vx, vy) = P(*it['c']); r = it['d'] / 2 * S
            g.ellipse([vx - r, vy - r, vx + r, vy + r], fill=C(it['net']), outline=(0, 0, 0))
            g.ellipse([vx - r / 2, vy - r / 2, vx + r / 2, vy + r / 2], fill=(250, 250, 248))
    seen = set()
    for it in d['items']:
        if it['k'] in ('pad', 'via', 'trk'):
            if it['k'] == 'trk':
                (tx, ty) = P((it['a'][0] + it['z'][0]) / 2, (it['a'][1] + it['z'][1]) / 2)
                key = (it['net'], round(tx / 40), round(ty / 40))
                if key in seen:
                    continue
                seen.add(key)
                g.text((tx + 2, ty + 2), it['net'], fill=(0, 0, 0))
            elif it['k'] == 'pad':
                (tx, ty) = P(*it['c'])
                g.text((tx - 20, ty - 6), '%s %s' % (it['lab'], it['net'][:10]), fill=(0, 0, 0))
            else:
                (tx, ty) = P(*it['c'])
                g.text((tx + 6, ty - 14), it['net'][:10], fill=(0, 0, 160))
    im.save(png)


if sys.argv[1] == 'dump':
    dump(sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6]), sys.argv[7])
else:
    draw(sys.argv[2], sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else 60.0)
