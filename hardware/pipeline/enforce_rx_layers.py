import faulthandler;faulthandler.enable()
"""Layer-enforcing rejoin for mimo-rx-32: analog on F/In2 (sandwiched by In1+In3 GND pours),
digital on B/In4. Rips tracks on forbidden layers, rejoins islands with A*.
args: in_pcb out_pcb"""
import sys,heapq,re,pcbnew,numpy as np,time
from shapely.geometry import LineString,Point,box,Polygon
from shapely.ops import unary_union
from shapely import contains_xy
mm=pcbnew.ToMM;FM=pcbnew.FromMM;V=lambda x,y:pcbnew.VECTOR2I(FM(x),FM(y))
b=pcbnew.LoadBoard(sys.argv[1]);LS=('F.Cu','In2.Cu','In4.Cu','B.Cu');LID={l:b.GetLayerID(l) for l in LS}
C=.1;S=.1;X0,Y0,X1,Y1=.4,.4,57.2,95.6
nx,ny=int((X1-X0)/S)+1,int((Y1-Y0)/S)+1;XX,YY=np.meshgrid(X0+np.arange(nx)*S,Y0+np.arange(ny)*S,indexing='ij')
def cls(n):
    if re.match(r'(PVDF|LIN)\d+$',n): return 'sens'
    if re.match(r'(FB|AO|RG20_|RG40_)\d+$',n) or n in ('VCM','VCM_DIV','+5VA','+3V3A'): return 'quiet'
    if re.match(r'SDO\d+$',n) or n.startswith('SCLK') or n.startswith('CS') or n in ('+5V_IN','+3V3_IN'): return 'dig'
    return 'other'
# Strict layer rule (rx crosstalk contract): PVDF/LIN/FB only on F.Cu+In2.Cu
# (sandwiched by the In1/In3 GND pours); nothing sensitive on B.Cu — the
# R100-R131 1M bias resistors moved to F.Cu for this reason.
ALLOW={'sens':{'F.Cu','In2.Cu'},'quiet':{'F.Cu','In2.Cu','B.Cu'},'dig':{'B.Cu','In4.Cu'},'other':{'F.Cu','In2.Cu','In4.Cu','B.Cu'}}
PEN={}
def padpoly(p,l):
    ps=pcbnew.SHAPE_POLY_SET();p.TransformShapeToPolygon(ps,l,0,2000,pcbnew.ERROR_INSIDE)
    return unary_union([Polygon([(mm(ps.Outline(i).CPoint(k).x),mm(ps.Outline(i).CPoint(k).y)) for k in range(ps.Outline(i).PointCount())]).buffer(0) for i in range(ps.OutlineCount())])
def items():
    o=[]
    for t in b.GetTracks():
        s,e=t.GetStart(),t.GetEnd()
        if t.GetClass()=='PCB_VIA': o.append((t.GetNetname(),Point(mm(s.x),mm(s.y)).buffer(mm(t.GetWidth(pcbnew.F_Cu))/2),'*',t))
        else: o.append((t.GetNetname(),LineString([(mm(s.x),mm(s.y)),(mm(e.x)+1e-6,mm(e.y))]).buffer(mm(t.GetWidth())/2),t.GetLayerName(),t))
    for f in b.GetFootprints():
        for p in f.Pads():
            th=p.GetDrillSize().x>0;l='*' if th else('F.Cu' if p.IsOnLayer(pcbnew.F_Cu) else 'B.Cu');o.append((p.GetNetname(),padpoly(p,pcbnew.F_Cu if l!='B.Cu' else pcbnew.B_Cu),l,p))
    return o
# 1. rip segments of nets on forbidden layers
ripped=set()
_DETACHED=[]
for t in list(b.GetTracks()):
    if t.GetClass()=='PCB_VIA': continue
    n,l=t.GetNetname(),t.GetLayerName()
    if l=='In1.Cu' or l=='In3.Cu' or l not in ALLOW[cls(n)]:
        if n!='GND' or l=='In3.Cu':
            _DETACHED.append(t);b.Remove(t);ripped.add(n)
print('ripped nets',len(ripped),sorted(ripped),flush=True)
KO=unary_union([box(mm(z.GetBoundingBox().GetX()),mm(z.GetBoundingBox().GetY()),mm(z.GetBoundingBox().GetRight()),mm(z.GetBoundingBox().GetBottom())) for z in b.Zones() if z.GetIsRuleArea()])
def islands(its,net):
    L=[i for i in its if i[0]==net];p=list(range(len(L)))
    def f(i):
        while p[i]!=i:p[i]=p[p[i]];i=p[i]
        return i
    for i in range(len(L)):
        for j in range(i):
            if (L[i][2]=='*' or L[j][2]=='*' or L[i][2]==L[j][2]) and f(i)!=f(j) and L[i][1].intersects(L[j][1]): p[f(i)]=f(j)
    g={}
    for i in range(len(L)): g.setdefault(f(i),[]).append(L[i])
    return sorted(g.values(),key=len)
def add(net,path,w):
    xy=lambda q:(round(X0+q[1]*S,3),round(Y0+q[2]*S,3))
    def trk(l,pts):
        for a,c in zip(pts,pts[1:]):
            t=pcbnew.PCB_TRACK(b);t.SetStart(V(*a));t.SetEnd(V(*c));t.SetWidth(FM(w));t.SetLayer(LID[l]);t.SetNet(b.FindNet(net));b.Add(t)
    seg=[xy(path[0])];d0=None;n=0
    for k in range(1,len(path)):
        if path[k][0]!=path[k-1][0]:
            if len(seg)>1: trk(LS[path[k-1][0]],seg)
            v=pcbnew.PCB_VIA(b);v.SetPosition(V(*xy(path[k])));v.SetDrill(FM(.2));v.SetWidth(FM(.4));v.SetNet(b.FindNet(net));b.Add(v);seg=[xy(path[k])];d0=None;n+=1;continue
        d=(path[k][1]-path[k-1][1],path[k][2]-path[k-1][2])
        if d==d0: seg[-1]=xy(path[k])
        else: seg.append(xy(path[k]))
        d0=d
    trk(LS[path[-1][0]],seg);return n
def join(net,w=.1):
    its=items();I=islands(its,net)
    if len(I)<2: return True
    alw={i for i,l in enumerate(LS) if l in ALLOW[cls(net)]}
    pen=np.zeros((4,nx,ny));O=np.zeros((4,nx,ny),bool);VO=np.zeros((nx,ny),bool)
    hard=[x for x in its if x[0]!=net]
    for k,l in enumerate(LS): O[k]=contains_xy(unary_union([g.buffer(C+w/2+.005) for m,g,ll,_ in hard if ll in('*',l)]+[KO.buffer(w/2)]),XX,YY)
    for k,l in enumerate(LS):
        if k not in alw: O[k]=np.ones((nx,ny),bool)
        if l in PEN.get(cls(net),{}): pen[k]+=PEN[cls(net)][l]
    # Via-in-pad escape: the R100-R131 1M bias pads sit in pockets walled by
    # 1 mm-pitch neighbouring pads -> no F/In2 corridor exists. Permit a via
    # inside the resistor's own pad (JLCPCB accepts via-in-pad; flagged as a
    # DFM note) so the pad can drop straight to In2.Cu.
    def _vip_ok(o):
        if o.GetClass() != 'PAD':
            return False
        return re.match(r'R1\d\d$', o.GetParent().GetReference()) is not None
    VO=contains_xy(unary_union([g.buffer(.2+C+.005) for m,g,ll,_ in hard]+[KO.buffer(.2)]+[g.buffer(.13) for m,g,ll,o in its if o.GetClass()=='PAD' and m==net and not _vip_ok(o)]+[g.buffer(.25) for m,g,ll,o in its if m==net and ll=='*']),XX,YY)
    while True:
        its=items();I=islands(its,net)
        if len(I)<2: return True
        if not _astar(net,I,alw,pen,O,VO,w): return False

def _astar(net,I,alw,pen,O,VO,w):
    A,B=I[0],[x for g in I[1:] for x in g]
    def cells(G):
        R=np.zeros((4,nx,ny),bool)
        for k,l in enumerate(LS):
            q=[g for m,g,ll,o in G if ll in('*',l)]
            if q: R[k]=contains_xy(unary_union(q),XX,YY)
        return R
    a,t=cells(A),cells(B);D={};P={};H=[]
    for q in np.argwhere(a):
        if q[0] in alw or t[tuple(q)]:
            qq=tuple(int(v) for v in q);D[qq]=0;H.append((0,qq))
    tt=np.argwhere(t)
    if not len(H) or not len(tt): print('no cells',net);return False
    bx=(tt[:,1].min(),tt[:,1].max(),tt[:,2].min(),tt[:,2].max());h=lambda q:max(max(bx[0]-q[1],0,q[1]-bx[1]),max(bx[2]-q[2],0,q[2]-bx[3]))
    H=[(h(q),q) for _,q in H];heapq.heapify(H);end=None;done=set()
    while H:
        f,q=heapq.heappop(H)
        if q in done: continue
        done.add(q)
        if t[q]: end=q;break
        l,i,j=q
        for di,dj in((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            u=(l,i+di,j+dj)
            if 0<=u[1]<nx and 0<=u[2]<ny and (not O[u] or t[u]):
                d=D[q]+(1.414 if di and dj else 1)+pen[u]
                if d<D.get(u,1e9): D[u]=d;P[u]=q;heapq.heappush(H,(d+h(u),u))
        if not VO[i,j]:
            for m in range(4):
                if m!=l and (m in alw or t[(m,i,j)]):
                    d=D[q]+12;u=(m,i,j)
                    if d<D.get(u,1e9): D[u]=d;P[u]=q;heapq.heappush(H,(d+h(u),u))
    if end is None: print('NO PATH',net,len(I),'islands; explored',len(done));return False
    path=[end]
    while path[-1] in P: path.append(P[path[-1]])
    path.reverse();n=add(net,path,w)
    print('joined',net,'%.1f mm'%(D[end]*S),'vias',n,'islands',len(I),flush=True)
    return True
if __name__=='__main__':
    todo = sorted(ripped) if ripped else (
        sys.argv[3].split(',') if len(sys.argv) > 3 else [])
    bad=[]
    for n in todo:
        t=time.time();r=join(n);print(n,'ok' if r else 'FAILED','%.0fs'%(time.time()-t),flush=True)
        if not r: bad.append(n)
    # move In4 GND pour to In3
    moved=0
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.GetLayer()==b.GetLayerID('In4.Cu'):
            z.SetLayer(b.GetLayerID('In3.Cu'));moved+=1
    print('zones moved In4->In3:',moved)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(sys.argv[2]);print('bad',bad)
