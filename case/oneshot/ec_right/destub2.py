import pcbnew, sys, json, re
b = pcbnew.LoadBoard(sys.argv[1]); d = json.load(open(sys.argv[2])); mm = pcbnew.ToMM; n = 0
for v in d['violations']:
    if v['type'] not in ('track_dangling', 'via_dangling'): continue
    i = v['items'][0]; m = re.search(r'\[(.*?)\].*?([\d.]+) mm', i['description']); net = re.search(r'\[(.*?)\]', i['description']).group(1)
    best = None
    for t in b.GetTracks():
        if t.GetNetname() != net: continue
        if v['type'] == 'track_dangling' and t.GetClass() == 'PCB_TRACK' and m and abs(mm(t.GetLength()) - float(m.group(2))) < 2e-3:
            dist = min(abs(mm(p.x) - i['pos']['x']) + abs(mm(p.y) - i['pos']['y']) for p in (t.GetStart(), t.GetEnd()))
        elif v['type'] == 'via_dangling' and t.GetClass() == 'PCB_VIA':
            dist = abs(mm(t.GetPosition().x) - i['pos']['x']) + abs(mm(t.GetPosition().y) - i['pos']['y'])
        else: continue
        if best is None or dist < best[0]: best = (dist, t)
    if best and best[0] < 0.05: b.Delete(best[1]); n += 1
print('removed', n)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[3])
