"""MX plates: the holes of the inner two keys go (2026-12-30, with inner_keys.py).  APPLIED 2026-12-30, do not run again.
Drops the LINEs of the two 14 x 14 holes from production/plate/mx_{left,right}_plate.dxf; outline and tabs stay.
Run with the venv from case/: venv/Scripts/python.exe oneshot/inner_keys_plate.py, then plate_3mf.py and ec_plate_step.py mx_left mx_right"""
import os, sys
sys.path.insert(0, os.path.abspath('.'))
from geo import plate_outline, PLATE

for side, x in (('left', (172, 188.5)), ('right', (57.5, 74))):
    outer, polys = plate_outline(side)
    gone = [p.bounds for p in polys[1:] if x[0] < p.bounds[0] and p.bounds[2] < x[1] and -96 < p.bounds[1] and p.bounds[3] < -60]
    assert len(gone) == 2, 'already applied?'
    L = open(PLATE % side, encoding='utf-8').read().split('\n')
    out, i, n = [], 0, 0
    while i < len(L):
        if L[i].strip() == '0' and i + 1 < len(L) and L[i + 1].strip() == 'LINE':
            j = i + 2; v = {}
            while j < len(L) and L[j].strip() != '0': v[L[j].strip()] = L[j + 1]; j += 2
            pts = [(float(v['10']), float(v['20'])), (float(v['11']), float(v['21']))]
            if any(all(b[0] - .01 <= p[0] <= b[2] + .01 and b[1] - .01 <= p[1] <= b[3] + .01 for p in pts) for b in gone): n += 1
            else: out += L[i:j]
            i = j
        else: out.append(L[i]); i += 1
    open(PLATE % side, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
    o2, p2 = plate_outline(side)
    assert len(p2) == len(polys) - 2 and o2.symmetric_difference(outer).area < 1e-6
    print(side, 'lines dropped', n, 'openings', len(polys) - 1, '->', len(p2) - 1)
