"""after the reroute some old vias join one layer only (DRC via_dangling): replace each with tracks on that layer to its centre
usage: via2track.py in drc.json out   (KiCad's python)"""
import pcbnew, sys, json
b = pcbnew.LoadBoard(sys.argv[1]); mm, FM = pcbnew.ToMM, pcbnew.FromMM
for v in json.load(open(sys.argv[2]))['violations']:
    if v['type'] != 'via_dangling': continue
    x, y = v['items'][0]['pos']['x'], v['items'][0]['pos']['y']
    V = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA' and abs(mm(t.GetPosition().x) - x) < 0.01 and abs(mm(t.GetPosition().y) - y) < 0.01]
    assert len(V) == 1, (x, y)
    c = V[0].GetPosition(); r = V[0].GetWidth(pcbnew.F_Cu) // 2; net = V[0].GetNetname()
    ends = [(p, t.GetLayer(), t.GetWidth()) for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == net
            for p in (t.GetStart(), t.GetEnd()) if (p - c).EuclideanNorm() <= r]
    assert len({L for _, L, _ in ends}) == 1, (net, x, y)
    b.Delete(V[0])
    for p, L, w in ends:
        if p == c: continue
        t = pcbnew.PCB_TRACK(b); t.SetStart(p); t.SetEnd(c); t.SetWidth(w); t.SetLayer(L); t.SetNet(b.GetNetsByName()[net]); b.Add(t)
    print('via', net, (x, y), '->', len(ends), 'track ends')
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[3])
