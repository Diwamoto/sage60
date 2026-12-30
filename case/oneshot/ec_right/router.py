"""tiny 2-layer grid router for the EC right PCB: connects the islands of each net (geo json from geo.py) -> routes json
usage: router.py geo.json edges.json out.json"""
import json, sys, math, heapq, time, os
import numpy as np, shapely
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union, nearest_points
from scipy.spatial import cKDTree

g = json.load(open(sys.argv[1])); board = Polygon(json.load(open(sys.argv[2]))['poly'])
RES, CLR, EDGE, VIA_R, VIA_COST = 0.2, 0.2, 0.3, 0.4, 12.0
WIDTH = {'BAT': 0.3, 'Net-(Bluetooth1--)': 0.3, '3.3V': 0.3}
LAY = ('F.Cu', 'B.Cu')
SENSE_EXTRA = float(os.environ.get('SENSE_EXTRA', 0))      # 2026-12-14 sense fix (oneshot/ec_right_sense); 0 = as before
SENSE_COST = float(os.environ.get('SENSE_COST', 20))
SENS = lambda n: n.startswith('COL') or n == 'DISCHARGE' or n in os.environ.get('SENS_NETS', '').split(',')   # SENS_NETS: oneshot/ec_right_cable
AGGR = lambda n: n.startswith('ROW') or n in ('SCLK', 'CS', 'SDIO', 'MOTION')
SKIP = lambda n: n in ('', 'COL6') or n.startswith('unconnected')
# ---- copper items
items = []           # (net, {layer: geom})
for t in g['tracks']:
    items.append((t[6], {t[5]: LineString([(t[0], t[1]), (t[2], t[3])]).buffer(t[4] / 2, quad_segs=4)}))
for v in g['vias']:
    c = Point(v[0], v[1]).buffer(v[2] / 2, quad_segs=8); items.append((v[3], {L: c for L in LAY}))
elec = []; holes = []
for p in g['pads']:
    geo = unary_union([Polygon(r).buffer(0) for r in p[4] if len(r) > 2])
    lays = p[3] or list(LAY)
    items.append((p[2], {L: geo for L in lays}))
    if p[0].startswith('SW') and p[0] != 'SW32' and p[1] == '3' and 'F.Cu' in p[3]: elec.append(geo.centroid)   # (SW32: the power switch)
    if p[0].startswith('H'): holes.append(geo.centroid)
if os.environ.get('GNDMODE'):
    for z in g['zones']:
        if z[0] == 'GND':
            for r in z[2]:
                if len(r) > 2: items.append(('GND', {z[1]: Polygon(r).buffer(0)}))
# electrode discs: no new copper under / round the keys (both layers)
HOLE_R = [float(v) for v in os.environ.get('HOLE_R', '2.8,2.8').split(',')]     # track centre to a screw hole, F / B (oneshot/ec_gasket: 1.5,2.55)
discs = {'F.Cu': unary_union([c.buffer(7.0) for c in elec] + [h.buffer(HOLE_R[0]) for h in holes]), 'B.Cu': unary_union([c.buffer(6.6) for c in elec] + [h.buffer(HOLE_R[1]) for h in holes])}   # keys (B: the pour keepout r 6.56) and the screw heads / bosses
own = {}
for p in g['pads']:
    if p[0].startswith('SW') and p[0] != 'SW32' and p[1] in ('1', '2') and p[2]:
        c = unary_union([Polygon(r).buffer(0) for r in p[4] if len(r) > 2]).centroid
        own.setdefault(p[2], []).append(min(elec, key=lambda e: e.distance(c)))
# islands per net (union-find over overlapping items)
par = list(range(len(items)))
def find(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
bynet = {}
for i, (n, _) in enumerate(items): bynet.setdefault(n, []).append(i)
for n, ids in bynet.items():
    if SKIP(n): continue
    for a in range(len(ids)):
        for b in range(a + 1, len(ids)):
            ia, ib = items[ids[a]][1], items[ids[b]][1]
            if any(L in ib and ia[L].intersects(ib[L]) for L in ia): par[find(ids[a])] = find(ids[b])
# ---- grid
x0, y0, x1, y1 = board.bounds; x0 -= 1; y0 -= 1
NX, NY = int((x1 - x0) / RES) + 3, int((y1 - y0) / RES) + 3
gx, gy = np.meshgrid(x0 + np.arange(NX) * RES, y0 + np.arange(NY) * RES, indexing='ij')
def rast(geom):
    out = np.zeros((NX, NY), bool)
    if geom.is_empty: return out
    a, b, c, d = geom.bounds
    i0, i1 = max(0, int((a - x0) / RES) - 1), min(NX, int((c - x0) / RES) + 2)
    j0, j1 = max(0, int((b - y0) / RES) - 1), min(NY, int((d - y0) / RES) + 2)
    shapely.prepare(geom)
    out[i0:i1, j0:j1] = shapely.contains_xy(geom, gx[i0:i1, j0:j1], gy[i0:i1, j0:j1])
    return out
netgeo = {}      # net -> layer -> geom
for n, ld in items:
    for L, q in ld.items(): netgeo.setdefault(n, {}).setdefault(L, []).append(q)
netgeo = {n: {L: unary_union(v) for L, v in d.items()} for n, d in netgeo.items()}
def keyn(n): return '__nonet__' if SKIP(n) and n != 'COL6' else n
t0 = time.time()
TR = {}; VR = {}            # per net, per layer: blocked rasters for a new 0.25 track / a via (others' copper + clearance)
for n, d in netgeo.items():
    for L in LAY:
        q = d.get(L)
        TR[n, L] = rast(q.buffer(0.125 + CLR + 0.07, quad_segs=4)) if q is not None else np.zeros((NX, NY), bool)
        VR[n, L] = rast(q.buffer(VIA_R + CLR + 0.07, quad_segs=4)) if q is not None else np.zeros((NX, NY), bool)
cntT = {L: sum(TR[n, L].astype(np.int16) for n in netgeo) for L in LAY}
cntV = {L: sum(VR[n, L].astype(np.int16) for n in netgeo) for L in LAY}
from shapely.geometry import MultiPoint
slots = unary_union([MultiPoint(p).convex_hull for _, p in g.get('fp_edges', [])])      # footprint cutouts (U2's slot)
inside_t = rast(board.buffer(-(0.2 + EDGE)).difference(slots.buffer(0.2 + EDGE))); inside_v = rast(board.buffer(-(VIA_R + EDGE)).difference(slots.buffer(VIA_R + EDGE)))
disc = {L: rast(discs[L]) for L in LAY}
ownr = {n: {'F.Cu': rast(unary_union([c.buffer(7.0) for c in cs]))} for n, cs in own.items()}   # F only (no B copper under a key)
print('rasters %.1fs grid %dx%d' % (time.time() - t0, NX, NY))
routes = {'tracks': [], 'vias': []}
def add_geom(n, L, geom, w):
    d = netgeo.setdefault(n, {}); d[L] = unary_union([d.get(L, Polygon()), geom])
    for R, cnt, buf in ((TR, cntT, 0.125 + CLR + 0.07), (VR, cntV, VIA_R + CLR + 0.07)):
        r = rast(geom.buffer(buf, quad_segs=4)); old = R.get((n, L), np.zeros((NX, NY), bool))
        new = r & ~old; R[n, L] = old | r; cnt[L] += new.astype(np.int16)
def route(n, src, dst, w, soft):
    """multi-source dijkstra/A* from src cells (layer, i, j) to dst cells"""
    blk = {}; pen = [0.0, 0.0]
    for k, L in enumerate(LAY):
        if w > 0.26:
            b = rast(unary_union([d[L] for m, d in netgeo.items() if m != n and L in d]).buffer(w / 2 + CLR + 0.07, quad_segs=4))
        else: b = (cntT[L] - TR[n, L].astype(np.int16)) > 0
        od = ownr.get(n, {}).get(L)
        blk[k] = b | ~inside_t | (disc[L] & ~od if od is not None else disc[L])
        if SENSE_EXTRA and (SENS(n) or AGGR(n)):     # extra gap: sense nets (COL, amp input) vs nets that switch during a read
            q = [d[L] for m, d in netgeo.items() if (AGGR(m) if SENS(n) else SENS(m)) and L in d]   # a cost, not a ban: pads 2.54 apart
            if q: pen[k] = pen[k] + SENSE_COST * rast(unary_union(q).buffer(w / 2 + CLR + 0.07 + SENSE_EXTRA, quad_segs=4))   # must still be escaped
    vb = ((cntV['F.Cu'] - VR[n, 'F.Cu'].astype(np.int16)) > 0) | ((cntV['B.Cu'] - VR[n, 'B.Cu'].astype(np.int16)) > 0) | ~inside_v | disc['F.Cu'] | disc['B.Cu']
    if not isinstance(pen[0], float): soft = [pen[k] + (soft[k] if soft is not None else 0) for k in range(2)]
    goal = set(dst)
    for (k, i, j) in dst: blk[k][i, j] = False
    for (k, i, j) in src: blk[k][i, j] = False
    tree = cKDTree(np.array([(i, j) for _, i, j in dst]))
    h = lambda i, j: tree.query((i, j))[0]
    best = {}; prev = {}; pq = []
    for s in src: best[s] = 0.0; heapq.heappush(pq, (h(s[1], s[2]), 0.0, s))
    D8 = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]
    while pq:
        f, c, s = heapq.heappop(pq)
        if c > best.get(s, 1e18): continue
        if s in goal:
            path = [s]
            while path[-1] in prev: path.append(prev[path[-1]])
            return path[::-1]
        k, i, j = s
        for di, dj, cc in D8:
            a, b = i + di, j + dj
            if 0 <= a < NX and 0 <= b < NY and not blk[k][a, b]:
                if di and dj and (blk[k][i + di, j] or blk[k][i, j + dj]): continue
                nc = c + cc * (1 + (soft[k][a, b] if soft is not None else 0) + 4.0 * disc[LAY[k]][a, b])   # cross a key's disc (own pad) as short as possible
                t = (k, a, b)
                if nc < best.get(t, 1e18): best[t] = nc; prev[t] = s; heapq.heappush(pq, (nc + h(a, b), nc, t))
        if not vb[i, j]:
            t = (1 - k, i, j)
            if not blk[1 - k][i, j] and c + VIA_COST < best.get(t, 1e18):
                best[t] = c + VIA_COST; prev[t] = s; heapq.heappush(pq, (c + VIA_COST + h(i, j), c + VIA_COST, t))
    return None
def cells(geomd, shrink=0.0):
    out = []
    for k, L in enumerate(LAY):
        q = geomd.get(L)
        if q is None: continue
        q = q.buffer(-shrink) if shrink else q
        r = rast(q)
        out += [(k, i, j) for i, j in zip(*np.nonzero(r))]
    return out
def to_xy(c): return (x0 + c[1] * RES, y0 + c[2] * RES)
def emit(n, path, w, srcg, dstg):
    pts = [to_xy(c) for c in path]; ks = [c[0] for c in path]
    segs = []; cur = [pts[0]]; ck = ks[0]
    for p, k in zip(pts[1:], ks[1:]):
        if k != ck:
            routes['vias'].append([cur[-1][0], cur[-1][1], 0.8, n]); add_geom(n, 'F.Cu', Point(cur[-1]).buffer(0.4), 0.8); add_geom(n, 'B.Cu', Point(cur[-1]).buffer(0.4), 0.8)
            segs.append((ck, cur)); cur = [cur[-1]]; ck = k
        else: cur.append(p)
    segs.append((ck, cur))
    # hook the ends onto the copper they start / end in (the grid cell centre is only near it)
    def hook(p, L, gd):
        q = gd.get(L)
        if q is None or q.contains(Point(p)): return None
        return nearest_points(q.buffer(-0.02), Point(p))[0].coords[0]
    a = hook(segs[0][1][0], LAY[segs[0][0]], srcg); b = hook(segs[-1][1][-1], LAY[segs[-1][0]], dstg)
    if a: segs[0] = (segs[0][0], [a] + segs[0][1])
    if b: segs[-1] = (segs[-1][0], segs[-1][1] + [b])
    newg = {L: [] for L in LAY}
    for k, P in segs:
        P = list(LineString(P).simplify(0.01).coords) if len(P) > 1 else P
        for u, v in zip(P, P[1:]):
            routes['tracks'].append([u[0], u[1], v[0], v[1], w, LAY[k], n])
            gq = LineString([u, v]).buffer(w / 2, quad_segs=4); add_geom(n, LAY[k], gq, w); newg[LAY[k]].append(gq)
    for p in [r for r in routes['vias'] if r[3] == n]:
        for L in LAY: newg[L].append(Point(p[0], p[1]).buffer(0.4))
    return {L: unary_union(v) for L, v in newg.items()}
# ---- which connections
islands = {}
for i, (n, _) in enumerate(items):
    if SKIP(n): continue
    islands.setdefault(n, {}).setdefault(find(i), []).append(i)
todo = []
for n, isl in islands.items():
    if len(isl) > 1 and n != 'GND': todo.append(n)
# GND: only J1's pad (on the tongue the pour may not reach it): join it to the nearest GND copper
j1g = [i for i, (n, _) in enumerate(items) if n == 'GND' and any(p[0] == 'J1' for p in g['pads'] if p[2] == 'GND')]
order = ['ROW4', 'BAT', 'Net-(Bluetooth1--)', 'ADC', 'DISCHARGE', 'POWER', 'EN', 'SEL0', 'SEL1', 'SEL2', 'COL0', 'COL1', 'COL2', 'COL3', 'COL4', 'COL5', 'ROW0', 'ROW1', 'ROW2', 'ROW3', '3.3V', 'SCLK', 'CS', 'SDIO', 'MOTION']
if len(sys.argv) > 4: order = sys.argv[4].split(',')
todo = [n for n in order if n in todo] + [n for n in todo if n not in order]
print('nets to route', [(n, len(islands[n])) for n in todo])
COLS = unary_union([netgeo[n][L] for n in netgeo if n.startswith('COL') for L in netgeo[n]])
softcol = rast(COLS.buffer(2.0))
fails = []
for n in (['GND'] if os.environ.get('GNDMODE') else todo + ([] if os.environ.get('NOGND') else ['GND'])):
    w = WIDTH.get(n, 0.25)
    soft = [softcol * 3.0] * 2 if n in ('SCLK', 'CS', 'SDIO', 'MOTION', '3.3V') else None    # keep the sensor's SPI off the analog column lines
    if n == 'GND' and not os.environ.get('GNDMODE'):
        pad = [p for p in g['pads'] if p[0] == 'J1' and p[2] == 'GND'][0]
        pg = unary_union([Polygon(r) for r in pad[4]])
        srcg = {L: pg for L in LAY}
        dstg = {L: netgeo['GND'][L].difference(pg.buffer(0.01)) for L in LAY}
        groups = [srcg, dstg]
    else:
        groups = []
        for root, ids in islands[n].items():
            d = {}
            for i in ids:
                for L, q in items[i][1].items(): d.setdefault(L, []).append(q)
            groups.append({L: unary_union(v) for L, v in d.items()})
        groups.sort(key=lambda gd: -sum(q.area for q in gd.values()))
    # connect group 0 to the rest one by one (nearest first)
    con = groups[0]; rest = groups[1:]
    while rest:
        t1 = time.time()
        src = cells(con)
        dst = []; owner = {}
        for gi, gd in enumerate(rest):
            cs = cells(gd); dst += cs
            for c in cs: owner[c] = gi
        path = route(n, src, dst, w, soft)
        if path is None:
            fails.append(n); print('FAIL', n); break
        gi = owner[path[-1]]
        ng = emit(n, path, w, con, rest[gi])
        con = {L: unary_union([con.get(L, Polygon()), rest[gi].get(L, Polygon()), ng[L]]) for L in LAY}
        rest.pop(gi)
        pass
json.dump(routes, open(sys.argv[3], 'w'))
print('FAILS=' + ','.join(fails)); print('tracks', len(routes['tracks']), 'vias', len(routes['vias']), 'fails', fails)
