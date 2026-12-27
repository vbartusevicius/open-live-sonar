import numpy as np,pcbnew,re,sys,math
from shapely.geometry import LineString,Point
from shapely.strtree import STRtree
# JLC06161H-3313: heights of layer mid-planes (mm) from the bottom; 1 cell = 0.02 mm
H=.02;Z={'B.Cu':.02,'In4.Cu':.14,'In3.Cu':.70,'In2.Cu':.82,'In1.Cu':1.40,'F.Cu':1.52};PL=('In1.Cu','In3.Cu');E0=8.854e-12
W=6.0;nx=int(W/H)+1;ny=int(2.4/H)+1;y0=.4;iy={k:int(round((v+y0)/H)) for k,v in Z.items()}
er=np.ones((ny,nx));er[iy['B.Cu']:iy['F.Cu']+1,:]=4.3
def cond(a,la,d,lb,planes=PL):
    c=nx//2;m=np.zeros((ny,nx),int);m[0,:]=m[-1,:]=m[:,0]=m[:,-1]=1
    for p in planes:m[iy[p],:]=1
    k=int(round(.05/H));s=int(round(d/H));o=c-s//2;m[iy[la],o-k:o+k+1]=2
    if lb:m[iy[lb],o+s-k:o+s+k+1]=3
    return m
def solve(m):
    V=(m==2).astype(float);fix=m>0;ex=(er[:,1:]+er[:,:-1])/2;ey=(er[1:]+er[:-1])/2
    R=np.zeros_like(er);L=R.copy();U=R.copy();Dn=R.copy();R[:,:-1]=ex;L[:,1:]=ex;U[:-1]=ey;Dn[1:]=ey;S=R+L+U+Dn
    yy,xx=np.indices(V.shape);rb=[((yy+xx)%2==q)&~fix for q in(0,1)];w=1.96
    for it in range(2600):
        for q in rb:
            N=np.zeros_like(V);N[:,:-1]+=R[:,:-1]*V[:,1:];N[:,1:]+=L[:,1:]*V[:,:-1];N[:-1]+=U[:-1]*V[1:];N[1:]+=Dn[1:]*V[:-1]
            V[q]+=w*(N[q]/S[q]-V[q])
    N=np.zeros_like(V);N[:,:-1]+=R[:,:-1]*(V[:,:-1]-V[:,1:]);N[:,1:]+=L[:,1:]*(V[:,1:]-V[:,:-1]);N[:-1]+=U[:-1]*(V[:-1]-V[1:]);N[1:]+=Dn[1:]*(V[1:]-V[:-1]);return N*E0
c=solve(cond(0,'F.Cu',0,None))[cond(0,'F.Cu',0,None)==2].sum()*1e12
h=.1;w_=.1;t=.02;er_=4.3;ee=(er_+1)/2+(er_-1)/2/math.sqrt(1+12*h/w_);z0=60/math.sqrt(ee)*math.log(8*h/(w_+t)+w_/(4*h));print('check: microstrip C solver %.0f pF/m, formula %.0f pF/m'%(c,math.sqrt(ee)/3e8/z0*1e12))
DS=[.2,.3,.4,.6,.8,1.2,1.8,2.6];T={}
for a,l in (('B.Cu','B.Cu'),('B.Cu','In4.Cu'),('F.Cu','F.Cu'),('In2.Cu','In2.Cu')):
    ds=([0,.1]+DS) if a!=l else DS;v=[]
    for d in ds: m=cond(0,a,d,l);v.append(max(-solve(m)[m==3].sum()*1e12,1e-9))     # pF/m = fF/mm
    T[(a,l)]=(ds,v);print(a,l,'fF/mm',{d:float('%.3g'%x) for d,x in zip(ds,v)},flush=True)
def cm(a,l,d):
    k=(a,l) if (a,l) in T else (l,a) if (l,a) in T else None
    if not k or d>2.6: return 0
    ds,v=T[k];return float(np.exp(np.interp(max(d,ds[0]),ds,np.log(v))))
mm=pcbnew.ToMM;b=pcbnew.LoadBoard(sys.argv[1]);AG=re.compile(r'(SDO\d+|SCLK|CS_)');VI=re.compile(r'(PVDF|LIN)(\d+)$');ag=[];vi={}
for t_ in b.GetTracks():
    n=t_.GetNetname();s,e=t_.GetStart(),t_.GetEnd();via=t_.GetClass()=='PCB_VIA';g=Point(mm(s.x),mm(s.y)) if via else LineString([(mm(s.x),mm(s.y)),(mm(e.x)+1e-6,mm(e.y))])
    if AG.match(n):
        for l in (('F.Cu','In2.Cu','In4.Cu','B.Cu') if via else (t_.GetLayerName(),)): ag.append((n,l,g,via))
    if VI.match(n) and not via: vi.setdefault('CH'+VI.match(n).group(2),[]).append((t_.GetLayerName(),g))
bl={}
for a in ag: bl.setdefault(a[1],[]).append(a)
tr={l:STRtree([a[2] for a in v]) for l,v in bl.items()};out=[]
for ch,L in vi.items():
    q={};parts={}
    for l,g in L:
        n=max(1,int(g.length/.1))
        for k in range(n):
            p=g.interpolate((k+.5)/n,normalized=True)
            for al in bl:
                best={}
                for i in tr[al].query(p.buffer(2.6)):
                    a=bl[al][i];d=p.distance(a[2]);best[a[0]]=min(best.get(a[0],(9,0)),(d,a[3]))
                for net,(d,v_) in best.items():
                    x=cm(l,al,d)*g.length/n;q[net]=q.get(net,0)+x;kk=l+'/'+al+(' via' if v_ else '');parts[kk]=parts.get(kk,0)+x
    out.append((math.sqrt(sum(x*x for n,x in q.items() if n.startswith('SDO'))),ch,sum(x for n,x in q.items() if not n.startswith('SDO')),{k:round(v,1) for k,v in sorted(parts.items(),key=lambda z:-z[1])[:3]}))
out.sort(reverse=True);C=74e-12;dens=math.sqrt(2*1.65**2*25e-9);en=math.sqrt(4e-9**2+6e-9**2+(math.sqrt(4*1.38e-23*300/1e6)*4300)**2)
print('own noise %.1f nV/rtHz; data line %.0f uV/rtHz; allowed coupling for equal noise %.2f fF'%(en*1e9,dens*1e6,en/dens*C*1e15))
for r in out[:5]+out[len(out)//2:len(out)//2+1]+out[-2:]: print(r[1],'data coupling %.1f fF -> %.0f nV/rtHz = %.0fx own noise; clock/CS %.1f fF'%(r[0],dens*r[0]*1e-15/C*1e9,dens*r[0]*1e-15/C/en,r[2]),r[3])
print('channels with data noise above own noise:',sum(dens*r[0]*1e-15/C>en for r in out),'of',len(out))
