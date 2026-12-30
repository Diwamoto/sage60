"""EC boards for the gasket mount (one-shot, 2026-12-30; user: PCB screwed to the plate, MX case shared).
Outline = the MX board's (no ears, the magnet notch; right: without the MX's J1 tongue), the old mounting holes off, 11 x M2
(2.2 NPTH) at ec_gasket_plate.SCREWS.  Tracks in the way (hole 1.1 + 0.25 on F.Cu, screw head 2.0 + 0.1 on B.Cu, new board edge
0.35) lose just that stretch; router.py joins the nets again.
usage (KiCad's python): board.py left|right in.kicad_pcb out.kicad_pcb"""
import ast, math, os, sys
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
side, src, dst = sys.argv[1:4]
tree = ast.parse(open(os.path.join(HERE, '..', '..', 'ec_gasket_plate.py'), encoding='utf-8').read())
SCREWS = [ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == 'SCREWS'][0][side]
SX, SY = (3.61412 if side == 'left' else -3.61412), 24.1128                  # make_ec.EC_SHIFT: EC (Fusion) + shift = MX
MX = os.path.join(ROOT, 'pcb', 'mx', side, 'mx.kicad_pcb' if side == 'left' else 'mx_right.kicad_pcb')
FPL = os.environ.get('KICAD_ROOT', 'C:/Program Files/KiCad/10.0') + '/share/kicad/footprints/MountingHole.pretty'
F_LIM, B_LIM, E_LIM = 1.1 + .25, 2.0 + .1, .35
mm, FM = pcbnew.ToMM, pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(FM(x), FM(y))
P = lambda v: (mm(v.x), mm(v.y))
H = [(x - SX, -(y - SY)) for (x, y), _ in SCREWS]                            # KiCad EC
new = [pcbnew.FootprintLoad(FPL, 'MountingHole_2.2mm_M2') for _ in H]        # before the board is touched (SWIG)
m = pcbnew.LoadBoard(MX)
edge = []
for d in m.GetDrawings():
    if d.GetLayer() != pcbnew.Edge_Cuts: continue
    T = lambda v: (mm(v.x) - SX, mm(v.y) + SY)
    if d.GetShape() == pcbnew.SHAPE_T_ARC: edge.append([T(d.GetStart()), T(d.GetArcMid()), T(d.GetEnd())])
    else: assert d.GetShape() == pcbnew.SHAPE_T_SEGMENT, d.GetShapeStr(); edge.append([T(d.GetStart()), T(d.GetEnd())])
b = pcbnew.LoadBoard(src)
old = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
if side == 'right':                                                          # as oneshot/ec_right_cable/cable.py: the tongue off, the front edge straight
    ys = 128.888
    off = [e for e in edge if all(164.9 <= q[0] <= 175.6 and ys - .02 <= q[1] <= 158 for q in e)]
    edge = [e for e in edge if e not in off]
    cnt = {}
    for e in edge:
        for q in (e[0], e[-1]): cnt[round(q[0], 2), round(q[1], 2)] = cnt.get((round(q[0], 2), round(q[1], 2)), 0) + 1
    ends = [q for e in edge for q in (e[0], e[-1]) if cnt[round(q[0], 2), round(q[1], 2)] == 1 and 160 < q[0] < 180]
    print('tongue off', len(off), 'open ends', ends); assert len(ends) == 2, ends
    edge.append(ends)
def arcp(a, c, e, n=24):
    d = 2 * (a[0] * (c[1] - e[1]) + c[0] * (e[1] - a[1]) + e[0] * (a[1] - c[1])); s = lambda q: q[0] ** 2 + q[1] ** 2
    ux = (s(a) * (c[1] - e[1]) + s(c) * (e[1] - a[1]) + s(e) * (a[1] - c[1])) / d; uy = (s(a) * (e[0] - c[0]) + s(c) * (a[0] - e[0]) + s(e) * (c[0] - a[0])) / d
    r = math.hypot(a[0] - ux, a[1] - uy); A, C, E = (math.atan2(q[1] - uy, q[0] - ux) for q in (a, c, e)); t = 2 * math.pi
    sw = (E - A) % t; sw = sw - t if (C - A) % t > sw else sw
    return [(ux + r * math.cos(A + sw * i / n), uy + r * math.sin(A + sw * i / n)) for i in range(n + 1)]
segs = []
for e in edge:
    q = arcp(*e) if len(e) == 3 else e
    segs += list(zip(q, q[1:]))
def dseg(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]; L = dx * dx + dy * dy
    t = max(0., min(1., ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L)) if L else 0.
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
def inside(p):
    c = False
    for (x1, y1), (x2, y2) in segs:
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1: c = not c
    return c
def bad(p, hw, layers):
    if any(math.dist(p, h) < (B_LIM if pcbnew.B_Cu in layers else F_LIM) + hw for h in H): return True
    return not inside(p) or min(dseg(p, *s) for s in segs) < E_LIM + hw
for d in old: b.Delete(d)
for f in [f for f in b.GetFootprints() if f.GetReference()[:1] == 'H' and f.GetReference()[1:].isdigit()]: b.Delete(f)
cut, nets = 0, {}
items = list(b.GetTracks()); add = []; dele = []
for t in items:
    n = t.GetNetname()
    if t.GetClass() == 'PCB_VIA':
        if bad(P(t.GetPosition()), mm(t.GetWidth(pcbnew.F_Cu)) / 2, (pcbnew.F_Cu, pcbnew.B_Cu) if n != 'GND' else (pcbnew.F_Cu,)): dele.append(t); nets[n] = nets.get(n, 0) + 1
        continue
    s, e, hw = P(t.GetStart()), P(t.GetEnd()), mm(t.GetWidth()) / 2; L = math.dist(s, e); k = max(1, int(L / .1))
    lay = (t.GetLayer(),) if n != 'GND' else (pcbnew.F_Cu,)                  # GND may run under a screw head
    ok = [not bad((s[0] + (e[0] - s[0]) * i / k, s[1] + (e[1] - s[1]) * i / k), hw, lay) for i in range(k + 1)]
    if all(ok): continue
    assert t.GetClass() == 'PCB_TRACK', 'an arc track is in the way'
    dele.append(t); nets[n] = nets.get(n, 0) + 1; i = 0
    while i <= k:
        if ok[i]:
            j = i
            while j < k and ok[j + 1]: j += 1
            if (j - i) * L / k > .3: add.append((s if i == 0 else (s[0] + (e[0] - s[0]) * i / k, s[1] + (e[1] - s[1]) * i / k), e if j == k else (s[0] + (e[0] - s[0]) * j / k, s[1] + (e[1] - s[1]) * j / k), t.GetWidth(), t.GetLayer(), t.GetNet()))
            i = j + 1
        else: i += 1
for u, v, w, l, n in add:
    t = pcbnew.PCB_TRACK(b); t.SetStart(V(*u)); t.SetEnd(V(*v)); t.SetWidth(w); t.SetLayer(l); t.SetNet(n); b.Add(t)
for t in dele: b.Delete(t)
for e in edge:
    d = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_ARC if len(e) == 3 else pcbnew.SHAPE_T_SEGMENT); d.SetLayer(pcbnew.Edge_Cuts); d.SetWidth(FM(.05))
    if len(e) == 3: d.SetArcGeometry(V(*e[0]), V(*e[1]), V(*e[2]))
    else: d.SetStart(V(*e[0])); d.SetEnd(V(*e[1]))
    b.Add(d)
for i, (f, h) in enumerate(zip(new, H), 1): f.SetReference('H%d' % i); f.SetPosition(V(*h)); f.Reference().SetVisible(False); f.Value().SetVisible(False); b.Add(f)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(dst)
print(side, 'cut', nets, '| holes', len(H), '| edges', len(old), '->', len(edge))
