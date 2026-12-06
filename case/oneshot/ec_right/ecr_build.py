"""pcb/ec/main -> pcb/ec/right (stage 1: mirrored copper, new outline, J1; no routing changes yet)"""
import pcbnew, json, math, sys
S = sys.argv[1]; OUT = sys.argv[2]
C = 245.84                                   # x_r = C - x  (EC right KiCad = MX right KiCad + (3.614, 24.113))
DX, DY = 3.61412, 24.1128
mm, MM = pcbnew.ToMM, pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
b = pcbnew.LoadBoard('pcb/ec/main/ec.kicad_pcb')
ctr = V(C / 2, 0); LR = pcbnew.FLIP_DIRECTION_LEFT_RIGHT
for t in b.GetTracks(): t.Mirror(ctr, LR)
for z in b.Zones(): z.Mirror(ctr, LR); z.UnFill()
def cy(fp):
    lay = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
    c = fp.GetCourtyard(lay)
    if not c.OutlineCount():
        P = []
        for g in fp.GraphicalItems():
            if g.GetClass() == 'PCB_SHAPE': P += [(mm(g.GetStart().x), mm(g.GetStart().y)), (mm(g.GetEnd().x), mm(g.GetEnd().y))]
        return P + [(mm(p.GetPosition().x), mm(p.GetPosition().y)) for p in fp.Pads()]
    o = c.Outline(0); return [(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]
def pads_poly(fp):
    out = []
    for p in fp.Pads():
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            if p.IsOnLayer(L):
                s = p.GetEffectivePolygon(L)
                for i in range(s.OutlineCount()):
                    o = s.Outline(i); out.append((p.GetNumber(), L, sorted((round(mm(o.CPoint(j).x), 2), round(mm(o.CPoint(j).y), 2)) for j in range(o.PointCount()))))
    return out
log = []
refs = [f.GetReference() for f in b.GetFootprints()]
for ref in refs:
    fp = b.FindFootprintByReference(ref); x, y = mm(fp.GetPosition().x), mm(fp.GetPosition().y); th = fp.GetOrientationDegrees()
    if ref in ('SW24', 'SW25'): b.Delete(fp); continue
    if 'ecs_pad' in fp.GetFPIDAsString():
        want = sorted((n, L, sorted((round(C - px, 2), py) for px, py in pts)) for n, L, pts in pads_poly(fp))
        fp.SetPosition(V(C - x, y)); fp.SetOrientationDegrees(180 - th)
        got = sorted(pads_poly(fp))
        err = max(max(math.dist(a, bb) for a, bb in zip(sorted(w[2]), sorted(g[2]))) for w, g in zip(want, got))
        log.append((ref, round(err, 3)))
    elif ref.startswith('H'):
        fp.SetPosition(V(C - x, y))
    else:   # U1 U2 Bluetooth1 SW32: real parts, not mirrored: same body footprint mirrored, best orientation
        c0 = cy(fp); tgt = [(C - px, py) for px, py in c0]
        cen = lambda P: (sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P))
        best = None
        for a in ({'Bluetooth1': (th + 180,), 'U1': (th,)}.get(ref) or (th, 180 - th, -th, th + 180)):
            fp.SetOrientationDegrees(a); c1 = cy(fp); (ax, ay), (bx, by) = cen(c1), cen(tgt)
            sh = [(px + bx - ax, py + by - ay) for px, py in c1]
            e = max(min(math.dist(p, q) for q in tgt) for p in sh) + max(min(math.dist(p, q) for q in sh) for p in tgt)
            if best is None or e < best[0] - 1e-3: best = (e, a)
        fp.SetOrientationDegrees(best[1]); c1 = cy(fp); (ax, ay), (bx, by) = cen(c1), cen(tgt)
        if ref == 'U1': ax, ay, bx, by = x, y, C - x, y          # symmetric module: origin = centre
        fp.SetPosition(V(mm(fp.GetPosition().x) + bx - ax, mm(fp.GetPosition().y) + by - ay))
        log.append((ref, 'rot %s -> %s' % (th, best[1]), 'courtyard err %.3f' % best[0], 'pos', round(mm(fp.GetPosition().x), 3), round(mm(fp.GetPosition().y), 3)))
print('\n'.join(map(str, log)))
# J1 from the MX right board, same place relative to the ball
mxr = pcbnew.LoadBoard('pcb/mx/right/mx_right.kicad_pcb')
j = mxr.FindFootprintByReference('J1')
J = pcbnew.FOOTPRINT(j); J.SetParent(b)
nets = {}
for n in ('SCLK', 'CS', '3.3V', 'SDIO', 'MOTION'):
    ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni); nets[n] = ni
nets['GND'] = b.FindNet('GND')
b.Add(J)
J.SetPosition(V(mm(j.GetPosition().x) + DX, mm(j.GetPosition().y) + DY))
for p in J.Pads():
    n = j.FindPadByNumber(p.GetNumber()).GetNetname()
    p.SetNet(nets[n] if n in nets else b.FindNet('') or pcbnew.NETINFO_ITEM(b, ''))
    if n not in nets: p.SetNetCode(0)
print('J1', mm(J.GetPosition().x), mm(J.GetPosition().y), [(p.GetNumber(), p.GetNetname()) for p in J.Pads()])
# outline
for d in list(b.GetDrawings()):
    if d.GetLayerName() == 'Edge.Cuts': b.Delete(d)
    else: d.Mirror(ctr, LR)
E = json.load(open(S + '/ecr_edges.json'))['edges']
ends = []
def snap(p):
    for q in ends:
        if math.dist(p, q) < 0.02: return q
    ends.append(p); return p
for e in E:
    P = [snap((e[i], e[i + 1])) for i in range(1, len(e), 2)]
    s = pcbnew.PCB_SHAPE(b); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.05))
    if e[0] == 'l': s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(*P[0])); s.SetEnd(V(*P[1]))
    else: s.SetShape(pcbnew.SHAPE_T_ARC); s.SetArcGeometry(V(*P[0]), V(*P[1]), V(*P[2]))
    b.Add(s)
b.Save(OUT)
