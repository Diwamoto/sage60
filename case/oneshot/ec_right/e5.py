import json,re,sys,math
sys.path.insert(0,'.')
from casegeo import *
S=sys.argv[1]
s=open(S+'/ecr_stage1.kicad_pcb').read()
H=[]
for m in re.finditer(r'\n\t\(footprint "[^"]*ecs_pad[^"]*"\n\t\t\(layer "[^"]+"\)(.*?)\n\t\)', s, re.S):
    a = re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', m.group(1))
    x,y,r=float(a.group(1)),float(a.group(2)),float(a.group(3) or 0)
    H.append(affinity.rotate(box(x-9.3,y-9.1,x+9.3,y+9.1),-r,origin=(x,y)))   # KiCad y down: angle sign flips
pcb=Polygon(json.load(open(S+'/ecr_edges.json'))['poly'])
hous=unary_union(H)
ball=Point(138.669,146.588).buffer(17+5)
j1=box(168,135,173,158)
best=[]
for x in np.arange(85,165,0.25):
    for y in np.arange(100,135,0.25):
        p=Point(x,y)
        if not pcb.contains(p): continue
        d=min(hous.distance(p)-2.5, pcb.exterior.distance(p)-3.0, ball.distance(p)-2.5, j1.distance(p)-3)
        best.append((d,x,y))
best.sort(reverse=True)
print(best[:15])
