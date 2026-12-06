import json,sys,math
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union, polygonize
S=sys.argv[1]
C=245.84; DX,DY=3.61412,24.1128
ec=json.load(open(S+'/ec_geo.json'))['edges']; mx=json.load(open(S+'/mxr_geo.json'))['edges']
def pts(e): return [(e[i],e[i+1]) for i in range(1,len(e),2)]
def arcpts(a,m,b,n=24):
    (x1,y1),(x2,y2),(x3,y3)=a,m,b
    d=2*(x1*(y2-y3)+x2*(y3-y1)+x3*(y1-y2)); ux=((x1*x1+y1*y1)*(y2-y3)+(x2*x2+y2*y2)*(y3-y1)+(x3*x3+y3*y3)*(y1-y2))/d; uy=((x1*x1+y1*y1)*(x3-x2)+(x2*x2+y2*y2)*(x1-x3)+(x3*x3+y3*y3)*(x2-x1))/d
    r=math.hypot(x1-ux,y1-uy); a1=math.atan2(y1-uy,x1-ux); a2=math.atan2(y2-uy,x2-ux); a3=math.atan2(y3-uy,x3-ux)
    def norm(t): return t%(2*math.pi)
    s13=norm(a3-a1); s12=norm(a2-a1)
    sw= s13 if s12<s13 else s13-2*math.pi
    return [(ux+r*math.cos(a1+sw*i/n), uy+r*math.sin(a1+sw*i/n)) for i in range(n+1)]
def items(E,tf):
    out=[]
    for e in E:
        p=[tf(q) for q in pts(e)]
        out.append((e[0],p, LineString(p if e[0]=='l' else arcpts(*p))))
    return out
A=items(ec,lambda q:(C-q[0],q[1])); M=items(mx,lambda q:(q[0]+DX,q[1]+DY))
import shapely
poly=lambda I: max(polygonize(unary_union(shapely.set_precision(shapely.GeometryCollection([i[2] for i in I]),0.005))), key=lambda g:g.area)
sys.path.insert(0,'.')
from casegeo import outline, B
from shapely import affinity
ecr=affinity.affine_transform(outline(B+'ec/main/ec.kicad_pcb')[0],[-1,0,0,-1,C,0])
mxr=affinity.affine_transform(outline(B+'mx/right/mx_right.kicad_pcb')[0],[1,0,0,-1,DX,DY])
# mirrored MX left in this frame = mirrored EC minus ear lobes... use MX right modifications region: box
from shapely.geometry import box
reg=box(100,123.5,180,170)          # ball + tongue region (EC right KiCad)
R=unary_union([ecr.difference(reg), mxr.intersection(reg)]).buffer(0)
R=max(getattr(R,'geoms',[R]),key=lambda g:g.area)
keep=[i for i in A+M if R.boundary.buffer(0.08).contains(i[2])]
# dedupe overlaps (same item from both)
U=[];
for i in sorted(keep,key=lambda i:-i[2].length):
    if not any(j[2].buffer(0.02).contains(i[2]) for j in U): U.append(i)
cov=unary_union([i[2] for i in U]); miss=R.boundary.difference(cov.buffer(0.08))
print('R area',round(R.area,1),'ecr',round(ecr.area,1),'items',len(U),'uncovered len',round(miss.length,3), miss.bounds if not miss.is_empty else '')
for g in getattr(miss,'geoms',[miss]):
    c=list(g.coords); assert LineString([c[0],c[-1]]).hausdorff_distance(g)<0.01, c
    # snap ends to the nearest existing item ends
    ends=[q for i in U for q in (i[1][0],i[1][-1])]
    sn=lambda p: min(ends,key=lambda q:math.dist(p,q))
    a,b=sn(c[0]),sn(c[-1]); print('added line',a,b); U.append(('l',[a,b],LineString([a,b])))
from collections import Counter
cnt=Counter((round(q[0],3),round(q[1],3)) for i in U for q in (i[1][0],i[1][-1]))
print('odd ends',[k for k,v in cnt.items() if v!=2])
json.dump({'edges':[[i[0]]+[c for q in i[1] for c in q] for i in U],'poly':list(R.exterior.coords)},open(S+'/ecr_edges.json','w'))
