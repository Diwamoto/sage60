import pcbnew, json, sys
S = sys.argv[1]
b = pcbnew.LoadBoard(sys.argv[3] if len(sys.argv) > 3 else S + '/ecr_stage3.kicad_pcb')
r = json.load(open(sys.argv[4] if len(sys.argv) > 4 else S + '/routes.json'))
mm = pcbnew.FromMM; V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
nets = b.GetNetsByName()
lay = {'F.Cu': pcbnew.F_Cu, 'B.Cu': pcbnew.B_Cu}
for x1, y1, x2, y2, w, L, n in r['tracks']:
    if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6: continue
    t = pcbnew.PCB_TRACK(b); t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2)); t.SetWidth(mm(w)); t.SetLayer(lay[L]); t.SetNet(nets[n]); b.Add(t)
for x, y, d, n in r['vias']:
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(mm(d)); v.SetDrill(mm(0.4)); v.SetNet(nets[n]); b.Add(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[2])
print('tracks', len(b.GetTracks()))
