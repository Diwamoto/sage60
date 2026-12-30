"""points just inside the PCB and plate outlines, for fusion/check.py"""
import json
from casegeo import outline, plate_outline, B
out = {}
for side, pc in [('left', 'mx/left/mx.kicad_pcb'),
                     ('right', 'mx/right/mx_right.kicad_pcb')]:
    plate, _ = plate_outline(side); pcb, _ = outline(B + pc)
    out[side] = {'pcb': list(pcb.buffer(-0.05).exterior.segmentize(0.5).coords),
                 'plate': list(plate.buffer(-0.05).exterior.segmentize(0.5).coords)}
import ec_gasket_plate as EP, make_ec as E          # the EC boards in the MX case (2026-12-30)
from casegeo import np, affinity
for side in ('left', 'right'):
    f, sh, _, _ = EP.EC[side]; pcb = affinity.translate(outline(f)[0], *sh); E.EC_PCB, E.EC_SHIFT = f, sh; keys = []
    for c in E.ec_plate_cuts():
        r = np.array(c.exterior.coords); d = r[2] - r[1]; keys.append((*c.centroid.coords[0], float(np.arctan2(d[1], d[0]))))
    out[side + '_ec'] = {'pcb': list(pcb.buffer(-0.05).exterior.segmentize(0.5).coords), 'plate': out[side]['plate'], 'keys': keys,
                         'module': EP.scan_module(side).bounds, 'screws': [p for p, _ in EP.SCREWS[side]]}
json.dump(out, open('checkpts.json', 'w'))
