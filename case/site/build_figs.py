"""figures of the docs pages -> site/docs/img: plate / foam / MCU cover plans (SVG from the DXFs in production/) and renders of the
boards and close-ups of their parts (WebP, kicad-cli + Pillow).  Run from case/: ./venv/Scripts/python.exe site/build_figs.py [plans|boards [mx_left ...]]"""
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

BOARDS = {'mx_left': 'mx/left/mx', 'mx_right': 'mx/right/mx_right', 'ec_left': 'ec/main/ec', 'ec_right': 'ec/right/ec_right', 'scan_module': 'ec/scan_module/ec_scan_module'}
# close-ups: name -> board, side, centre (KiCad mm), width (mm); all 4:3
CLOSE = {
    'mx_left_xiao': ('mx_left', 'top', (175, 34), 38), 'mx_left_key': ('mx_left', 'top', (84.8, 57.2), 30), 'mx_left_socket': ('mx_left', 'bottom', (84.8, 57.2), 30),
    'mx_left_power': ('mx_left', 'bottom', (179, 53), 30), 'mx_left_notch': ('mx_left', 'top', (180, 106), 38),
    'mx_right_xiao': ('mx_right', 'top', (71, 34), 38), 'mx_right_j1': ('mx_right', 'top', (163, 117), 44), 'mx_right_thumb': ('mx_right', 'top', (86, 113), 50),
    'ec_left_pad': ('ec_left', 'top', (81.2, 81.26), 30), 'ec_left_screw': ('ec_left', 'top', (71.69, 71.73), 18), 'ec_left_scan': ('ec_left', 'top', (174, 101), 38),
    'ec_right_cable': ('ec_right', 'bottom', (70, 60), 30), 'ec_right_sense': ('ec_right', 'bottom', (86, 101), 50), 'ec_right_thumb': ('ec_right', 'top', (88, 138), 50),
    'scan_module_mux': ('scan_module', 'top', (90.9, 86), 11), 'scan_module_amp': ('scan_module', 'top', (91.6, 76.3), 9), 'scan_module_pins': ('scan_module', 'bottom', (90.2, 81), 22)}

def boards(names):
    """whole boards and close-ups, and img/boards.json: which part of the board (KiCad mm) each whole picture shows, for the call-outs of docs.js"""
    import json, re
    from concurrent.futures import ThreadPoolExecutor
    from PIL import Image
    cli = os.environ.get('KICAD_ROOT', 'C:/Program Files/KiCad/10.0') + '/bin/kicad-cli.exe'
    W, H = 4000, 3400
    def edge(txt):
        """bounds of Edge.Cuts, the shape the picture without any 3D model shows"""
        xs, ys = [], []
        for m in re.finditer(r'\n\t\(gr_(line|arc|rect)\n(.*?)\n\t\)', txt, re.S):
            if '"Edge.Cuts"' not in m[2]: continue
            p = [(float(a), float(b)) for a, b in re.findall(r'\((?:start|mid|end) ([-\d.]+) ([-\d.]+)\)', m[2])]
            if m[1] == 'arc': p = arcpts(*p)
            xs += [q[0] for q in p]; ys += [q[1] for q in p]
        return min(xs), min(ys), max(xs), max(ys)
    def one(job):
        name, side = job; path = ROOT + 'pcb/' + BOARDS[name]; txt = open(path + '.kicad_pcb', encoding='utf-8').read()
        x0, y0, x1, y1 = edge(txt)
        with tempfile.TemporaryDirectory() as d:          # copies: the board files stay as they are
            full = txt.replace('${KIPRJMOD}', os.path.abspath(os.path.dirname(path)).replace('\\', '/'))
            full = re.sub(r'\(model "[^"]*Topre[^"]*"', '(model "none"', full)          # EC: the housings would hide the electrodes
            open(d + '/full.kicad_pcb', 'w', encoding='utf-8').write(full)
            open(d + '/bare.kicad_pcb', 'w', encoding='utf-8').write(re.sub(r'\(model "[^"]*"', '(model "none"', txt))
            for f in ('full', 'bare'):          # same size: the margin around the board is a fixed number of pixels
                subprocess.run([cli, 'pcb', 'render', '-o', '%s/%s.png' % (d, f), '--side', side, '--background', 'transparent', '-w', str(W), '--height', str(H),
                                '--quality', 'basic', '%s/%s.kicad_pcb' % (d, f)], check=True, capture_output=True)
            im = Image.open(d + '/full.png').convert('RGBA'); im.load()
            bb = Image.open(d + '/bare.png').convert('RGBA').getchannel('A').point(lambda a: 255 * (a > 128)).getbbox()
        s = (bb[2] - bb[0]) / (x1 - x0); ox, oy = bb[0], bb[1]          # px per mm, the board's corner
        assert abs((bb[3] - bb[1]) / (y1 - y0) / s - 1) < .01, 'the picture is not to scale: ' + name
        px = (lambda x: ox + (x - x0) * s) if side == 'top' else (lambda x: ox + (x1 - x) * s)
        py = lambda y: oy + (y - y0) * s
        c = im.getbbox(); a = im.crop(c); w = 1800 if name != 'scan_module' else 900
        a = a.resize((w, round(a.height * w / a.width)), Image.LANCZOS); a.save(OUT + '%s_%s.webp' % (name, side), quality=80)
        for n, (b, sd, (cx, cy), wmm) in CLOSE.items():
            if (b, sd) != job: continue
            q = Image.new('RGBA', im.size); q.alpha_composite(im); hw, hh = wmm * s / 2, wmm * s * 3 / 8
            q = q.crop(tuple(round(v) for v in (px(cx) - hw, py(cy) - hh, px(cx) + hw, py(cy) + hh)))
            if q.width > 1000: q = q.resize((1000, 750), Image.LANCZOS)
            q.save(OUT + 'close_%s.webp' % n, quality=80); print(' ', n, q.size)
        left = x0 + (c[0] - ox) / s if side == 'top' else x1 - (c[0] - ox) / s          # board x at the picture's left edge
        print(name, side, a.size, os.path.getsize(OUT + '%s_%s.webp' % (name, side)))
        return '%s_%s' % job, dict(size=a.size, x=round(left, 3), y=round(y0 + (c[1] - oy) / s, 3), w=round((c[2] - c[0]) / s * (1 if side == 'top' else -1), 3), h=round((c[3] - c[1]) / s, 3))
    f = OUT + 'boards.json'; info = json.load(open(f)) if os.path.exists(f) else {}
    with ThreadPoolExecutor(4) as ex: info.update(ex.map(one, [(n, sd) for n in names for sd in ('top', 'bottom')]))
    open(f, 'w', newline='\n').write(json.dumps(info, indent=1, sort_keys=True) + '\n')

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); what = sys.argv[1:] or ['plans', 'boards']
    if 'plans' in what:
        for sd in ('left', 'right'):
            svg('plate_mx_' + sd, ['plate/mx_%s_plate.dxf' % sd], '#b98f33')
            svg('plate_ec_' + sd, ['plate/ec_%s_gasket_plate.dxf' % sd], '#b98f33')
        svg('foam_bottom', ['case_foam/sage60_left_foam.dxf', 'case_foam/sage60_right_foam.dxf'], '#5d636b')
        svg('foam_plate', ['case_foam/sage60_left_plate_foam.dxf', 'case_foam/sage60_right_plate_foam.dxf'], '#5d636b')
        svg('mcu_cover', ['mcu_cover/sage60_left_mcu_cover.dxf', 'mcu_cover/sage60_right_mcu_cover.dxf'], '#6a4228', gap=30)
    if 'boards' in what: boards([w for w in what if w in BOARDS] or list(BOARDS))
