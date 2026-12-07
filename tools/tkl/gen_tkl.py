"""Split TKL halves (Kailh Choc v2, per-key SK6812MINI-E) from tools/layout_tkl_split.py, with the routed core bar.

KiCad python:  python3.11 gen_tkl.py SPLIT_TKL_DIR PROTO_BOARD.kicad_pcb
   SPLIT_TKL_DIR/core-bar-{left,right}/core-bar-*.kicad_pcb must be routed (bar_build.sh).
   PROTO_BOARD: a choc-v2-integrated half; its switch / LED / diode / stabilizer / cap / hole footprints are the
   prototypes (they carry the review fixes: LED polarity mark, socket geometry, 3D models).
Writes SPLIT_TKL_DIR/gen/{left,right}.kicad_pcb and gen/manifest.json (keys sheet input, matrix map for firmware).

* Board coordinates: layout mm + (OX[side], OY).  Each half starts at x = 20 mm.
* Matrix: 6 rows x 8 columns per half (ROW5 = the module's P0.04).  Matrix row = the physical row, except the
  keys listed in ROW5_KEYS; columns in left-to-right order within each matrix row.
* Keys whose east cell edge is the left half's split edge are turned 180 deg (the socket's east pad would
  otherwise reach 0.25 mm past the cell edge); keys >= 2 u turn 90 deg for the stabilizer slots (as before).
* Split edge: LY.WALL (1 mm) inside the half-pitch line, room for the case's split-edge wall whose outer face is on
  that line (cased halves still join with the grid unbroken).  Diodes sit at DIODE_OFFSET, on the side of each key
  away from the split edge (the 180 deg keys on the left half carry theirs west, the right half's keys theirs east).
* LED chain (serpentine by rows) starts at the bar's RGB_OUT interface via end of the first row.
* Battery: on the top side in the bar strip (layout BATT), drawn on F.SilkS + User.2; no parts on the top side.
"""
import sys, os, math, json, uuid
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, T)
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM, EDA_ANGLE, DEGREES_T
import layout_tkl_split as LY
import hole_keepouts
import place_bar, rootsheet

U = LY.U
NS = uuid.UUID('7d0f4c5e-1a2b-4c3d-9e8f-0a1b2c3d4e5f')
OY = 20.0
OX = {'left': 20.0, 'right': 20.0 - min(x for x, y in LY.SP)}
# review 19: M2 and Esc swapped labels only, so the key at x=2 (now Esc) keeps ROW5 COL5 and M2 (x=1) keeps ROW0 COL0
ROW5_KEYS = {'left': ['M1', 'F1', 'F2', 'F3', 'F4', 'Esc'],
             'right': ['Ins', 'ScrLk', 'Home', 'End', 'Pause', 'PgUp', 'PgDn', '→']}
CHAIN = {'left': [(0, 'rl'), (1, 'lr'), (2, 'rl'), (3, 'lr'), (4, 'rl')],
         'right': [(0, 'lr'), (1, 'rl'), (2, 'lr'), (3, 'rl'), (4, 'lr')]}
SW_PADS_TOP = {'1': (-3.5, -6.0), '2': (8.5, -3.8)}
LED_OFFSET = (0.0, 4.7)
DIODE_OFFSET = (7.4, 1.0)   # below socket pad 2: on the side of the key away from the split edge on both halves
LED_PADS_TOP = {'1': (-2.946, -0.825), '2': (-2.946, 0.826), '3': (2.946, 0.826), '4': (2.946, -0.825)}
STAB_ROT = 90
KEYS_SHEET = rootsheet.sheet_uuid(None, 'keys')
SW_FIELDS = {}             # review 21: hand-soldered Kailh PG1353 (Choc v2), not in the assembly BOM
LED_FIELDS = {'LCSC': 'C5149201', 'MPN': 'SK6812MINI-E', 'Manufacturer': 'OPSCO Optoelectronics'}
# hand placements found in review pass 6 (board mm, angle): the search spot boxed C14's GND pad into a pocket of
# matrix tracks on both layers, cut off from the ground pour
LED_CAP_FIX = {('left', 'C14'): (165.19, 53.4, 90.0)}
LED_CAP_FIELDS = {'LCSC': 'C14663', 'MPN': 'CC0603KRX7R9BB104', 'Manufacturer': 'YAGEO'}
D_FIELDS = {'LCSC': 'C81598', 'MPN': '1N4148W', 'Manufacturer': 'ST(Semtech)'}
HOLE_TARGETS = 5           # mounting holes per half from the targets (+ the fixed strip holes: 7)


def uid(*a):
    return str(uuid.uuid5(NS, '|'.join(map(str, a))))


def V(x, y):
    return VECTOR2I(FromMM(x), FromMM(y))


def rot(x, y, a):
    r = math.radians(a)
    c, s = math.cos(r), math.sin(r)
    return (x * c + y * s, -x * s + y * c)


def canon(fp):
    """a placed footprint -> prototype (front side, orientation 0, at the origin, fresh uuids)"""
    c = pcbnew.FOOTPRINT(fp)
    if c.IsFlipped():
        c.Flip(c.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    c.SetOrientationDegrees(0)
    c.SetPosition(V(0, 0))
    for p in c.Pads():
        p.SetNetCode(0)
    return c


def renew_uuids(fp):
    fp.ResetUuidDirect()
    for p in fp.Pads():
        p.ResetUuidDirect()
    for g in fp.GraphicalItems():
        g.ResetUuidDirect()
    for f in fp.GetFields():
        f.ResetUuidDirect()


def keys_of(side):
    """the side's keys, plus its retired keys (LY.GHOSTS, ghost=True: numbered and given a matrix slot, not placed)"""
    out = []
    for x, r, w, lab in LY.K:
        s = LY.SPLIT[r]
        left = x + w <= s + 1e-9
        if (side == 'left') == left:
            out.append(dict(label=lab, row=r, x=x, w=w))
    for x, r, w, lab in getattr(LY, 'GHOSTS', []):
        if (side == 'left') == (x + w <= LY.SPLIT[r] + 1e-9):
            out.append(dict(label=lab, row=r, x=x, w=w, ghost=True))
    return out


class Gen:
    def __init__(self, side, proto_board, tkl_dir):
        self.side = side
        self.dir = tkl_dir
        self.b = pcbnew.BOARD()
        self.nets = {}
        self.symbols = []
        self.pfx = '/' + KEYS_SHEET + '/'
        pb = pcbnew.LoadBoard(proto_board)
        get = lambda r: canon(pb.FindFootprintByReference(r))
        self.proto = dict(SW=get('SW1'), LED=get('LED28'), D=get('D1'), K=get('K1'), ST=get('ST30'),
                          C10=get('C1'), C1=get('C2'), H=get('H1'), FID=get('FID1'))
        # review 21: switches soldered (no hot-swap socket, for a lower case): the library footprint replaces the
        # prototype's socket; it keeps the socket pads' copper, so pad positions and routing are unchanged
        self.proto['SW'] = pcbnew.FootprintLoad(os.path.join(tkl_dir, 'lib', 'zx66.pretty'), 'SW_Kailh_Choc_V2_Solder')
        assert self.proto['SW'] is not None
        self.proto['SW'].SetFPID(pcbnew.LIB_ID('zx66', 'SW_Kailh_Choc_V2_Solder'))
        # review 20: the prototype's plate cut-out is Choc v1's 13.8 mm; the Choc v2 (Kailh PG1353) housing is
        # 13.95 +/- 0.05 mm, so the cut-out is 14.0 mm (Eco2.User only: no fab output changes)
        for g in self.proto['K'].GraphicalItems():
            if g.GetLayer() == pcbnew.Eco2_User:
                for get_, set_ in ((g.GetStart, g.SetStart), (g.GetEnd, g.SetEnd)):
                    v = get_(); set_(pcbnew.VECTOR2I(round(v.x * 7.0 / 6.9), round(v.y * 7.0 / 6.9)))
        self.proto['K'].SetLibDescription('Switch body 3D model + 14.0 mm plate cut-out (Eco2.User; Kailh PG1353 housing 13.95 +/- 0.05 mm). Not a PCB part.')
        self.ox = OX[side]

    def X(self, mm):
        return round(mm + self.ox, 4)

    def Y(self, mm):
        return round(mm + OY, 4)

    def net(self, name):
        if not name:
            return None
        if name not in self.nets:
            n = pcbnew.NETINFO_ITEM(self.b, name); self.b.Add(n); self.nets[name] = n
        return self.nets[name]

    def place(self, proto, ref, x, y, ang, flip=True, value=None, nets=None, fields=None, path=True):
        fp = pcbnew.FOOTPRINT(proto)
        renew_uuids(fp)
        self.b.Add(fp)
        fp.SetReference(ref)
        if value:
            fp.SetValue(value)
        if flip:
            fp.Flip(V(0, 0), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientation(EDA_ANGLE(float(ang), DEGREES_T))
        fp.SetPosition(V(x, y))
        for pad in fp.Pads():
            n = (nets or {}).get(pad.GetNumber())
            if n:
                pad.SetNet(self.net(n))
        for k, v in (fields or {}).items():
            fp.SetField(k, v)
        for f in fp.GetFields():
            if f.GetName() not in ('Reference',):
                f.SetVisible(False)
        fp.SetPath(pcbnew.KIID_PATH(self.pfx + uid(self.side, 'sym', ref)) if path else pcbnew.KIID_PATH())
        return fp

    # ------------------------------------------------------------------ matrix
    def matrix(self, keys):
        r5 = ROW5_KEYS[self.side]
        for k in keys:
            k['mrow'] = 5 if k['label'] in r5 else k['row']
        rows = {}
        for k in keys:
            rows.setdefault(k['mrow'], []).append(k)
        for r, ks in rows.items():
            assert len(ks) <= 8, (self.side, 'matrix row', r, len(ks))
            for c, k in enumerate(sorted(ks, key=lambda k: (k['x'] + k['w'] / 2, k['row']))):
                k['mcol'] = c
        assert len({(k['mrow'], k['mcol']) for k in keys}) == len(keys)

    def build(self):
        b = self.b
        b.GetDesignSettings().SetBoardThickness(FromMM(1.6))
        side = self.side
        keys = keys_of(side)
        self.matrix(keys)
        split_x = {r: LY.X(LY.SPLIT[r]) for r in LY.ROWS}
        # LED chain order
        order = []
        for r, d in CHAIN[side]:
            row = sorted([k for k in keys if k['row'] == r], key=lambda k: k['x'], reverse=(d == 'rl'))
            order += [(k, d) for k in row]
        self.keyinfo = []
        for i, (k, d) in enumerate(order):
            k['chain'], k['dir'] = i, d
        # a key's DOUT goes to the next placed key's DIN (a retired key's DIN net disappears)
        nxt = {}
        for i in range(len(order)):
            j = i + 1
            while j < len(order) and order[j][0].get('ghost'):
                j += 1
            nxt[i] = 'LED_D%d' % j if j < len(order) else None
        n = 0
        self.ghostinfo = []
        for k in sorted(keys, key=lambda k: (k['row'], k['x'])):
            n += 1
            if k.get('ghost'):
                self.ghostinfo.append(dict(n=n, label=k['label'], row=k['row'], u=k['x'], mrow=k['mrow'], mcol=k['mcol'], ghost=True))
                continue
            kx, ky = self.X(LY.X(k['x'] + k['w'] / 2)), self.Y(LY.Yk(k['row']) + U / 2)
            stab = k['w'] >= 2
            east_split = side == 'left' and abs(LY.X(k['x'] + k['w']) - split_x[k['row']]) < 1e-6
            west_split = side == 'right' and abs(LY.X(k['x']) - split_x[k['row']]) < 1e-6
            # stab keys: 90; the right half's split-edge stab key (Space) turns the other way (270), its socket pad away
            # from the split edge (review 10: it landed on the then row-3/row-4 step corner; kept since review 16)
            krot = ((STAB_ROT + 180) % 360 if west_split else STAB_ROT) if stab else (180 if east_split else 0)
            colnet, rownet, swnet = 'COL%d' % k['mcol'], 'ROW%d' % k['mrow'], 'SW%d_D' % n
            i, d = k['chain'], k['dir']
            # the first placed key takes RGB_OUT (a retired key at the chain start would otherwise leave it undriven)
            din = 'RGB_OUT' if all(order[j][0].get('ghost') for j in range(i)) else 'LED_D%d' % i
            dout = nxt[i]
            self.place(self.proto['SW'], 'SW%d' % n, kx, ky, krot, value='PG1353', nets={'1': colnet, '2': swnet},
                       fields=dict(SW_FIELDS, Key=k['label']))
            lx, ly = rot(*LED_OFFSET, krot)
            lrot = krot + (180 if d == 'lr' else 0)
            self.place(self.proto['LED'], 'LED%d' % n, kx + lx, ky + ly, lrot, value='SK6812MINI-E',
                       nets={'1': 'VCC_RGB', '2': dout, '3': 'GND', '4': din}, fields=LED_FIELDS)
            dx, dy = rot(*DIODE_OFFSET, krot)
            self.place(self.proto['D'], 'D%d' % n, kx + dx, ky + dy, 90 + krot, value='1N4148W',
                       nets={'1': rownet, '2': swnet}, fields=D_FIELDS)
            self.place(self.proto['K'], 'K%d' % n, kx, ky, krot, flip=False, value=k['label'], path=False)
            if stab:
                # the stabilizer is flipped (180 deg about the switch centre, stems stay on the key's centre line) when
                # its housing slot would cross the PCB edge (reviews 11-15: the right Space, past the row-3/row-4 split
                # step; since review 16 rows 3 and 4 split at the same x and no stabilizer flips)
                pcb = LY.LEFT_PCB if side == 'left' else LY.RIGHT_PCB
                for srot in (0, 180):
                    st = self.place(self.proto['ST'], 'ST%d' % n, kx, ky, srot, flip=False, value='Stab_%gu' % k['w'], path=False)
                    cut = [g.GetBoundingBox() for g in st.GraphicalItems() if g.GetLayer() == pcbnew.Edge_Cuts]
                    pts = [(pcbnew.ToMM(x_) - self.ox, pcbnew.ToMM(y_) - self.Y(0)) for bb in cut
                           for x_ in (bb.GetLeft(), bb.GetRight()) for y_ in (bb.GetTop(), bb.GetBottom())]
                    m = 0.3      # cut-out kept 0.3 mm inside the outline
                    if all(LY._inside(pcb, x_ + sx, y_ + sy) for x_, y_ in pts for sx in (-m, m) for sy in (-m, m)):
                        break
                    self.b.Remove(st)
                else:
                    raise SystemExit('ST%d (%s): stabilizer cut-out leaves the board either way' % (n, k['label']))
                k['stab_rot'] = srot
            info = dict(n=n, label=k['label'], row=k['row'], mrow=k['mrow'], mcol=k['mcol'], x=kx, y=ky, w=k['w'], u=k['x'],
                        rot=krot, stab=stab, stab_rot=k.get('stab_rot'), din=din, dout=dout, chain=i, chain_dir=d, col=colnet, rownet=rownet)
            self.keyinfo.append(info)
            self.symbols.append(('SW%d' % n, 'SW', k['label'], {'1': colnet, '2': swnet}, dict(SW_FIELDS, Key=k['label'])))
            self.symbols.append(('D%d' % n, 'D', '1N4148W', {'1': rownet, '2': swnet}, D_FIELDS))
            self.symbols.append(('LED%d' % n, 'LED', 'SK6812MINI-E', {'1': 'VCC_RGB', '2': dout, '3': 'GND', '4': din}, LED_FIELDS))
        self.check_conventions()
        self.outline()
        bx = self.X(LY.BARS[side])
        self.bar_fps = place_bar.place(b, os.path.join(self.dir, 'core-bar-%s' % side, 'core-bar-%s.kicad_pcb' % side), bx, self.Y(0))
        self.avoid = [(bx - 0.5, self.Y(0) - 1.0, bx + LY.BAR_W + 0.5, self.Y(LY.BAR_H) + 0.4)]
        self.battery()
        self.add_caps()
        self.add_holes()
        self.add_fiducials()
        self.keycaps()
        self.title()
        return b

    def check_conventions(self):
        b = self.b
        for ki in self.keyinfo:
            fp = b.FindFootprintByReference('SW%d' % ki['n'])
            p = fp.FindPadByNumber('2').GetPosition()
            ex = rot(*SW_PADS_TOP['2'], ki['rot'])
            assert abs(ToMM(p.x) - (ki['x'] + ex[0])) < 1e-3 and abs(ToMM(p.y) - (ki['y'] + ex[1])) < 1e-3, ('switch', ki['label'])
            fp = b.FindFootprintByReference('LED%d' % ki['n'])
            lrot = ki['rot'] + (180 if ki['chain_dir'] == 'lr' else 0)
            lo = rot(*LED_OFFSET, ki['rot'])
            for pp in fp.Pads():
                ex = rot(*LED_PADS_TOP[pp.GetNumber()], lrot)
                q = pp.GetPosition()
                assert abs(ToMM(q.x) - (ki['x'] + lo[0] + ex[0])) < 1e-3 and abs(ToMM(q.y) - (ki['y'] + lo[1] + ex[1])) < 1e-3, ('LED', ki['label'])
            fp = b.FindFootprintByReference('D%d' % ki['n'])
            pk, pa = fp.FindPadByNumber('1').GetPosition(), fp.FindPadByNumber('2').GetPosition()
            sy = rot(0, 1, ki['rot'])
            dvec = ((ToMM(pk.x) - ToMM(pa.x)), (ToMM(pk.y) - ToMM(pa.y)))
            ln = math.hypot(*dvec)
            assert abs(dvec[0] / ln - sy[0]) < 1e-2 and abs(dvec[1] / ln - sy[1]) < 1e-2, ('diode', ki['label'])
            do = rot(*DIODE_OFFSET, ki['rot']); c = fp.GetPosition()
            assert abs(ToMM(c.x) - ki['x'] - do[0]) < 1e-3 and abs(ToMM(c.y) - ki['y'] - do[1]) < 1e-3, ('diode spot', ki['label'])

    # ------------------------------------------------------------------ outline
    def outline(self):
        pts = LY.LEFT_PCB if self.side == 'left' else LY.RIGHT_PCB      # split edge LY.WALL inside the half-pitch line
        rnd = set()
        xs = [x for x, y in pts]
        outer = min(xs) if self.side == 'left' else max(xs)
        # outer corners rounded r 3; review 21: the battery pocket's inner corners r 1 (LY.POCKET_R)
        pocket = lambda x, y: abs(y - LY.POCKET_D) < 1e-6 and min(abs(x - v) for v in LY.BATT[self.side]) < 1e-6
        P = [(self.X(x), self.Y(y), 3.0 if abs(x - outer) < 1e-6 else (LY.POCKET_R if pocket(x, y) else 0)) for x, y in pts]
        segs = []
        n = len(P)
        for i in range(n):
            x, y, rad = P[i]
            if not rad:
                segs.append(('P', (x, y)))
                continue
            a, c = P[i - 1], P[(i + 1) % n]
            da = (a[0] - x, a[1] - y); la = math.hypot(*da)
            dc = (c[0] - x, c[1] - y); lc = math.hypot(*dc)
            p1 = (x + da[0] / la * rad, y + da[1] / la * rad)
            p2 = (x + dc[0] / lc * rad, y + dc[1] / lc * rad)
            cx, cy = p1[0] + dc[0] / lc * rad, p1[1] + dc[1] / lc * rad
            m = ((p1[0] + p2[0]) / 2 - cx, (p1[1] + p2[1]) / 2 - cy); lm = math.hypot(*m)
            segs.append(('A', p1, (cx + m[0] / lm * rad, cy + m[1] / lm * rad), p2))
        def ends(s):
            return (s[1], s[1]) if s[0] == 'P' else (s[1], s[3])
        for i, s in enumerate(segs):
            nxt = segs[(i + 1) % len(segs)]
            if s[0] == 'A':
                sh = pcbnew.PCB_SHAPE(self.b); sh.SetShape(pcbnew.SHAPE_T_ARC)
                sh.SetArcGeometry(V(*s[1]), V(*s[2]), V(*s[3])); sh.SetLayer(pcbnew.Edge_Cuts); sh.SetWidth(FromMM(0.1))
                self.b.Add(sh)
            a, c = ends(s)[1], ends(nxt)[0]
            if math.hypot(a[0] - c[0], a[1] - c[1]) > 1e-6:
                sh = pcbnew.PCB_SHAPE(self.b); sh.SetShape(pcbnew.SHAPE_T_SEGMENT)
                sh.SetStart(V(*a)); sh.SetEnd(V(*c)); sh.SetLayer(pcbnew.Edge_Cuts); sh.SetWidth(FromMM(0.1))
                self.b.Add(sh)

    # ------------------------------------------------------------------ battery, caps, holes
    def rect(self, layer, x1, y1, x2, y2, w=0.15):
        for a, c in (((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))):
            sh = pcbnew.PCB_SHAPE(self.b); sh.SetShape(pcbnew.SHAPE_T_SEGMENT)
            sh.SetStart(V(*a)); sh.SetEnd(V(*c)); sh.SetLayer(layer); sh.SetWidth(FromMM(w)); self.b.Add(sh)

    def text(self, s, x, y, layer=pcbnew.B_SilkS, size=1.2):
        t = pcbnew.PCB_TEXT(self.b); t.SetText(s); t.SetLayer(layer); t.SetMirrored(layer in (pcbnew.B_SilkS,))
        t.SetTextSize(V(size, size)); t.SetTextThickness(FromMM(max(size * 0.15, 0.15))); t.SetPosition(V(x, y))   # >= 0.15: PCBWay silk stroke
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); self.b.Add(t)
        return t

    def battery(self):
        """review 21: the battery sits in a pocket through the PCB (outline, LY.POCKET_D); a note on User.2 only"""
        x0, x1 = LY.BATT[self.side]
        X0, X1, Y0, Y1 = self.X(x0), self.X(x1), self.Y(0.0), self.Y(LY.POCKET_D)
        t = self.text('BATTERY POCKET: cell <= %.1f x %.0f x 4.0 mm, sits on the bottom plate' % (LY.POCKET_D - 1.0, x1 - x0 - 2),
                      (X0 + X1) / 2, (Y0 + Y1) / 2, pcbnew.User_2, 1.0)
        self.battery_box = (X0, Y0, X1, Y1)

    def obstacles(self, front=False):
        boxes = list(self.avoid)
        for fp in self.b.GetFootprints():
            for p in fp.Pads():
                if p.IsOnLayer(pcbnew.B_Cu) or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH or p.IsOnLayer(pcbnew.F_Cu):
                    bb = p.GetBoundingBox(); boxes.append((ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())))
            for lay in (pcbnew.B_CrtYd, pcbnew.F_CrtYd):
                cy = fp.GetCourtyard(lay)
                if not cy.IsEmpty():
                    bb = cy.BBox(); boxes.append((ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())))
            for g in fp.GraphicalItems():
                if g.GetLayer() == pcbnew.Edge_Cuts or (front and g.GetLayer() == pcbnew.Dwgs_User and fp.GetReference().startswith('K')) \
                        or (front and g.GetLayer() in (pcbnew.Eco2_User, pcbnew.Dwgs_User) and fp.GetReference().startswith('ST')):   # stab plate cut-outs / housings
                    bb = g.GetBoundingBox(); e = 1.0 if fp.GetReference().startswith('ST') else 0.0    # standoff room beside a stab
                    boxes.append((ToMM(bb.GetLeft()) - e, ToMM(bb.GetTop()) - e, ToMM(bb.GetRight()) + e, ToMM(bb.GetBottom()) + e))
        return boxes

    def find_spot(self, target, half, maxr=20.0, margin=0.35, round_r=None, boxes=None):
        tx, ty = target
        hx, hy = half
        boxes = boxes if boxes is not None else self.obstacles()
        ps = pcbnew.SHAPE_POLY_SET(); self.b.GetBoardPolygonOutlines(ps, False)

        def ok(x, y):
            for (a, b2, c, d) in boxes:
                if round_r:
                    qx, qy = min(max(x, a), c), min(max(y, b2), d)
                    if math.hypot(qx - x, qy - y) < round_r + margin:
                        return False
                else:
                    if x - hx - margin < c and x + hx + margin > a and y - hy - margin < d and y + hy + margin > b2:
                        return False
            e = (round_r or max(hx, hy)) + margin + 0.5
            for cx, cy in ((x - e, y - e), (x + e, y - e), (x - e, y + e), (x + e, y + e)):
                if not ps.Contains(V(cx, cy)):
                    return False
            return True
        r = 0.0
        while r <= maxr:
            n = max(1, int(2 * math.pi * r / 0.25))
            for k in range(n):
                a = 2 * math.pi * k / n
                x, y = tx + r * math.cos(a), ty + r * math.sin(a)
                if ok(x, y):
                    return (round(x, 3), round(y, 3))
            r += 0.25
        return None

    def add_caps(self):
        b = self.b
        p = max([t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and t.GetNetname() == 'VCC_RGB' and t.IsLocked()],
                key=lambda t: t.GetPosition().y).GetPosition()        # the bar's interface via (bottom row)
        jobs = [('C10', '10uF', (ToMM(p.x), ToMM(p.y) + 3.0))]
        for r in sorted(set(k['row'] for k in self.keyinfo)):
            # middle key of the row, retired keys counted (so the row cap stays put when a key retires)
            row = sorted([k for k in self.keyinfo + self.ghostinfo if k['row'] == r], key=lambda k: k['u'])
            m = len(row) // 2
            k = next(row[j] for j in list(range(m, len(row))) + list(range(m - 1, -1, -1)) if not row[j].get('ghost'))
            lo = rot(*LED_OFFSET, k['rot'])
            jobs.append(('C1', '1uF', (k['x'] + lo[0], k['y'] + lo[1] + 3.6)))
        for n, (proto, val, tgt) in enumerate(jobs, 1):
            pr = self.proto[proto]
            bb = pr.GetBoundingBox(False)
            spot = self.find_spot(tgt, (ToMM(bb.GetWidth()) / 2, ToMM(bb.GetHeight()) / 2))
            assert spot, ('no room for C%d' % n)
            fl = {f.GetName(): f.GetText() for f in pr.GetFields() if f.GetName() in ('LCSC', 'MPN', 'Manufacturer')}
            self.place(pr, 'C%d' % n, spot[0], spot[1], 0, value=val, nets={'1': 'VCC_RGB', '2': 'GND'}, fields=fl)
            self.symbols.append(('C%d' % n, 'C', val, {'1': 'VCC_RGB', '2': 'GND'}, fl))
        # review pass 4: a 100 nF cap at every key LED's VDD pad (the SK6812MINI-E datasheet calls the per-LED cap
        # essential); 0603 beside pad 1, long axis along the LED's pad column, GND pad into the B.Cu pour
        pr = self.proto['C1']
        bb = pr.GetBoundingBox(False)
        half = (ToMM(bb.GetHeight()) / 2, ToMM(bb.GetWidth()) / 2)          # turned 90 degrees
        base = n
        for ki in sorted(self.keyinfo, key=lambda k: k['n']):
            n = base + ki['n']          # per-key cap C(base + key number): a retired key leaves a gap
            lrot = ki['rot'] + (180 if ki['chain_dir'] == 'lr' else 0)
            lo = rot(*LED_OFFSET, ki['rot'])
            off = rot(LED_PADS_TOP['1'][0] - 1.9, LED_PADS_TOP['1'][1], lrot)
            tgt = (ki['x'] + lo[0] + off[0], ki['y'] + lo[1] + off[1])
            spot = self.find_spot(tgt, half if lrot % 180 == 0 else half[::-1], maxr=4.0)
            assert spot, ('no room for the LED cap at', ki['label'])
            ang = 90 + lrot
            if (self.side, 'C%d' % n) in LED_CAP_FIX:
                spot = LED_CAP_FIX[(self.side, 'C%d' % n)][:2]; ang = LED_CAP_FIX[(self.side, 'C%d' % n)][2]
            fp = self.place(pr, 'C%d' % n, spot[0], spot[1], ang, value='100nF', nets={'1': 'VCC_RGB', '2': 'GND'},
                            fields=LED_CAP_FIELDS)
            # pass 6: reference hidden (beside the LED it lands on the LED's pads and the switch's centre hole)
            fp.Reference().SetVisible(False)
            self.symbols.append(('C%d' % n, 'C', '100nF', {'1': 'VCC_RGB', '2': 'GND'}, LED_CAP_FIELDS))

    def add_holes(self):
        """M2.5 holes (courtyard r 2.6 = screw head) where neither a back-side part nor a switch body (15 x 15 on top,
        standoff r 2.3) is in the way.  Candidates: the 0.25 u gap columns (F block | main block on the left half,
        main block | nav cluster on the right) at the row boundaries, then spots spread over the main block; holes
        at least 35 mm apart, up to HOLE_TARGETS."""
        gapu = 3.125 if self.side == 'left' else LY.OFF + 15.125
        gx = self.X(LY.X(gapu))
        # first: the top strip's outer end (carries the USB-C plug force, the switch and the battery)
        targets = [(self.X(LY.HOLE_STRIP_X[self.side]), self.Y(11.0))] + [(gx, self.Y(LY.Yk(r))) for r in (1, 4, 2, 3)]
        # review 9: the bottom corner at the split (beside the Space and its stabiliser)
        # review 16: rows 3 and 4 split at the same x, so the right Space stabiliser no longer turns and the right corner
        # has room too (review 11 had put that hole above the stabiliser)
        targets.append((self.X(LY.X(LY.SPLIT[4]) + (-6.0 if self.side == 'left' else 6.0)), self.Y(LY.H - 4.0)))
        kx = [k['x'] for k in self.keyinfo]; ky = [k['y'] for k in self.keyinfo]
        x1, x2, y1, y2 = min(kx), max(kx), min(ky), max(ky)
        for fx in ((0.45, 0.7, 0.95) if self.side == 'left' else (0.55, 0.3, 0.05)):
            for fy in (0.25, 0.8):
                targets.append((x1 + fx * (x2 - x1), y1 + fy * (y2 - y1)))
        back = self.obstacles()
        front = [bx for bx in self.obstacles(front=True) if bx not in back]
        base = back + [(a - 0.2, b2 - 0.2, c + 0.2, d + 0.2) for a, b2, c, d in front]
        self.holes = []
        # review 9: fixed holes in the top strip (the user's request) - between the USB-C receptacles and between J103
        # and the battery; the bar masters carry keep-outs there (layout HOLES_BAR / HOLES_STRIP, eco_bat_holes.py)
        fixed = [(self.X(LY.BARS[self.side] + h[0]), self.Y(h[1])) for h in LY.HOLES_BAR[self.side]] + \
                [(self.X(h[0]), self.Y(h[1])) for h in LY.HOLES_STRIP[self.side]]
        for tg in targets:
            if len(self.holes) >= HOLE_TARGETS:
                break
            spot = self.find_spot(tg, (2.6, 2.6), maxr=(3.0 if not self.holes else 10.0), margin=0.1, round_r=2.6, boxes=base)
            if not spot or any(math.hypot(spot[0] - x, spot[1] - y) < 35 for x, y in self.holes + fixed):
                continue
            self.holes.append(spot)
            ref = 'H%d' % (len(self.holes))
            self.place(self.proto['H'], ref, spot[0], spot[1], 0, flip=False, value='M2.5', nets={'1': 'GND'})
            self.symbols.append((ref, 'HOLE', 'M2.5', {'1': 'GND'}, {}))
            hole_keepouts.add(self.b, spot[0], spot[1])     # review 11: no signal copper under the screw head
            base = base + [(spot[0] - 2.6, spot[1] - 2.6, spot[0] + 2.6, spot[1] + 2.6)]
        for spot in fixed:
            self.holes.append(spot)
            ref = 'H%d' % (len(self.holes))
            self.place(self.proto['H'], ref, spot[0], spot[1], 0, flip=False, value='M2.5', nets={'1': 'GND'})
            self.symbols.append((ref, 'HOLE', 'M2.5', {'1': 'GND'}, {}))
        print('%s: %d holes %s' % (self.side, len(self.holes), self.holes))

    def add_fiducials(self):
        bb = self.b.GetBoardEdgesBoundingBox()
        L, T_, R_, B_ = ToMM(bb.GetLeft()), ToMM(bb.GetTop()), ToMM(bb.GetRight()), ToMM(bb.GetBottom())
        bx0, by0, bx1, by1 = self.battery_box
        # review 21: the battery zone is a pocket now: the outer strip end and beside the pocket's inner end
        outer, inner = (L, bx1) if self.side == 'left' else (R_, bx0)
        s = 1 if self.side == 'left' else -1
        targets = [(outer + s * 4.0, by1 - 3.0), (inner + s * 3.0, by1 + 3.0), ((L + R_) / 2, B_ - 2.5)]
        for i, tg in enumerate(targets):
            spot = self.find_spot(tg, (1.0, 1.0), maxr=30.0, margin=0.5)
            assert spot, 'no room for a fiducial'
            f = self.place(self.proto['FID'], 'FID%d' % (i + 1), spot[0], spot[1], 0, value='Fiducial', path=False)
            f.SetAttributes(pcbnew.FP_SMD | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_BOARD_ONLY)

    def keycaps(self):
        for ki in self.keyinfo:
            w, h = ki['w'] * U - 0.75, U - 0.75
            x1, y1, x2, y2 = ki['x'] - w / 2, ki['y'] - h / 2, ki['x'] + w / 2, ki['y'] + h / 2
            self.rect(pcbnew.Dwgs_User, x1, y1, x2, y2, 0.1)
            t = pcbnew.PCB_TEXT(self.b); t.SetText(ki['label']); t.SetLayer(pcbnew.Dwgs_User)
            t.SetPosition(V(ki['x'], ki['y'] - 6.5)); t.SetTextSize(V(1.5, 1.5)); t.SetTextThickness(FromMM(0.2))
            self.b.Add(t)

    def title(self):
        bx0, by0, bx1, by1 = self.battery_box
        # review 21: below the battery pocket, at the nearest free spot (eco_bat_pocket.py moved them the same way)
        for s, size, w in (('split-xt-tkl %s  Choc v2  rev B' % self.side.upper(), 1.2, 33.0), ('JLCJLCJLCJLC', 0.9144, 9.6)):
            spot = self.find_spot(((bx0 + bx1) / 2, by1 + 6.0), (w / 2, size * 0.9), maxr=60.0, margin=0.3)
            assert spot, 'no room for ' + s
            self.text(s, spot[0], spot[1], size=size)


if __name__ == '__main__':
    d, proto = sys.argv[1], sys.argv[2]
    out = os.path.join(d, 'gen'); os.makedirs(out, exist_ok=True)
    man = {}
    for side in ('left', 'right'):
        g = Gen(side, proto, d)
        b = g.build()
        b.Save(os.path.join(out, side + '.kicad_pcb'))
        man[side] = dict(symbols=g.symbols, keys=g.keyinfo, retired=g.ghostinfo, holes=g.holes, ox=g.ox, oy=OY)
        print(side, 'keys', len(g.keyinfo), 'holes', len(g.holes), 'footprints', len(list(b.GetFootprints())))
    json.dump(man, open(os.path.join(out, 'manifest.json'), 'w'), indent=1)
