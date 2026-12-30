"""drop the leftovers DRC calls dangling (not those the board had before): tidy.py in.kicad_pcb drc_before.json drc.json out.kicad_pcb"""
import json, sys
import pcbnew
key = lambda i: (i['description'], round(i['pos']['x'], 1), round(i['pos']['y'], 1))
D = lambda f: [i for v in json.load(open(f, encoding='utf-8'))['violations'] if v['type'] in ('track_dangling', 'via_dangling') for i in v['items']]
old = {key(i) for i in D(sys.argv[2])}; ids = {i['uuid'] for i in D(sys.argv[3]) if key(i) not in old}
b = pcbnew.LoadBoard(sys.argv[1]); t = [t for t in b.GetTracks() if t.m_Uuid.AsString() in ids]
assert len(t) == len(ids), (len(t), ids)
for x in t: b.Delete(x)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[4]); print('dropped', len(ids))