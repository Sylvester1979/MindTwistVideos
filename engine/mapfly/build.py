"""Draws the 13 levels of the ground in ink: ./lv/{ink,wash,h}<k>.npy.   python3 build.py [levels...]   (~50 s for all, one core)
Relief = hachures (hach.c), sea = engraved water lines, the front = one line from afar, two trenches from near, dug trenches at eye level."""
import sys,json,ctypes,os,functools
os.makedirs('lv',exist_ok=True)
import cv2,numpy as np
from geo import *
L=ctypes.CDLL('./libhach.so'); fp=np.ctypeslib.ndpointer
L.hach.argtypes=[fp(np.float32),fp(np.float32),fp(np.uint8),ctypes.c_int,fp(np.float32),fp(np.float32)]
gj=lambda f:json.load(open(f'data/ne_10m_{f}.geojson'))['features']
X0,X1,Y0,Y1=getattr(CFG,'REGION',(-30,45,25,75))
FAR,NEAR=getattr(CFG,'FRONT_FAR',None),getattr(CFG,'FRONT_NEAR',None)
out=lambda a:a[:,0].max()<X0 or a[:,0].min()>X1 or a[:,1].max()<Y0 or a[:,1].min()>Y1
def smooth(ll,step):
    P=np.stack(rel(*np.array(ll).T),1);P=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]);o=[]
    for i in range(1,len(P)-2):
        a,b,c,d=P[i-1:i+3]
        for u in np.linspace(0,1,40,endpoint=False):o.append(.5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u**2+(3*b-a-3*c+d)*u**3))
    q=np.array(o);s=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))];t=np.arange(0,s[-1],step);return np.stack([np.interp(t,s,q[:,0]),np.interp(t,s,q[:,1])],1)
@functools.lru_cache(None)
def trenches(am=18):
    q=smooth(NEAR,36*K);d=np.gradient(q,axis=0);d/=np.hypot(*d.T)[:,None];n=np.stack([-d[:,1],d[:,0]],1)
    if n[:,0].mean()>0:n=-n                                     # n points west
    z=(np.sign(np.sin(np.arange(len(q))*.9))*am*K)[:,None];g=130*K;return q+n*g+n*z,q-n*g+n*z
@functools.lru_cache(None)
def land():
    o=[]
    for f in gj('land')+gj('minor_islands'):
        g=f['geometry']
        for p in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
            a=np.array(p[0])
            if out(a):continue
            a[:,1]=np.clip(a[:,1],-80,84);o.append(np.stack(rel(*a[:,:2].T),1))
    return o
@functools.lru_cache(None)
def lakes():
    o=[]
    for f in gj('lakes'):
        g=f['geometry'];pr=f['properties']
        if g is None or pr.get('scalerank',9)>6 or 'eservoir' in str(pr.get('featurecla')):continue
        for p in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']):
            a=np.array(p[0])
            if out(a):continue
            o.append(np.stack(rel(*a[:,:2].T),1))
    return o
@functools.lru_cache(None)
def nerivers():
    o=[]
    for fn in ('rivers_lake_centerlines','rivers_europe'):
        for f in gj(fn):
            g=f['geometry'];pr=f['properties']
            if g is None or 'anal' in str(pr.get('featurecla')):continue
            for p in ([g['coordinates']] if g['type']=='LineString' else g['coordinates']):
                a=np.array(p)
                if out(a):continue
                o.append((pr.get('scalerank',9) or 9,np.stack(rel(*a[:,:2].T),1)))
    return o
@functools.lru_cache(None)
def border():
    o=[]
    for f in gj('admin_0_boundary_lines_land'):
        pr={k.lower():v for k,v in f['properties'].items()};s=str(pr.get('adm0_left'))+str(pr.get('adm0_right'))+str(pr.get('name'))
        if any(a in s and b in s for a,b in getattr(CFG,'BORDERS',())):
            g=f['geometry']
            for p in ([g['coordinates']] if g['type']=='LineString' else g['coordinates']):o.append(np.stack(rel(*np.array(p)[:,:2].T),1))
    return o
@functools.lru_cache(None)
def osm(p):
    k={x:[] for x in ('river','lys','canal','wood','road','main','border')}          # lys = the main river (CFG.MAIN_RIVER), drawn with two banks
    for e in json.load(open(p))['elements']:
        g=e.get('geometry');t=e.get('tags',{})
        if e['type']!='way' or not g:continue
        a=np.stack(rel([q['lon'] for q in g],[q['lat'] for q in g]),1)
        nm=t.get('name','')
        if t.get('waterway')=='river':
            if 'anal' in nm:continue
            k['lys' if CFG.MAIN_RIVER(nm) else 'river'].append(a)
        elif t.get('waterway')=='canal':k['canal'].append(a)
        elif t.get('landuse')=='forest' or t.get('natural')=='wood':k['wood'].append(a)
        elif t.get('boundary'):k['border'].append(a)
        elif t.get('highway') in ('primary','secondary','trunk'):k['main'].append(a)
        elif 'highway' in t:k['road'].append(a)
    return k
def nz(seed,s=.7):
    r=np.random.default_rng(seed).normal(0,1,(N,N)).astype(np.float32);r=cv2.GaussianBlur(r,(0,0),s);return r/r.std()
def fb(seed,sc=140):
    a=0;t=0
    for o in range(4):
        r=np.random.default_rng(seed+o).random((int(N/(sc/2**o))+3,)*2).astype(np.float32);w=.5**o;a=a+w*cv2.resize(r,(N,N),interpolation=cv2.INTER_CUBIC);t+=w
    return a/t
def height(k):
    x0,y1,g=lvl(k);z=6+min(k,5);n=2**z;S=2*math.pi*R;t=S/n;p=t/256
    a=int((x0+FX+S/2)/t);b=int((x0+FX+g*N+S/2)/t);c=int((S/2-(y1+FY))/t);d=int((S/2-(y1+FY-g*N))/t)
    H=np.zeros(((d-c+1)*256,(b-a+1)*256),np.float32)
    for x in range(a,b+1):
        for y in range(max(c,0),min(d,n-1)+1):
            im=cv2.imread(f'dem/{z}_{x}_{y}.png')
            if im is not None:H[(y-c)*256:(y-c+1)*256,(x-a)*256:(x-a+1)*256]=im[...,2]*256.+im[...,1]+im[...,0]/256.-32768
    H=np.maximum(H,0)
    if k>=3:H=cv2.medianBlur(H,5)
    if k>=4:H=cv2.GaussianBlur(H,(0,0),max(1.,260/p))
    u=(np.arange(N)+.5)*g;X=((x0+FX+S/2+u)/p-a*256-.5).astype(np.float32);Y=((S/2-(y1+FY)+u)/p-c*256-.5).astype(np.float32)
    X,Y=np.meshgrid(X,Y);return cv2.remap(H,X,Y,cv2.INTER_CUBIC if k>5 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
PC=getattr(CFG,'PLANKS',None) or (tuple(map(float,rel(*DIVE['foot']))) if DIVE else (0,0))
def build(k):
    x0,y1,g=lvl(k)
    px=lambda a:np.stack([(a[:,0]-x0)/g,(y1-a[:,1])/g],1)
    def vis(a):q=px(a);return q if len(q)>1 and q[:,0].max()>-50 and q[:,0].min()<N+50 and q[:,1].max()>-50 and q[:,1].min()<N+50 else None
    def lines(lst,w,fill=False):
        l=np.zeros((N,N),np.uint8)
        for a in lst:
            q=vis(a)
            if q is None:continue
            q=np.round(np.clip(q,-30000,30000)*8).astype(np.int32)
            if fill:cv2.fillPoly(l,[q],255,cv2.LINE_AA,shift=3)
            else:cv2.polylines(l,[q],False,255,w,cv2.LINE_AA,shift=3)
        return l.astype(np.float32)/255
    def dashed(lst,w,on,off):
        o=[]
        for a in lst:
            if vis(a) is None:continue
            s=np.r_[0,np.cumsum(np.hypot(*np.diff(a,axis=0).T))]/g;t=0
            while t<s[-1]:
                tt=np.linspace(t,min(t+on,s[-1]),5);o.append(np.stack([np.interp(tt,s,a[:,0]),np.interp(tt,s,a[:,1])],1));m=t+on+off;o.append(np.stack([np.interp([m,m+2],s,a[:,0]),np.interp([m,m+2],s,a[:,1])],1));t+=on+2*off
        return lines(o,w)
    H=height(k);n1=fb(33+k)
    LM=lines(land(),1,True);LM=np.maximum(LM,0)
    if k<6:
        LM=LM*(1-lines([np.stack(rel(*np.array(p).T),1) for p in getattr(CFG,'SEA_PATCH',())],1,True));LK=lines(lakes(),1,True);LM=LM*(1-LK)
    ld=(LM>.5).astype(np.uint8)
    nc,cc,st,_=cv2.connectedComponentsWithStats(ld,connectivity=8);small=np.where(st[:,4]<60)[0];small=small[small>0];ld[np.isin(cc,small)]=0
    A=np.zeros((N,N),np.float32)
    def add(l,a):A[:]=1-(1-A)*(1-np.clip(l,0,1)*a*(.80+.20*n1))
    Hs=cv2.GaussianBlur(H*ld,(0,0),1.5 if k<6 else 2.5);Z=[21,20,19,20,19,18,15,14,13,13,13,13,13][k]
    ink=np.zeros((N,N),np.float32);wash=np.zeros((N,N),np.float32)
    L.hach((Hs*Z*(K if k>3 else 1.4)/g).astype(np.float32),nz(100+k),ld,N,ink,wash)
    add(ink,.86 if k<6 else .62)
    if k<9 and ld.min()==0:                                                   # coast and engraved water lines
        ds=cv2.distanceTransform(1-ld,cv2.DIST_L2,5)+(n1-.5)*2.2;wv=np.zeros((N,N),np.float32)
        for i,(d,a) in enumerate(zip((6,12.5,20,28.5,38,48.5,60),(.62,.52,.43,.34,.26,.18,.11))):wv=np.maximum(wv,np.clip(1.35-np.abs(ds-d)/.95,0,1)*a)
        add(wv*(1-ld),1.);e=cv2.morphologyEx(ld,cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8)).astype(np.float32);add(cv2.GaussianBlur(e,(0,0),.7),.95)
    if k<=4:
        lim=[5,6,7,9,11][k]
        R1=lines([a for s,a in nerivers() if s<=lim-2],3 if k>1 else 2);R2=lines([a for s,a in nerivers() if s<=lim],2 if k>1 else 1);add(np.maximum(R1,R2*.8)*ld,.62)
    if 4<=k<=6:
        m=osm('data/mid.json');rv=lines(m['river']+m['lys'],[1,2,2][k-4]);add(rv,.5);add(lines(m['lys'],[3,4,6][k-4]),.75)
        if k>4:add(lines(m['main'],1 if k==5 else 2),.26 if k==5 else .30)
    if k>=7:
        m=osm('data/near.json');q=2**(k-7)                                   # line widths grow gently as we come down
        wood=lines(m['wood'],1,True);h=np.zeros((N,N),np.uint8)
        for x in range(-N,N,11):cv2.line(h,(x,N),(x+N,0),255,1,cv2.LINE_AA)
        tree=np.zeros((N,N),np.uint8);r=np.random.default_rng(5)
        for x,y in zip(r.integers(0,N,60000),r.integers(0,N,60000)):
            if wood[y,x]>.5:cv2.circle(tree,(int(x),int(y)),int(r.integers(4,8)),255,1,cv2.LINE_AA)
        add(wood,.12);add(wood*h/255.,.3);add(tree/255.,.5)
        add(lines(m['road'],[2,2,3,4,6][min(k-7,4)]),.24);add(lines(m['main'],[3,3,4,6,9][min(k-7,4)]),.34)
        add(lines(m['canal'],3),.45);add(lines(m['river'],[2,3,4,6,8][min(k-7,4)]),.55)
        wl=[9,17,24,34,50][min(k-7,4)];lys=lines(m['lys'],wl);core=lines(m['lys'],wl-[5,8,9,10,12][min(k-7,4)]);A[:]=A*(1-lys);add(np.clip(lys-core,0,1),.9)
        add(dashed(m['border'],[4,6,8,10,12][min(k-7,4)],26,14),.6)
    elif 2<=k:add(dashed(border(),[2,2,3,4,5][k-2],16,9),.62)
    # the front
    halo=lambda l,s:cv2.GaussianBlur(cv2.dilate(l,np.ones((5,5),np.uint8)),(0,0),s)
    if k<6 and FAR:
        st=max(g*5,250);q=smooth(FAR,st);d=np.gradient(q,axis=0);d/=np.hypot(*d.T)[:,None];n=np.stack([-d[:,1],d[:,0]],1);q=q+n*(np.sign(np.sin(np.arange(len(q))*1.25))*g*1.0)[:,None]
        l=lines([q],[6,6,7,8,9,9][k]);A*=1-halo(l,3)*.8;add(l,.97)
        if k>=4:c=lines([q],[0,0,0,0,2,3][k]);A*=1-c*.9                      # the pale gap between the two lines opens before they part
    elif k>=6 and NEAR:
        AM={9:15,10:12,11:9,12:7}.get(k,18);w=max([4,8,11][min(k-6,2)],int(round(34*K/g)) if k>=10 else 0,{9:15,10:22,11:44,12:88}.get(k,0));l=lines(list(trenches(AM)),w);B0=A.copy();A*=1-halo(l,4)*.75;add(l,.96)
        if k>=10:                                                         # seen from low: a cut with thrown-up banks, shaded by the same hachures as the hills
            A[:]=B0*(1-halo(l,4)*.75);m=K/g                                # texels per real metre
            c=np.maximum.reduce([lines([q],1) for q in trenches(AM)]);d=cv2.distanceTransform((c<.35).astype(np.uint8),cv2.DIST_L2,5)/m
            d=d+(fb(71+k,26*m)-.5)*7+(fb(91+k,9*m)-.5)*4
            hb=np.exp(-((d-15)/6.)**2)*1.0-np.exp(-(d/7.)**2)*1.6;hb=cv2.GaussianBlur(hb.astype(np.float32),(0,0),1.2)
            i2=np.zeros((N,N),np.float32);w2=np.zeros((N,N),np.float32);L.hach((hb*9*m).astype(np.float32),nz(300+k,.9),np.ones((N,N),np.uint8),N,i2,w2)
            near=np.clip((34-d)/10,0,1);add(i2*near,.85);wash=wash+np.clip(w2,-.3,.6)*near*.55
            core=np.clip((6.2-d)/1.6,0,1);add(core,.80+.14*(fb(55+k,14*m)>.5))
            r=np.random.default_rng(12);pl=[]                              # planks and stakes along the cut
            for q in trenches(AM):
                s=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))];dq=np.gradient(q,axis=0);dq/=np.hypot(*dq.T)[:,None];o=np.hypot(q[:,0]-PC[0],q[:,1]-PC[1])
                for u in np.arange(s[np.where(o<5000)[0][0]],s[np.where(o<5000)[0][-1]],9*K):
                    u+=r.uniform(-3,3)*K;P=np.array([np.interp(u,s,q[:,0]),np.interp(u,s,q[:,1])]);T=np.array([np.interp(u,s,dq[:,0]),np.interp(u,s,dq[:,1])]);nn=np.array([-T[1],T[0]])*r.choice([-1,1]);a=P+nn*r.uniform(8,20)*K;v=(T*r.normal(0,1)+nn*r.normal(0,.7));v/=np.hypot(*v)+1e-6;pl.append(np.stack([a,a+v*r.uniform(3,8)*K]))
            add(lines(pl,{10:1,11:2,12:3}[k]),.8)
    np.save(f'lv/ink{k}.npy',(np.clip(A,0,1)*255).astype(np.uint8))
    wash=cv2.GaussianBlur(np.clip(wash,-.35,.6)*ld,(0,0),2.2)-.0;wash=wash+(1-ld)*.10*np.exp(-cv2.distanceTransform(1-ld,cv2.DIST_L2,5)/90) if ld.min()==0 else wash
    np.save(f'lv/wash{k}.npy',(np.clip(wash*.8+.35,0,1)*255).astype(np.uint8))
    hh=cv2.resize(cv2.GaussianBlur(H*ld,(0,0),2.),(N//2,N//2),interpolation=cv2.INTER_AREA);np.save(f'lv/h{k}.npy',(hh*8).clip(0,65535).astype(np.uint16))
    print(k,round(g,2),'hmax',H.max().round(),'ink',A.mean().round(3),flush=True)
for k in map(int,sys.argv[1:] or range(len(G))):build(k)
