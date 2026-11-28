"""EC 左 PCB に、上ケースへ M2 で留める耳4か所と M2 の穴6か所を入れる（一回限り。再実行すると二重に入る）。

KiCad の Python で動かす（numpy / shapely は case/kicad_site）:
  <KiCad python> case/oneshot/ec_ears.py pcb/ec/main/ec.kicad_pcb
あとで kicad-cli pcb drc --refill-zones --save-board（本番フォルダだと止まることがあるのでコピーで回して戻す）。
座標は KiCad（y 下向き）。位置の決め方はメモリ sage60-ec-case（MX 左の外形 +2mm に耳 φ8＋すき間＋壁が入る所）。

耳は「縁に垂直な幅 8 の長方形＋半径 4 の半円」のタブ。付け根は R1.5 で丸め、3mm より狭い隙間（E1 と段差の間）は埋める。
Edge.Cuts は元の線・円弧を残し、耳のまわり（中心から半径 zr の円の中）だけ線と円弧で描き直す。
"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'kicad_site')); sys.path.insert(0, os.path.join(HERE, '..'))
import pcbnew
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union, nearest_points, linemerge
from emit import _fit

EARS = [(84.6, 49.0678), (157.0, 45.85), (174.05, 157.4), (50.9, 130.6)]   # PCB の外へ耳を足す
HULL = {2: 8.0, 3: 8.0}    # 角の耳（E3・E4）は円と角まわりの PCB（中心から 8 以内）の凸包＝縁から円へ直線で伸ばす。へこみ無し（ユーザー指示 2026-11-25）
STEP = {0: (92.0, 45.0678)}                          # E1 は段差の上の辺 y45.1 をそのまま左へ伸ばした形（耳の上端を 45.1 に揃えた）
INNER = [(95.6, 130.6), (180.6, 117.1)]   # 今の PCB の中に開けるだけ（ワッシャ・ボスが配線から 3 以上離れる位置）
EAR_R, FILLET = 4.0, 1.5
FP_LIB = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/MountingHole.pretty'
FP = 'MountingHole_2.2mm_M2'
Q = 64

mm, MM = pcbnew.ToMM, pcbnew.FromMM
def V(p): return pcbnew.VECTOR2I(MM(p[0]), MM(p[1]))
def P(v): return (mm(v.x), mm(v.y))

b = pcbnew.LoadBoard(sys.argv[1])
FPS = [pcbnew.FootprintLoad(FP_LIB, FP) for _ in EARS + INNER]          # 盤面をいじる前に読む（後だと SWIG が壊れて落ちる）
n0 = 1 + max([int(f.GetReference()[1:]) for f in b.GetFootprints() if f.GetReference()[:1] == 'H' and f.GetReference()[1:].isdigit()] or [0])

sp = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(sp, True)
pcb = Polygon([P(sp.Outline(0).CPoint(i)) for i in range(sp.Outline(0).PointCount())])

def tab(k, c):
    if k in STEP:
        x1, y0 = STEP[k]; y1 = pcb.bounds[3]
        from shapely.geometry import box
        return unary_union([Point(c).buffer(EAR_R, Q), box(c[0] - EAR_R, c[1], x1, c[1] + 6), box(c[0], y0, x1, c[1] + 6)])
    if k in HULL:                                                       # 縁と半径 HULL の円の交点 2 つから耳の円へ接線を引く（PCB の内側の点は使わない＝段差が出ない）
        ps = pcb.exterior.intersection(Point(c).buffer(HULL[k], Q).exterior)
        assert len(ps.geoms) == 2, ps
        return unary_union([Point(c).buffer(EAR_R, Q), ps]).convex_hull
    f = nearest_points(pcb.exterior, Point(c))[0]
    ux, uy = c[0] - f.x, c[1] - f.y; L = math.hypot(ux, uy); ux, uy = ux / L, uy / L
    a = (f.x - ux, f.y - uy)                                            # 1mm 内側から
    nx, ny = -uy * EAR_R, ux * EAR_R
    rect = Polygon([(a[0] + nx, a[1] + ny), (c[0] + nx, c[1] + ny), (c[0] - nx, c[1] - ny), (a[0] - nx, a[1] - ny)])
    return rect.union(Point(c).buffer(EAR_R, Q))

edges = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
def geom(d):
    if d.GetShape() == pcbnew.SHAPE_T_SEGMENT: return LineString([P(d.GetStart()), P(d.GetEnd())])
    return LineString([P(d.GetStart()), P(d.GetArcMid()), P(d.GetEnd())])

new = pcb
plan = []
for k, c in enumerate(EARS):
    t = tab(k, c)
    for zr in [x / 2 for x in range(16, 40)]:                           # 境界が直線だけを横切る半径を探す
        z = Point(c).buffer(zr, Q)
        fr = 0.5 if k in HULL else FILLET                                # 凸包の継ぎ目はほぼ真っ直ぐなので R0.5（ルーター φ1）で足りる
        local = pcb.union(t).buffer(fr, Q).buffer(-fr, Q).intersection(t.buffer(fr + 1.0, Q))   # 耳のまわりだけ（円で切ると継ぎ目の R が欠けて段差になる）
        cand = new.union(local)
        if not Point(c).buffer(zr - 0.4).contains(cand.symmetric_difference(new).buffer(-1e-3)): continue   # 縁に沿った幅0の切れ端は無視
        cross = [d for d in edges if geom(d).intersects(z.exterior)]
        if cross and all(d.GetShape() == pcbnew.SHAPE_T_SEGMENT for d in cross): break
    else:
        raise SystemExit('no clean zone for %s' % (c,))
    new = Polygon(cand.exterior); plan.append((c, z, zr))
assert new.buffer(0.01).contains(pcb)

def seg(p, q):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.05))
    s.SetStart(V(p)); s.SetEnd(V(q)); b.Add(s)
def arc(p, m, q):
    s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_ARC); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.05))
    s.SetArcGeometry(V(p), V(m), V(q)); b.Add(s)
def emit(run):
    ch = LineString([run[0], run[-1]])
    if max(ch.distance(Point(q)) for q in run) < 0.03: return seg(run[0], run[-1])   # ほぼ直線の短い並びは線1本
    for cv in _fit(run, 0.02):
        if cv[0] == 'arc': arc(*cv[1:])
        elif cv[0] == 'line': seg(*cv[1:])
        else: [seg(p, q) for p, q in zip(cv[1], cv[1][1:])]            # 円弧に乗らない所（ほぼ無い）は折れ線

assert all(not a[1].intersects(b_[1]) for i, a in enumerate(plan) for b_ in plan[i + 1:])   # 円どうしは重ならない
kept = 0
for c, z, zr in plan:
    snaps = []
    for d in edges:                                                      # 盤面を変えた後に GetDrawings を呼ぶと SWIG が壊れるので最初の一覧を使う
        g = geom(d)
        if not g.intersects(z) or Point(c).distance(g) > zr: continue
        if d.GetShape() == pcbnew.SHAPE_T_SEGMENT and g.intersects(z.exterior):
            for part in getattr(g.difference(z), 'geoms', [g.difference(z)]):   # 円の外の部分だけ残す
                if part.length > 1e-3:
                    seg(*list(part.coords)); kept += 1
                    snaps += [q for q in part.coords if abs(math.dist(q, c) - zr) < 0.05]
        b.Remove(d)
    pieces = new.exterior.intersection(z)
    pieces = linemerge(pieces) if pieces.geom_type == 'MultiLineString' else pieces
    for pc in getattr(pieces, 'geoms', [pieces]):
        pts = list(pc.coords)
        pts[0] = min(snaps, key=lambda s: math.dist(s, pts[0])); pts[-1] = min(snaps, key=lambda s: math.dist(s, pts[-1]))
        run = [pts[0]]
        for a, q in zip(pts, pts[1:]):                                   # 長い区間は線、短い区間の並びは円弧に当てる
            if math.dist(a, q) >= 1.0:
                if len(run) > 1: emit(run)
                seg(a, q); run = [q]
            else:
                run.append(q)
        if len(run) > 1: emit(run)

for i, (x, y) in enumerate(EARS + INNER):
    f = FPS[i]; f.SetReference('H%d' % (n0 + i)); f.SetPosition(V((x, y))); b.Add(f)
b.Save(sys.argv[1])
print('area %.1f -> %.1f' % (pcb.area, new.area), 'zone r', [zr for _, _, zr in plan])
