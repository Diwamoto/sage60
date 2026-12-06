"""stage 2: rip up what the mirror broke -> routing copy + DSN"""
import pcbnew, json, math, sys
S, IN, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
mm, MM = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(IN)
poly = json.load(open(S + '/ecr_edges.json'))['poly']
def inside(p):
    x, y = p; c = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
def dseg(p, a, b2):
    ax, ay = a; bx, by = b2; px, py = p; dx, dy = bx - ax, by - ay
    t = 0 if dx == dy == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)
def edge_d(p): return min(dseg(p, a, b2) for a, b2 in zip(poly, poly[1:] + poly[:1]))
def ok(p, w): return inside(p) and edge_d(p) > w / 2 + 0.4
MCU = lambda p: p[0] < 80.5 and 44 < p[1] < 119            # XIAO, scan module, JST, switch: all their wiring is redone
BUNDLE = lambda p: p[1] > 117.5 and p[0] < 157               # the front column bundle ran through the trackball
dele = []
for t in b.GetTracks():
    net = t.GetNetname()
    if t.GetClass() == 'PCB_VIA':
        p = (mm(t.GetPosition().x), mm(t.GetPosition().y)); pts = [p]; w = mm(t.GetWidth(pcbnew.F_Cu))
    else:
        pts = [(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]; w = mm(t.GetWidth())
        pts += [((pts[0][0] * (4 - k) + pts[1][0] * k) / 4, (pts[0][1] * (4 - k) + pts[1][1] * k) / 4) for k in (1, 2, 3)]
    if (net == 'ROW4' and all(p[1] < 130 for p in pts)) or any(MCU(p) for p in pts) or not all(ok(p, w) for p in pts) or (net.startswith('COL') and all(BUNDLE(p) for p in pts[:2])):
        dele.append(t)
print('tracks/vias deleted', len(dele), 'of', len(b.GetTracks()))
for t in dele: b.Delete(t)
for z in list(b.Zones()):
    if z.GetNetname() != 'GND': b.Delete(z)          # the small pad fills at U1 (redone by the router's own pads)
b.Delete(b.FindFootprintByReference('H5'))
b.Save(OUT)
