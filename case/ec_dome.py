"""Topre-style rubber dome + conical spring for the pictures (site/build_models.py ec), from Bit Trade One's public drawings (2027-01-01):
rubber.pdf (btoshop.jp/products/adelcpru) and spring.pdf (btoshop.jp/products/adelcps).
Dome: the drawing's section; 7.11 high (read off the lines), skirt dia 13, top dia 7, sheet 0.5.  BTO sells one sheet for a whole full-size
keyboard; here each key has a square of it, a little smaller than the housing, whose rim holds it down (user, 2026-12-31).  The holes in the
sheet for the housing's feet are not drawn.
Spring: wire 0.3, 10 coils, dia 12 -> 3, 6.3 free; drawn 5.7 high, as it stands under the dome.
At rest the dome ends 0.24 under BTO's plunger (its silent ring goes in between), 0.45 under the ec-switch slider drawn on the site.
Looks only: not for a casting mould.
Run: ./venv/Scripts/python.exe ec_dome.py -> models/ec_dome.stl, models/ec_spring.stl (key centre at 0, 0, PCB top at z = 0)"""
import os, struct
import numpy as np

PCB_TOP, SLIDER, FOOT = -5.70, 1.86, -5.10        # pcb_gap 4.50 = BTO's flange 3.90 + feet 0.60; ec-switch's slider underside; the flange's lower edge
SHEET, SHEET_R, BASE_T = 18.5 / 2 - 0.1, 2.9, 0.5           # half the side, corner (the ec-switch housing drawn with it is 18.5 square), thickness
OUTER = [(1.2, 6.59), (1.2, 7.11), (3.2, 7.11), (3.49, 6.8), (3.49, 5.4), (3.85, 4.75), (4.9, 4.2), (5.8, 3.0), (5.99, 2.0), (6.5, 1.0), (6.5, BASE_T)]     # r, z
INNER = [(6.25, 0), (5.84, 0.95), (5.84, 2.2), (5.39, 3.5), (3.13, 4.35), (2.0, 5.7)]
WIRE, COILS, SPRING_R0, SPRING_R1, SPRING_H = 0.15, 10, 6.0, 1.5, 5.7          # radii over the wire, height under the dome

def circle(r, q=6):
    t = np.radians((np.arange(4 * q) + .5) * 90 / q); return np.c_[np.cos(t), np.sin(t)] * r

def square(h, r, q=6):
    """as many points as circle(), corner by corner, so that the two loft into each other"""
    t = np.radians([90 * k + 90 * i / (q - 1) for k in range(4) for i in range(q)]); s = np.repeat([(1, 1), (-1, 1), (-1, -1), (1, -1)], q, axis=0)
    return s * (h - r) + r * np.c_[np.cos(t), np.sin(t)]

def loft(R):
    """closed mesh from rings of as many points each, the two ends capped"""
    n = len(R[0]); out = []; a0, a1 = R[0].mean(0), R[-1].mean(0)
    for i in range(n):
        j = (i + 1) % n
        out.append((R[0][i], R[0][j], a0)); out.append((R[-1][j], R[-1][i], a1))
        for a, d in zip(R, R[1:]): out += [(a[j], a[i], d[i]), (a[j], d[i], d[j])]
    return np.array(out, dtype=float)

def dome():
    """from the well over the outside, round the sheet and back up inside"""
    rings = [(circle(r), z) for r, z in OUTER] + [(square(SHEET, SHEET_R), BASE_T), (square(SHEET, SHEET_R), 0)] + [(circle(r), z) for r, z in INNER]
    return loft([np.c_[p, np.full(len(p), z)] for p, z in rings])

def spring(seg=14):
    """three-sided wire, seg steps a turn"""
    out = []
    for u in np.linspace(0, 1, COILS * seg + 1):
        t = 2 * np.pi * COILS * u; r = (SPRING_R0 - WIRE) * (1 - u) + (SPRING_R1 - WIRE) * u; z = WIRE + (SPRING_H - 2 * WIRE) * u; e = np.array([np.cos(t), np.sin(t), 0])
        out.append(np.array([e * (r + WIRE * np.cos(a)) + [0, 0, z + WIRE * np.sin(a)] for a in np.radians((90, 210, 330))]))
    return loft(out)

def volume(T):
    """of a mesh checked to be closed and outward"""
    edges = {}
    for t in np.round(T, 4) + 0.0:
        for i in range(3):
            e = tuple(t[i]), tuple(t[(i + 1) % 3]); edges[e] = edges.get(e, 0) + 1
    assert all(edges.get((b, a)) == c == 1 for (a, b), c in edges.items()), 'not closed'
    vol = np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6; assert vol > 0, 'inside out'
    return vol

if __name__ == '__main__':
    import shapely
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    here = os.path.dirname(os.path.abspath(__file__)) + '/models/'
    S = open(here + 'ec_switch.stl', 'rb').read()
    V = np.array([struct.unpack('<9f', S[84 + 50 * i + 12:84 + 50 * i + 48]) for i in range(struct.unpack('<I', S[80:84])[0])]).reshape(-1, 3, 3)
    house = V[:512]; assert abs(house[:, :, 2].min() - FOOT) < 0.01 and abs(V[512:, :, 2].min() - SLIDER) < 0.01
    foot = unary_union([Polygon(t[:, :2]) for t in house if np.ptp(t[:, 2]) < 1e-4 and abs(t[0, 2] - FOOT) < 0.01])      # the housing's foot, seen from below
    sheet = Polygon(square(SHEET, SHEET_R)); held = foot.intersection(sheet).area; r_max = max(r for r, _ in OUTER)
    print('housing foot %.1f mm2, on the sheet %.1f, over the sheet %.2f; dome to the slider %.2f' % (foot.area, held, FOOT - PCB_TOP - BASE_T, SLIDER - PCB_TOP - OUTER[1][1]))
    assert held > 0.6 * foot.area and Polygon(foot.exterior).contains(sheet) and foot.interiors and FOOT - PCB_TOP >= BASE_T and SLIDER - PCB_TOP >= OUTER[1][1]
    assert Polygon(foot.interiors[0]).contains(shapely.Point(0, 0).buffer(r_max))             # the skirt stands free inside the housing
    zi, ri = np.array([z for _, z in INNER]), np.array([r for r, _ in INNER]); P = spring().reshape(-1, 3)
    gap = (np.interp(P[:, 2], zi, ri) - np.hypot(P[:, 0], P[:, 1])).min(); print('spring to the dome inside %.2f' % gap); assert gap > 0
    for n, T in (('ec_dome', dome()), ('ec_spring', spring())):
        print(n, '%d triangles, %.1f mm3, height %.2f' % (len(T), volume(T), np.ptp(T[:, :, 2])))
        with open(here + n + '.stl', 'wb') as f:
            f.write(n.encode().ljust(80, b'\0') + struct.pack('<I', len(T)))
            for t in T: f.write(struct.pack('<12fH', 0, 0, 0, *t.ravel(), 0))
