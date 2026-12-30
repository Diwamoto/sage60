"""EC plates for the sheet-metal order (JLCCNC wants a 3D model, not DXF, 2026-12-16):
production/plate/ec_{left,right}_plate.dxf (make_ec.py) -> ec_{left,right}_plate.step, 1.2 mm.
Same route as the MX plate STEPs: DXF -> Edge.Cuts of a throwaway board -> kicad-cli pcb export step --board-only.
Run with KiCad's python:  "C:/Program Files/KiCad/10.0/bin/python.exe" ec_plate_step.py"""
import math, os, re, subprocess, sys, tempfile
import pcbnew

PLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'production', 'plate')
KICAD = os.environ.get('KICAD_ROOT', 'C:/Program Files/KiCad/10.0')   # KiCad's install folder
CLI = KICAD + '/bin/kicad-cli.exe'
T = 1.2

def entities(path):
    v = open(path, encoding='utf-8').read().split('\n')
    pairs = list(zip(v[0::2], v[1::2]))
    ents, cur = [], None
    for c, x in pairs:
        if c.strip() == '0':
            cur = {'kind': x.strip()}; ents.append(cur)
        elif cur is not None:
            cur[int(c)] = x.strip()
    return [e for e in ents if e['kind'] in ('LINE', 'ARC', 'CIRCLE')]

P = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(-y))   # DXF y up -> KiCad y down (STEP export flips it back)

def board(dxf, t):
    b = pcbnew.NewBoard(tempfile.mktemp(suffix='.kicad_pcb'))
    b.GetDesignSettings().SetBoardThickness(pcbnew.FromMM(t))
    for e in entities(dxf):
        s = pcbnew.PCB_SHAPE(b); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(0.05))
        f = lambda k: float(e[k])
        if e['kind'] == 'LINE':
            s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(P(f(10), f(20))); s.SetEnd(P(f(11), f(21)))
        elif e['kind'] == 'CIRCLE':
            s.SetShape(pcbnew.SHAPE_T_CIRCLE); s.SetCenter(P(f(10), f(20))); s.SetEnd(P(f(10) + f(40), f(20)))
        else:                                                    # ARC: CCW from 50 to 51 (deg), y up
            cx, cy, r, a0, a1 = f(10), f(20), f(40), f(50), f(51)
            a1 += 360 if a1 <= a0 else 0
            pt = lambda a: P(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
            s.SetShape(pcbnew.SHAPE_T_ARC); s.SetArcGeometry(pt(a0), pt((a0 + a1) / 2), pt(a1))
        b.Add(s)
    return b

def z_and_xy(step):
    pts = [tuple(map(float, m)) for m in re.findall(r"CARTESIAN_POINT\('',\(([-\d.E+]+),([-\d.E+]+),([-\d.E+]+)\)\)", open(step, encoding='utf-8').read())]
    xs, ys, zs = zip(*[q for q in pts if q[:2] != (0.0, 0.0)])      # leave out the axis placements at the origin
    return (min(zs), max(zs)), (min(xs), max(xs)), (min(ys), max(ys))

if __name__ == '__main__':
    for side in sys.argv[1:] or ('left', 'right'):
        dxf, step = (os.path.join(PLATE, '%s_plate.%s' % (side if side.startswith('mx_') else 'ec_' + side, x)) for x in ('dxf', 'step'))      # mx_left / mx_right too
        t = T
        for _ in range(2):             # the body leaves out copper + mask (1.2 board -> 1.11 body): export, then pad by the shortfall
            with tempfile.TemporaryDirectory() as d:
                pcb = os.path.join(d, 'ec_%s_plate.kicad_pcb' % side)
                open(os.path.join(d, 'ec_%s_plate.kicad_pro' % side), 'w').write('{}')
                board(dxf, t).Save(pcb)
                subprocess.run([CLI, 'pcb', 'export', 'step', '--board-only', '-f', '-o', step, pcb], check=True, capture_output=True)
            z0, z1 = z_and_xy(step)[0]
            t += T - (z1 - z0)
        e = entities(dxf)
        xs = [float(v) for x in e for k, v in x.items() if k in (10, 11) and x['kind'] == 'LINE']
        ys = [float(v) for x in e for k, v in x.items() if k in (20, 21) and x['kind'] == 'LINE']
        (z0, z1), (sx0, sx1), (sy0, sy1) = z_and_xy(step)
        assert abs(z1 - z0 - T) < 1e-3, (z0, z1)
        assert max(abs(sx0 - min(xs)), abs(sx1 - max(xs)), abs(sy0 - min(ys)), abs(sy1 - max(ys))) < 0.01, 'STEP xy != DXF xy (mirrored?)'
        print('%s: %.2f x %.2f x %.2f mm -> %s' % (side, sx1 - sx0, sy1 - sy0, z1 - z0, os.path.relpath(step)))
