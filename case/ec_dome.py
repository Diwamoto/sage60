"""Topre rubber dome for the pictures (site/build_models.py ec): no CAD file or drawing of one was found (2026-12-31), so the shape is drawn
from what surrounds it.  A single dome stands on a square sheet, and the housing's foot presses the sheet's rim on the PCB (user, 2026-12-31).
From models: HEIGHT = PCB top -5.96 .. the ec-switch slider's flat underside +1.86 at rest; BASE_T = the 0.86 between the PCB and the ec-switch
housing's foot -5.10; the sheet = the housing's outline (18.5, R3) less SHEET_IN.  EYEBALLED, measure a real dome to replace: the radii, the
wall, the well in the top.
Looks only: not for a casting mould, the feel depends on the wall to 0.05.  The conical spring under it is not drawn.
Run: ./venv/Scripts/python.exe ec_dome.py -> models/ec_dome.stl (key centre at 0, 0, foot on the PCB at z = 0)"""
import os, struct
import numpy as np

PCB_TOP, SLIDER, FOOT = -5.96, 1.86, -5.10
HEIGHT, BASE_T = SLIDER - PCB_TOP, FOOT - PCB_TOP       # 7.82, 0.86
SHEET_IN = 0.1
SHEET, SHEET_R = 18.5 / 2 - SHEET_IN, 3.0 - SHEET_IN    # half the side, corner
SKIRT_R0, SKIRT_R1, SKIRT_Z = 5.7, 4.1, 4.4    # the cone that buckles, up to SKIRT_Z (4.0 of travel + the wall)
WALL = 0.45
TOP_R, WELL_R, WELL_H = 3.9, 2.2, 1.0     # the plunger under the slider, and the well in it

def circle(r, q=6):
    t = np.radians((np.arange(4 * q) + .5) * 90 / q); return np.c_[np.cos(t), np.sin(t)] * r

def square(h, r, q=6):
    """as many points as circle(), corner by corner, so that the two loft into each other"""
    t = np.radians([90 * k + 90 * i / (q - 1) for k in range(4) for i in range(q)]); s = np.repeat([(1, 1), (-1, 1), (-1, -1), (1, -1)], q, axis=0)
    return s * (h - r) + r * np.c_[np.cos(t), np.sin(t)]

def dome():
    """closed mesh, rings lofted from the well over the outside, round the sheet and back up inside"""
    c, b = circle, .15
    rings = [(c(WELL_R), HEIGHT - WELL_H), (c(WELL_R), HEIGHT), (c(TOP_R - .3), HEIGHT), (c(TOP_R), HEIGHT - .3), (c(TOP_R), SKIRT_Z + .3),
             (c(SKIRT_R1), SKIRT_Z), (c(SKIRT_R0), BASE_T), (square(SHEET - b, SHEET_R - b), BASE_T), (square(SHEET, SHEET_R), BASE_T - b),
             (square(SHEET, SHEET_R), 0), (c(SKIRT_R0 - WALL), 0), (c(SKIRT_R0 - WALL), BASE_T), (c(SKIRT_R1 - WALL), SKIRT_Z - WALL)]
    R = [np.c_[p, np.full(len(p), z)] for p, z in rings]; n = len(R[0]); out = []
    for i in range(n):
        j = (i + 1) % n
        out.append((R[0][i], R[0][j], (0, 0, R[0][0, 2]))); out.append((R[-1][j], R[-1][i], (0, 0, R[-1][0, 2])))
        for a, d in zip(R, R[1:]): out += [(a[j], a[i], d[i]), (a[j], d[i], d[j])]
    return np.array(out, dtype=float)

if __name__ == '__main__':
    import shapely
    from shapely.geometry import LineString, Polygon
    from shapely.ops import polygonize, unary_union
    here = os.path.dirname(os.path.abspath(__file__)) + '/models/'
    T = dome(); edges = {}
    for t in np.round(T, 4) + 0.0:
        for i in range(3):
            e = tuple(t[i]), tuple(t[(i + 1) % 3]); edges[e] = edges.get(e, 0) + 1
    assert all(edges.get((b, a)) == c == 1 for (a, b), c in edges.items()), 'not closed'
    vol = np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6; assert vol > 0, 'inside out'
    S = open(here + 'ec_switch.stl', 'rb').read()
    V = np.array([struct.unpack('<9f', S[84 + 50 * i + 12:84 + 50 * i + 48]) for i in range(struct.unpack('<I', S[80:84])[0])]).reshape(-1, 3, 3)
    house = V[:512]; assert abs(house[:, :, 2].min() - FOOT) < 0.01 and abs(V[512:, :, 2].min() - SLIDER) < 0.01
    foot = unary_union([Polygon(t[:, :2]) for t in house if np.ptp(t[:, 2]) < 1e-4 and abs(t[0, 2] - FOOT) < 0.01])      # the housing's foot, seen from below
    sheet = Polygon(square(SHEET, SHEET_R)); held = foot.intersection(sheet).area
    print('housing foot %.1f mm2, on the sheet %.1f, sheet inside the housing outline: %s' % (foot.area, held, Polygon(foot.exterior).contains(sheet)))
    assert held > 0.7 * foot.area and Polygon(foot.exterior).contains(sheet) and foot.interiors
    assert Polygon(foot.interiors[0]).contains(shapely.Point(0, 0).buffer(SKIRT_R0))          # the cone stands free inside the housing
    with open(here + 'ec_dome.stl', 'wb') as f:
        f.write(b'ec_dome'.ljust(80, b'\0') + struct.pack('<I', len(T)))
        for t in T: f.write(struct.pack('<12fH', 0, 0, 0, *t.ravel(), 0))
    print('%d triangles, %.1f mm3, height %.2f, sheet %.1f square x %.2f' % (len(T), vol, HEIGHT, 2 * SHEET, BASE_T))
