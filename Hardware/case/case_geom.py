"""Outline helpers shared by gen_case.py (SolidCraft case) and tools/tkl/plates (KiCad case plates).
Frame: layout mm, X right, Y up (the halves joined), as board_facts.json."""
import math


def is_split(a, b):
    """split edges: the PCB split edge runs 1 mm inside the half-pitch line (left x 185.74..200.03, right 187.74..202.03)"""
    return all(185.7 <= p[0] <= 202.1 for p in (a, b)) and not (a[1] == b[1] == -118.75)


def area(p):
    return sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) / 2


def offset(poly, d_out, d_split):
    """rectilinear polygon, each edge moved outward by its own distance (split edges d_split, the rest d_out)"""
    s = 1 if area(poly) > 0 else -1           # CCW: outward normal of (dx, dy) is (dy, -dx)
    n = len(poly); lines = []
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        d = d_split if is_split(a, b) else d_out
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
        nx, ny = s * dy / L, -s * dx / L
        lines.append(('h', a[1] + ny * d) if abs(dy) < 1e-9 else ('v', a[0] + nx * d))
    out = []
    for i in range(n):
        e0, e1 = lines[i - 1], lines[i]
        x = e0[1] if e0[0] == 'v' else e1[1]; y = e0[1] if e0[0] == 'h' else e1[1]
        out.append((round(x, 4), round(y, 4)))
    return out


def outer_corners(pcb, poly, min_len=6.0):
    """convex corners of an offset outline whose two edges are both outer (not split) edges and >= min_len long:
    the corners that get rounded (vertex i of poly comes from vertex i of pcb)"""
    s = 1 if area(poly) > 0 else -1; n = len(poly); out = []
    for i in range(n):
        a, b, c = poly[i - 1], poly[i], poly[(i + 1) % n]
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if cr * s > 0 and math.dist(a, b) >= min_len and math.dist(b, c) >= min_len \
                and not is_split(pcb[i - 1], pcb[i]) and not is_split(pcb[i], pcb[(i + 1) % n]):
            out.append(b)
    return out
