"""EC plates for a black powder coat (2026-12-19): ec_{left,right}_plate.dxf (make_ec.py) -> ec_{left,right}_coat_plate.dxf with every
Topre cutout grown by COAT a side (the coat, ~60-120 um, also lines the cutout walls; the housings snap into these).  Outline, screw
holes and the scan window are left as they are (0.3 case clearance takes the coat).  STEP: ec_plate_step.py left_coat right_coat.
Run: venv/Scripts/python.exe ec_plate_coat.py"""
import math, os, sys
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, unary_union
import mcu_cover_dxf

def entities(path):           # same as ec_plate_step.entities (that file needs KiCad's pcbnew)
    v = open(path, encoding='utf-8').read().split('\n'); ents, cur = [], None
    for c, x in zip(v[0::2], v[1::2]):
        if c.strip() == '0': cur = {'kind': x.strip()}; ents.append(cur)
        elif cur is not None: cur[int(c)] = x.strip()
    return [e for e in ents if e['kind'] in ('LINE', 'ARC', 'CIRCLE')]

COAT = 0.12                       # ponytail: a guess at the coat, measure a housing in the first coated plate and retune
PLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'production', 'plate')
CUT_AREA = 14.6 * 14 - 2 * 1.33 ** 2     # the 14.6 x 14 octagon with 1.33 chamfers (make_ec.EC_PLATE_CUT)

for side in sys.argv[1:] or ('left', 'right'):
    src = os.path.join(PLATE, 'ec_%s_plate.dxf' % side)
    ents = entities(src)
    lines = [e for e in ents if e['kind'] == 'LINE']
    segs = [LineString([(float(e[10]), float(e[20])), (float(e[11]), float(e[21]))]) for e in lines]
    cuts = [p for p in polygonize(unary_union(segs)) if len(p.exterior.coords) == 9 and abs(p.area - CUT_AREA) < 0.5]
    assert len(cuts) in (26, 28), (side, len(cuts))
    cutset = unary_union(cuts).buffer(1e-4)
    keep = [s for s in segs if not cutset.contains(s)]
    assert len(keep) == len(segs) - 8 * len(cuts)
    grown = [c.buffer(COAT, join_style=2) for c in cuts]
    assert all(len(g.exterior.coords) == 9 and abs(g.area - c.area - c.length * COAT) < 0.1 for g, c in zip(grown, cuts))
    curves = [('line', s.coords[0], s.coords[1]) for s in keep]
    curves += [('circle', (float(e[10]), float(e[20])), float(e[40])) for e in ents if e['kind'] == 'CIRCLE']
    for e in ents:                                          # arcs as start / middle / end (mcu_cover_dxf.dxf form)
        if e['kind'] != 'ARC': continue
        cx, cy, r, a0, a1 = (float(e[k]) for k in (10, 20, 40, 50, 51)); a1 += 360 if a1 <= a0 else 0
        pt = lambda a: (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
        curves.append(('arc', pt(a0), pt((a0 + a1) / 2), pt(a1)))
    curves += [('line', g.exterior.coords[i], g.exterior.coords[i + 1]) for g in grown for i in range(8)]
    open(os.path.join(PLATE, 'ec_%s_coat_plate.dxf' % side), 'w', encoding='utf-8', newline='\n').write(mcu_cover_dxf.dxf(curves))
    b = grown[0].bounds
    print('%s: %d cutouts -> %.2f x %.2f' % (side, len(cuts), b[2] - b[0], b[3] - b[1]))
