"""EC gasket boards, the whole run for one side in a work folder W (s0.kicad_pcb = the board before; s0..s5.kicad_pro beside it):
board.py -> geo -> router -> ecr_apply -> trim -> destub -> DRC -> tidy -> DRC (s5.kicad_pcb, drc5.json).  venv python: run.py left|right W [nets in order]"""
import collections, json, os, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); CASE = os.path.join(HERE, '..', '..'); R = os.path.join(HERE, '..', 'ec_right')
sys.path.insert(0, CASE)
from geo import outline
side, W = sys.argv[1], os.path.abspath(sys.argv[2]); order = sys.argv[3] if len(sys.argv) > 3 else 'ROW4,ROW0,ROW1,ROW2,ROW3,COL2,COL3'
K = os.environ.get('KICAD_ROOT', 'C:/Program Files/KiCad/10.0') + '/bin/'; w = lambda n: os.path.join(W, n)
def go(*a, **env):
    t = time.time(); e = {k: v for k, v in os.environ.items() if not (a[0].startswith(K) and k == 'PYTHONPATH')}
    r = subprocess.run(a, capture_output=True, text=True, encoding='utf-8', errors='replace', env={**e, **env})
    print('%-14s %4.0f s  %s' % (os.path.basename(a[1] if a[1].endswith('.py') else a[0]), time.time() - t, r.stdout.strip()[-400:].replace('\n', ' | ')))
    if r.returncode: print(r.stderr[-1500:]); raise SystemExit(1)
    return r.stdout
kpy = K + 'python.exe'
if not os.path.exists(w('geo1.json')): go(kpy, os.path.join(HERE, 'board.py'), side, w('s0.kicad_pcb'), w('s1.kicad_pcb'))
if not os.path.exists(w('geo1.json')): go(kpy, os.path.join(R, 'geo.py'), w('s1.kicad_pcb'), w('geo1.json'))
json.dump({'poly': [(x, -y) for x, y in outline(w('s1.kicad_pcb'))[0].exterior.coords]}, open(w('edges1.json'), 'w'))
go(sys.executable, os.path.join(R, 'router.py'), w('geo1.json'), w('edges1.json'), w('routes.json'), order, SENSE_EXTRA='1.0', NOGND='1', HOLE_R='1.5,2.55')
def snap():
    """the router starts anywhere inside the old copper: put the loose ends on the old track's centre line"""
    from shapely.geometry import LineString, Point
    g, r = json.load(open(w('geo1.json'))), json.load(open(w('routes.json'))); q = lambda p: (round(p[0], 4), round(p[1], 4)); n = 0
    deg = collections.Counter((t[6], t[5], q(t[i:i + 2])) for t in r['tracks'] for i in (0, 2)); via = {(v[3], q(v[:2])) for v in r['vias']}
    for t in r['tracks']:
        for i in (0, 2):
            p = t[i:i + 2]
            if deg[t[6], t[5], q(p)] > 1 or (t[6], q(p)) in via: continue
            c = [LineString([o[:2], o[2:4]]) for o in g['tracks'] if o[6] == t[6] and o[5] == t[5]]
            c = min(c, key=lambda l: l.distance(Point(p)), default=None)
            if c is not None and 1e-6 < c.distance(Point(p)) < .2: t[i:i + 2] = c.interpolate(c.project(Point(p))).coords[0]; n += 1
    json.dump(r, open(w('routes.json'), 'w')); print('snapped', n)
snap()
go(kpy, os.path.join(R, 'ecr_apply.py'), W, w('s2.kicad_pcb'), w('s1.kicad_pcb'), w('routes.json'))
go(kpy, os.path.join(R, 'trim.py'), w('s2.kicad_pcb'), w('s3.kicad_pcb'))
go(kpy, os.path.join(R, 'destub.py'), w('s3.kicad_pcb'), w('s4.kicad_pcb'))
go(K + 'kicad-cli.exe', 'pcb', 'drc', '--format', 'json', '--all-track-errors', '-o', w('drc4.json'), w('s4.kicad_pcb'))
for i in range(5):                                              # dropping a via can leave its track loose: again until nothing new dangles
    r = go(kpy, os.path.join(HERE, 'tidy.py'), w('s4.kicad_pcb'), w('drc0.json'), w('drc4.json'), w('s5.kicad_pcb'))
    go(K + 'kicad-cli.exe', 'pcb', 'drc', '--format', 'json', '--all-track-errors', '-o', w('drc5.json'), w('s5.kicad_pcb'))
    if r.strip().endswith('dropped 0'): break
    shutil.copy(w('s5.kicad_pcb'), w('s4.kicad_pcb')); shutil.copy(w('drc5.json'), w('drc4.json'))
def load(n):
    d = json.load(open(w(n), encoding='utf-8')); return d, collections.Counter((v['type'], v['severity']) for v in d['violations'])
(d0, c0), (d4, c4) = load('drc0.json'), load('drc5.json')
print('unconnected %d -> %d' % (len(d0['unconnected_items']), len(d4['unconnected_items'])))
for k in sorted(set(c0) | set(c4)): print('  %-34s %3d -> %3d' % (' '.join(k), c0[k], c4[k]))
key = lambda v: (v['type'], tuple(sorted((i['description'], round(i['pos']['x'], 1), round(i['pos']['y'], 1)) for i in v['items'])))
seen = {key(v) for v in d0['violations']}
for v in [v for v in d4['violations'] if key(v) not in seen][:25]: print('  NEW', v['severity'], v['type'], [(i['description'][:70], round(i['pos']['x'], 2), round(i['pos']['y'], 2)) for i in v['items']])
for u in d4['unconnected_items'][:12]: print('  OPEN', [(i['description'][:60], round(i['pos']['x'], 2), round(i['pos']['y'], 2)) for i in u['items']])
