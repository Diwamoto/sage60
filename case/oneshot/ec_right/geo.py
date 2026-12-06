import pcbnew,sys,json
b=pcbnew.LoadBoard(sys.argv[1]); mm=pcbnew.ToMM
out={'tracks':[], 'vias':[], 'pads':[], 'zones':[], 'edges':[]}
for t in b.GetTracks():
    if t.GetClass()=='PCB_VIA': out['vias'].append([mm(t.GetPosition().x),mm(t.GetPosition().y),mm(t.GetWidth(pcbnew.F_Cu)),t.GetNetname()])
    else: out['tracks'].append([mm(t.GetStart().x),mm(t.GetStart().y),mm(t.GetEnd().x),mm(t.GetEnd().y),mm(t.GetWidth()),t.GetLayerName(),t.GetNetname()])
for fp in b.GetFootprints():
    for p in fp.Pads():
        poly=p.GetEffectivePolygon(pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu)
        rings=[]
        for i in range(poly.OutlineCount()):
            o=poly.Outline(i); rings.append([[mm(o.CPoint(j).x),mm(o.CPoint(j).y)] for j in range(o.PointCount())])
        out['pads'].append([fp.GetReference(),p.GetNumber(),p.GetNetname(),[l for l in ('F.Cu','B.Cu') if p.IsOnLayer(pcbnew.F_Cu if l=='F.Cu' else pcbnew.B_Cu)],rings, p.GetAttribute()])
for z in b.Zones():
    for lay in z.GetLayerSet().Seq():
        fp=z.GetFilledPolysList(lay) if z.HasFilledPolysForLayer(lay) else None
        rings=[]
        if fp:
            for i in range(fp.OutlineCount()):
                o=fp.Outline(i); rings.append([[mm(o.CPoint(j).x),mm(o.CPoint(j).y)] for j in range(o.PointCount())])
        ol=z.Outline(); outl=[[mm(ol.Outline(0).CPoint(j).x),mm(ol.Outline(0).CPoint(j).y)] for j in range(ol.Outline(0).PointCount())]
        out['zones'].append([z.GetNetname(),b.GetLayerName(lay),rings,outl,z.GetAssignedPriority()])
for d in b.GetDrawings():
    if d.GetLayerName()=='Edge.Cuts':
        if d.GetShape()==pcbnew.SHAPE_T_SEGMENT: out['edges'].append(['l',mm(d.GetStart().x),mm(d.GetStart().y),mm(d.GetEnd().x),mm(d.GetEnd().y)])
        elif d.GetShape()==pcbnew.SHAPE_T_ARC: out['edges'].append(['a',mm(d.GetStart().x),mm(d.GetStart().y),mm(d.GetArcMid().x),mm(d.GetArcMid().y),mm(d.GetEnd().x),mm(d.GetEnd().y)])
        else: out['edges'].append(['?',d.GetShapeStr()])
out['fp_edges']=[]
for f in b.GetFootprints():
    pts=[]
    for d in f.GraphicalItems():
        if d.GetLayerName()=='Edge.Cuts':
            pts+=[[mm(p.x),mm(p.y)] for p in (d.GetStart(),d.GetEnd())] + ([[mm(d.GetArcMid().x),mm(d.GetArcMid().y)]] if d.GetShape()==pcbnew.SHAPE_T_ARC else [])
    if pts: out['fp_edges'].append([f.GetReference(),pts])
json.dump(out,open(sys.argv[2],'w'))
print({k:len(v) for k,v in out.items()})
