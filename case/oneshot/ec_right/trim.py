"""trim dangling tracks back to the last point where something of their net touches them (delete if nothing but the other end)"""
import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1]); n = 0
for it in range(30):
    trs = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
    vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
    pads = [p for f in b.GetFootprints() for p in f.Pads()]
    def hits(t, pt):
        L, nc = t.GetLayer(), t.GetNetCode()
        if any(o is not t and o.GetNetCode() == nc and o.GetLayer() == L and o.HitTest(pt, 0) for o in trs): return True
        if any(v.GetNetCode() == nc and v.HitTest(pt, 0) for v in vias): return True
        return any(p.GetNetCode() == nc and p.IsOnLayer(L) and p.HitTest(pt) for p in pads)
    changed = False; dels = []; sets = []
    for t in trs:
        if t.GetNetname() in ('GND', ''): continue
        s, e = t.GetStart(), t.GetEnd(); hs, he = hits(t, s), hits(t, e)
        if hs and he: continue
        if not hs and not he: continue          # floating whole piece: leave (not a stub of a connection)
        E, O = (s, e) if not hs else (e, s)
        d = pcbnew.VECTOR2I(O.x - E.x, O.y - E.y); L2 = float(d.x) ** 2 + float(d.y) ** 2
        cands = []                               # points of other same-net copper lying on this track
        for o in trs:
            if o is t or o.GetNetCode() != t.GetNetCode() or o.GetLayer() != t.GetLayer(): continue
            for q in (o.GetStart(), o.GetEnd()):
                if t.HitTest(q, 0): cands.append(q)
        for v in vias:
            if v.GetNetCode() == t.GetNetCode() and t.HitTest(v.GetPosition(), 0): cands.append(v.GetPosition())
        for p in pads:
            if p.GetNetCode() == t.GetNetCode() and p.IsOnLayer(t.GetLayer()) and t.HitTest(p.GetPosition(), 0): cands.append(p.GetPosition())
        par = lambda q: ((q.x - E.x) * d.x + (q.y - E.y) * d.y) / L2 if L2 else 1
        cands = [q for q in cands if par(q) < 0.999]
        if not cands: dels.append(t)
        else:
            q = min(cands, key=par); P = pcbnew.VECTOR2I(int(E.x + d.x * par(q)), int(E.y + d.y * par(q)))
            sets.append((t, s == E, P))
        n += 1; changed = True
    for t, st, P in sets: t.SetStart(P) if st else t.SetEnd(P)
    for t in dels: b.Delete(t)
    if not changed: break
print('trimmed/removed', n)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[2])
