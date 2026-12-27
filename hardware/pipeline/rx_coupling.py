"""Join the islands of each open net with an A* over F/In2/In3/B. args: in out nets(csv|auto) [rip]"""
import sys,heapq,re,json,subprocess,pcbnew,numpy as np,time
from shapely.geometry import LineString,Point,box,Polygon
from shapely.ops import unary_union
from shapely import contains_xy
mm=pcbnew.ToMM;FM=pcbnew.FromMM;V=lambda x,y:pcbnew.VECTOR2I(FM(x),FM(y))
b=pcbnew.LoadBoard(sys.argv[1]);LS=('F.Cu','In2.Cu','In4.Cu','B.Cu');C=.1;S=.1;X0,Y0,X1,Y1=.4,.4,57.2,95.6
nx,ny=int((X1-X0)/S)+1,int((Y1-Y0)/S)+1;XX,YY=np.meshgrid(X0+np.arange(nx)*S,Y0+np.arange(ny)*S,indexing='ij')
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
KO=unary_union([box(mm(z.GetBoundingBox().GetX()),mm(z.GetBoundingBox().GetY()),mm(z.GetBoundingBox().GetRight()),mm(z.GetBoundingBox().GetBottom())) for z in b.Zones() if z.GetIsRuleArea()])
def islands(its,net):
    L=[i for i in its if i[0]==net];p=list(range(len(L)));vv=[i for i in range(len(L)) if L[i][2]=='*'] if net=='GND' else []
    for i in vv[1:]: p[i]=vv[0]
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
            t=pcbnew.PCB_TRACK(b);t.SetStart(V(*a));t.SetEnd(V(*c));t.SetWidth(FM(w));t.SetLayer(b.GetLayerID(l));t.SetNet(b.FindNet(net));b.Add(t)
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
ALLOW=None;TODO=[];HIST={}
DIG=re.compile(r'(SDO\d+|SCLK|CS_)');VIC=re.compile(r'(PVDF|LIN|FB)\d+$')
def join(net,w=.1,soft=None,last=999):
    its=items();I=islands(its,net)
    if len(I)<2: return True
    if len(I)>=last: print('STUCK',net,len(I),flush=True);return False
    A,B=I[0],[x for g in I[1:] for x in g];pen=np.zeros((4,nx,ny));O=np.zeros((4,nx,ny),bool);VO=np.zeros((nx,ny),bool)
    hard=[x for x in its if x[0]!=net and not(soft and x[0] in soft and not x[3].GetClass()=='PAD')];so=[x for x in its if soft and x[0]!=net and x[0] in soft and x[3].GetClass()!='PAD']
    for k,l in enumerate(LS): O[k]=contains_xy(unary_union([g.buffer(C+w/2+.005) for m,g,ll,_ in hard if ll in('*',l)]+[KO.buffer(w/2)]),XX,YY)
    VO=contains_xy(unary_union([g.buffer(.2+C+.005) for m,g,ll,_ in hard]+[KO.buffer(.2)]+[g.buffer(.13) for m,g,ll,o in its if o.GetClass()=='PAD' and m==net]+[g.buffer(.25) for m,g,ll,o in its if m==net and ll=='*']),XX,YY)
    if DIG.match(net) and False:
        O[0]|=True;O[1]|=True
        near=[g for m,g,ll,_ in its if VIC.match(m) and ll in('*','B.Cu')]
        for k in(2,3): pen[k][contains_xy(unary_union(near).buffer(.75),XX,YY)]+=5
        if GUARD is not None:
            for k in(2,3): pen[k][contains_xy(GUARD,XX,YY)]+=60
        F0=[g for m,g,ll,_ in its if m==net and ll in('*',)]
    PV=np.zeros((nx,ny))
    P2=re.compile(r'(PVDF|LIN)\d+$')
    if DIG.match(net): O[0]|=True;O[1]|=True;opp=[(g,ll) for m,g,ll,_ in its if P2.match(m)];mine=(2,3);oth=(0,1)
    elif P2.match(net): O[2]|=True;O[3]|=True;opp=[(g,ll) for m,g,ll,_ in its if m.startswith('SDO')];mine=(0,1);oth=(2,3)
    else:
        opp=[];mine=oth=()
        if not re.match(r'\+|GAIN|CAL',net): O[2]|=True
    if opp:
        adj={0:('F.Cu',),1:('In2.Cu',),2:('In4.Cu','B.Cu'),3:('In4.Cu','B.Cu')}
        for r,c_ in((.35,30),(.6,12),(1.,5),(1.5,1.5)):
            for k in range(4):
                G=[g for g,ll in opp if ll=='*' or ll in adj[k]]
                if G:
                    M=contains_xy(unary_union(G).buffer(r),XX,YY)
                    if k in mine: pen[k][M]+=c_
                    PV[M]+=c_*2
    if so:
        for lv in sorted({HIST.get(x[0],0) for x in so}):
            for k,l in enumerate(LS):
                G=[g.buffer(C+w/2+.005) for m,g,ll,_ in so if ll in('*',l) and HIST.get(m,0)==lv]
                if G: pen[k][contains_xy(unary_union(G),XX,YY)]+=8+14*lv
        vp=contains_xy(unary_union([g.buffer(.2+C+.005) for m,g,ll,_ in so]),XX,YY)
    def cells(G):
        R=np.zeros((4,nx,ny),bool)
        for k,l in enumerate(LS):
            q=[g for m,g,ll,o in G if ll in('*',l)]
            if q: R[k]=contains_xy(unary_union(q),XX,YY)
        return R
    a,t=cells(A),cells(B);D={};P={};H=[]
    for q in np.argwhere(a): q=tuple(int(v) for v in q);D[q]=0;H.append((0,q))
    tt=np.argwhere(t)
    if not len(H) or not len(tt): print('no cells',net);return False
    # admissible bound: bounding box of target
    bx=(tt[:,1].min(),tt[:,1].max(),tt[:,2].min(),tt[:,2].max());h=lambda q:max(bx[0]-q[1],0,q[1]-bx[1])+0*q[0] if False else max(max(bx[0]-q[1],0,q[1]-bx[1]),max(bx[2]-q[2],0,q[2]-bx[3]))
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
                if m!=l:
                    d=D[q]+12+PV[i,j]+(40 if so and vp[i,j] else 0);u=(m,i,j)
                    if d<D.get(u,1e9): D[u]=d;P[u]=q;heapq.heappush(H,(d+h(u),u))
    if end is None:
        if soft is None and ALLOW: return join(net,w,ALLOW)
        print('NO PATH',net,len(I),'islands; explored',len(done),flush=True);return False
    path=[end]
    while path[-1] in P: path.append(P[path[-1]])
    path.reverse();n=add(net,path,w);cut=set()
    if so:
        new=[x for x in items() if x[0]==net]
        for m,g,l,o in so:
            if any((l=='*' or l2=='*' or l==l2) and g.distance(g2)<C-.002 for _,g2,l2,_ in new): cut.add(m);b.Delete(o)
        TODO.extend(sorted(cut))
        for m in cut: HIST[m]=HIST.get(m,0)+1
    if cut: print('joined',net,'cut',sorted(cut),flush=True)
    R=join(net,w,soft if soft and soft is not ALLOW else None,len(I))
    return R and (cut or True)

import shapely,math
T={('B.Cu','B.Cu'):([.2,.3,.4,.6,.8,1.2,1.8,2.6],[24.3,15.5,11,6.16,3.63,1.32,.297,.0407]),('B.Cu','In4.Cu'):([0,.1,.2,.3,.4,.6,.8,1.2,1.8,2.6],[48.3,39.2,26.4,18.3,13.4,7.62,4.53,1.66,.372,.051]),('F.Cu','F.Cu'):([.2,.3,.4,.6,.8,1.2,1.8],[12,4.36,1.76,.357,.0875,.0066,.00015]),('In2.Cu','In2.Cu'):([.2,.3,.4,.6,.8,1.2,1.8],[20.6,9.88,5.35,1.85,.709,.114,.0077])}
T[('In4.Cu','B.Cu')]=T[('B.Cu','In4.Cu')];T[('In4.Cu','In4.Cu')]=T[('B.Cu','B.Cu')]
def rip(net):
    for t in list(b.GetTracks()):
        if t.GetNetname()==net: b.Delete(t)
def vicpts():
    P={}
    for t in b.GetTracks():
        m=re.match(r'(PVDF|LIN)(\d+)$',t.GetNetname())
        if not m: continue
        s,e=t.GetStart(),t.GetEnd();c=int(m.group(2))
        if t.GetClass()=='PCB_VIA':
            for l in LS: P.setdefault(l,[]).append((mm(s.x),mm(s.y),.3,c))
        else:
            L=mm(t.GetLength());n=max(1,int(L/.1))
            for k in range(n): f=(k+.5)/n;P.setdefault(t.GetLayerName(),[]).append((mm(s.x)+f*mm(e.x-s.x),mm(s.y)+f*mm(e.y-s.y),L/n,c))
    return {l:np.array(v) for l,v in P.items()}
def coup(net,P):
    x=np.zeros(32);G={}
    for t in b.GetTracks():
        if t.GetNetname()!=net: continue
        s,e=t.GetStart(),t.GetEnd()
        if t.GetClass()=='PCB_VIA':
            for l in LS: G.setdefault(l,[]).append(Point(mm(s.x),mm(s.y)))
        else: G.setdefault(t.GetLayerName(),[]).append(LineString([(mm(s.x),mm(s.y)),(mm(e.x)+1e-6,mm(e.y))]))
    for l,g in G.items():
        u=unary_union(g)
        for vl,p in P.items():
            k=(vl,l)
            if k not in T: continue
            d=shapely.distance(shapely.points(p[:,0],p[:,1]),u);ds,v=T[k];c=np.exp(np.interp(np.maximum(d,ds[0]),ds,np.log(v)))*p[:,2];c[d>2.6]=0;np.add.at(x,p[:,3].astype(int),c)
    return x
LIM=1.45;TRY={}
def report(tag):
    P=vicpts();M=np.array([coup(f'SDO{i}',P) for i in range(32)]);r=np.sqrt((M**2).sum(0))/LIM;o=np.argsort(-r)
    print(tag,'channels above own noise',int((r>1).sum()),'worst',[(int(c),round(float(r[c]),1)) for c in o[:6]],'median %.2f'%np.median(r),flush=True);return M,r
def drain(q,lim=60):
    k=0;bad=[]
    while q and k<lim:
        n=q.pop(0);k+=1
        t1=time.time();ok=join(n);print(n,ok,'%.0fs'%(time.time()-t1),flush=True)
        if not ok: bad.append(n)
        while TODO:
            m=TODO.pop(0)
            if m not in q: q.append(m)
        if k%10==0: b.Save(sys.argv[2])
    return bad+q
if __name__=='__main__':
    t0=time.time();report('start')
    stage=sys.argv[3]
    if stage=='move':
        for i in range(32):
            f=b.FindFootprintByReference(f'R{100+i}');g=b.FindFootprintByReference(f'R{600+i}');x,y=mm(g.GetPosition().x),mm(g.GetPosition().y)
            q=next(p for p in g.Pads() if p.GetNetname().startswith('PVDF'));right=mm(q.GetPosition().x)>x
            f.Flip(f.GetPosition(),pcbnew.FLIP_DIRECTION_TOP_BOTTOM);f.SetOrientationDegrees(0);f.SetPosition(pcbnew.VECTOR2I(FM(x),FM(y+1.18)))
            p=next(p for p in f.Pads() if p.GetNetname().startswith('PVDF'))
            if (mm(p.GetPosition().x)>x)!=right: f.SetOrientationDegrees(180)
        for t in list(b.GetTracks()):
            if re.match(r'(PVDF|LIN)\d+$',t.GetNetname()) and t.GetClass()!='PCB_VIA' and t.GetLayerName() in('B.Cu','In4.Cu'): b.Delete(t)
        its=items();pads=[(m,g) for m,g,l,o in its if o.GetClass()=='PAD' and str(o.GetParentFootprint().GetReference()) in {f'R{100+i}' for i in range(32)}]
        hit=set()
        for m,g,l,o in its:
            if o.GetClass()!='PAD' and l in('F.Cu','*') and any(m!=pm and g.distance(pg)<C-.002 for pm,pg in pads): hit.add(m);b.Delete(o)
        print('cut by moved resistors',len(hit),sorted(hit)[:12],'%.0fs'%(time.time()-t0),flush=True);
        ALLOW={n for n in {t.GetNetname() for t in b.GetTracks()} if re.match(r'(PVDF|LIN|FB|AO|RG20_|RG40_|AIN)\d+$',n) or n in('VCM','+3V3A','+5VA','GAIN_SEL','GND','CAL')}
        q=sorted(hit)+[f'PVDF{i}' for i in range(32)]+[f'LIN{i}' for i in range(32)]+['VCM'];q=[n for n in dict.fromkeys(q) if n!='GND' or True]
        print('left',drain(q,140))
    if stage=='quiet':
        while time.time()-t0<float(sys.argv[4]):
            M,r=report('%.0fs'%(time.time()-t0));J0=(M**2).sum()
            if (r>1).sum()==0: break
            order=np.argsort(-(M**2).sum(1));ch=int(np.argmax(r));cand=[f'SDO{int(np.argmax(M[:,ch]))}',f'PVDF{ch}']+[f'SDO{int(k)}' for k in order[:3]]
            for n in dict.fromkeys(cand):
                if TRY.get(n,0)>=3: continue
                TRY[n]=TRY.get(n,0)+1;rip(n)
                if not join(n): print('lost',n)
            if all(TRY.get(n,0)>=3 for n in cand): break
    report('end');b.Save(sys.argv[2])
