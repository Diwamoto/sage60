import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1]); n = 0
for it in range(20):
    tr = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
    pads = [p for f in b.GetFootprints() for p in f.Pads()]
    vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
    def touched(t, pt):
        L = t.GetLayer()
        for o in tr:
            if o is not t and o.GetNetCode() == t.GetNetCode() and o.GetLayer() == L and (o.GetStart() == pt or o.GetEnd() == pt or o.HitTest(pt, 0)): return True
        for v in vias:
            if v.GetNetCode() == t.GetNetCode() and v.HitTest(pt, 0): return True
        for p in pads:
            if p.GetNetCode() == t.GetNetCode() and p.IsOnLayer(L) and p.HitTest(pt): return True
        return False
    dead = [t for t in tr if t.GetNetname() != 'GND' and not (touched(t, t.GetStart()) and touched(t, t.GetEnd()))]
    if not dead: break
    for t in dead: b.Delete(t); n += 1
print('removed', n)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[2])
