"""figures of the docs pages -> site/docs/img: plate / foam / MCU cover plans (SVG from the DXFs in production/) and renders of the
boards (WebP, kicad-cli + Pillow).  Run from case/: ./venv/Scripts/python.exe site/build_figs.py [plans|boards]
The EC boards and plates are left out: their files still have the structure from before 2026-12-30 (docs/ec.html)."""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/..')
from shapely.geometry import LineString, Point
from shapely.ops import polygonize, unary_union
from geo import arcpts
import math
ROOT = HERE + '/../../'; P = ROOT + 'production/'; OUT = HERE + '/docs/img/'

def entities(path):
    v = open(path, encoding='utf-8').read().split('\n'); ents, cur = [], None
    for c, x in zip(v[0::2], v[1::2]):
        if c.strip() == '0': cur = {'kind': x.strip()}; ents.append(cur)
        elif cur is not None: cur[int(c)] = x.strip()
    return [e for e in ents if e['kind'] in ('LINE', 'ARC', 'CIRCLE')]

def plan(path):
    """-> (outline with its holes, circles)"""
    ls, circles = [], []          # rounded so the ends of neighbouring curves meet
    for e in entities(path):
        f = lambda k: float(e[k])
        if e['kind'] == 'LINE': ls.append(LineString([(round(f(10), 2), round(f(20), 2)), (round(f(11), 2), round(f(21), 2))]))
        elif e['kind'] == 'CIRCLE': circles.append(Point(f(10), f(20)).buffer(f(40)))
        else:
            a0, a1 = f(50), f(51); a1 += 360 if a1 <= a0 else 0
            pt = lambda a: (f(10) + f(40) * math.cos(math.radians(a)), f(20) + f(40) * math.sin(math.radians(a)))
            ls.append(LineString([(round(x, 2), round(y, 2)) for x, y in arcpts(pt(a0), pt((a0 + a1) / 2), pt(a1))]))
    polys = sorted(polygonize(unary_union(ls)), key=lambda p: -p.area)
    return polys[0].simplify(0.02), circles          # polygonize already cuts the inner loops out of it

def path_d(poly):
    return ''.join('M' + 'L'.join('%.2f %.2f' % (x, -y) for x, y in ring.coords[:-1]) + 'Z' for ring in [poly.exterior, *poly.interiors])

def svg(name, dxfs, fill, gap=16):
    """the parts side by side, seen from above, 1 unit = 1 mm"""
    x, body = 0, ''
    parts = [plan(P + f) for f in dxfs]
    top = max(p.bounds[3] for p, _ in parts); bot = min(p.bounds[1] for p, _ in parts)
    for p, cs in parts:
        x0, _, x1, _ = p.bounds
        body += '<g transform="translate(%.2f %.2f)"><path d="%s" fill="%s" fill-rule="evenodd"/>' % (x - x0, top, path_d(p), fill)
        body += ''.join('<path d="%s" fill="none" stroke="#fff" stroke-width=".5" stroke-dasharray="1.5 1"/>' % path_d(c.simplify(0.02)) for c in cs) + '</g>'
        x += x1 - x0 + gap
    open(OUT + name + '.svg', 'w', encoding='utf-8', newline='\n').write(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1 -1 %.1f %.1f">%s</svg>\n' % (x - gap + 2, top - bot + 2, body))
    print(name, os.path.getsize(OUT + name + '.svg'), [tuple(round(v, 1) for v in p.bounds) for p, _ in parts], [len(p.interiors) for p, _ in parts])

def boards():
    from PIL import Image
    cli = os.environ.get('KICAD_ROOT', 'C:/Program Files/KiCad/10.0') + '/bin/kicad-cli.exe'
    for name, pcb, side, w in (('mx_left_top', 'mx/left/mx', 'top', 1000), ('mx_left_bottom', 'mx/left/mx', 'bottom', 1000),
                               ('mx_right_top', 'mx/right/mx_right', 'top', 1000), ('mx_right_bottom', 'mx/right/mx_right', 'bottom', 1000),
                               ('scan_module_top', 'ec/scan_module/ec_scan_module', 'top', 600), ('scan_module_bottom', 'ec/scan_module/ec_scan_module', 'bottom', 600)):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([cli, 'pcb', 'render', '-o', d + '/a.png', '--side', side, '--background', 'transparent', '-w', '2400', '--height', '2000',
                            '--quality', 'basic', ROOT + 'pcb/' + pcb + '.kicad_pcb'], check=True, capture_output=True)
            im = Image.open(d + '/a.png').convert('RGBA'); im = im.crop(im.getbbox())
            im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS); im.save(OUT + name + '.webp', quality=82)
            print(name, im.size, os.path.getsize(OUT + name + '.webp'))

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); what = sys.argv[1:] or ['plans', 'boards']
    if 'plans' in what:
        svg('plate', ['plate/mx_left_plate.dxf', 'plate/mx_right_plate.dxf'], '#b98f33')
        svg('foam_bottom', ['case_foam/sage60_left_foam.dxf', 'case_foam/sage60_right_foam.dxf'], '#5d636b')
        svg('foam_plate', ['case_foam/sage60_left_plate_foam.dxf', 'case_foam/sage60_right_plate_foam.dxf'], '#5d636b')
        svg('mcu_cover', ['mcu_cover/sage60_left_mcu_cover.dxf', 'mcu_cover/sage60_right_mcu_cover.dxf'], '#6a4228', gap=30)
    if 'boards' in what: boards()
