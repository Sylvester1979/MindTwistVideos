"""The flight itself. Needs MT_ROOT (fonts, plates) and MAPFLY_CFG; run in the folder that holds ./lv.
  python3 fly.py stills 0,3.6,7.2     -> fr/s_*.jpg + fr/sheet.jpg      (~7 s a frame, one core)
  python3 fly.py chunk 0 12           -> out/c0.mp4  (part 0 of 12)     (run.sh does all of them, four at a time)
  python3 fly.py speed                -> how fast the ground moves on screen; a sudden jump here is a jolt in the picture
Camera = keyframes on log(width) and tilt. Every pixel: a ray to the relief (fly.c), the two drawings that fit its distance, six samples spread over a half-open shutter."""
import sys,os,ctypes,math,functools
sys.path.insert(1,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import numpy as np,cv2
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from eng import *
from geo import *
import geo
F=1766.; NLV=len(G); DUR=CFG.DUR; D2=ctypes.c_double
C=ctypes.CDLL('./libmapfly.so'); fa=lambda t:np.ctypeslib.ndpointer(t,flags='C')
C.set_level.argtypes=[ctypes.c_int,fa(np.uint8),fa(np.uint8),fa(np.uint16),D2,D2,D2,ctypes.c_int];C.set_noise.argtypes=[fa(np.float32),ctypes.c_int];C.ground.restype=D2;C.ground.argtypes=[D2]*3
C.frame.argtypes=[fa(np.float64),fa(np.float64),ctypes.c_int,ctypes.c_int]+[ctypes.c_float]*4+[fa(np.float32)]*4+[ctypes.c_int]
KEEP=[];HM=[]
for k in range(NLV):
    a=[np.load(f'lv/{n}{k}.npy') for n in ('ink','wash','h')];KEEP.append(a);x0,y1,g=lvl(k);C.set_level(k,*a,x0,y1,g,geo.N);HM.append(a[2].max()/8.)
r=np.random.default_rng(8);n=r.normal(0,1,(1024,1024)).astype(np.float32);pn=cv2.GaussianBlur(np.tile(n,(3,3)),(0,0),1.1)[1024:2048,1024:2048];p2=cv2.GaussianBlur(np.tile(n[::-1],(3,3)),(0,0),4)[1024:2048,1024:2048]
PN=np.ascontiguousarray(.5+.12*(pn/pn.std()*.6+p2/p2.std()*.8)).astype(np.float32);C.set_noise(PN,1024)
# ---- camera: keyframes on log(width) and tilt, smoothed
KT=[q[0] for q in CFG.KEYS];LW=np.log([q[1] for q in CFG.KEYS]);TI=[q[2] for q in CFG.KEYS]
S=np.linspace(-1,DUR+1,2400)
def track(v,s):
    q=PchipInterpolator(KT,v)(np.clip(S,0,DUR));q=np.where(S<0,v[0]+(v[1]-v[0])/(KT[1]-KT[0])*S,q);e=(v[-1]-v[-2])/(KT[-1]-KT[-2]);q=np.where(S>DUR,v[-1]+e*(S-DUR),q);return gaussian_filter1d(q,s/(S[1]-S[0]))
TW,TT=track(LW,.26),track(TI,.30)
if DIVE:FOOT=tuple(map(float,rel(*DIVE['foot'])));HEAD=math.radians(DIVE['heading'])
def state(t):
    w=math.exp(np.interp(t,S,TW));ti=math.radians(np.interp(t,S,TT));x,y=map(float,center(max(w,W1)));D=w*F/1080
    z=0.;fw=(0.,1.)
    if DIVE and t>=DIVE['t']:                                  # tied to the width, not to the clock: a shift that starts on its own is a jolt
        wr=math.exp(np.interp(DIVE['t'],S,TW));z=clamp01((wr-w)/(wr-1000))**1.7;hd=HEAD*z;fw=(math.sin(hd),math.cos(hd))
        fx,fy=FOOT[0]+fw[0]*90*(t-DIVE['t']-1.55),FOOT[1]+fw[1]*90*(t-DIVE['t']-1.55);qx,qy=fx+fw[0]*D*math.sin(ti),fy+fw[1]*D*math.sin(ti)
        x,y=lerp(x,qx,z),lerp(y,qy,z)
    lg=np.clip(math.log(w/W1)/math.log(W0/W1),-.6,1);ex=(4.5+10.5*max(lg,0) if lg>=0 else 4.5+lg*4)*K
    l=float(np.clip(math.log2(G[0]*1080/w),0,NLV-1.01));h=C.ground(x,y,min(l,7.))*ex if w<8e5 else 0
    f=np.array([math.sin(ti)*fw[0],math.sin(ti)*fw[1],-math.cos(ti)]);rt=np.array([fw[1],-fw[0],0.]);up=np.cross(rt,f);c=np.array([x,y,h])-f*D
    return dict(c=np.r_[c,rt,up,f,F],w=w,D=D,ex=ex,l=l,ti=ti,t=t)
def project(s,p):
    d=np.asarray(p,float)-s['c'][:3];z=d@s['c'][9:12];return W/2+d@s['c'][3:6]/z*F,H/2-d@s['c'][6:9]/z*F,z
def gpos(s,ll):
    x,y=map(float,rel(*ll));return np.array([x,y,C.ground(x,y,min(s['l'],7.))*s['ex']])
fade=lambda s,a,b,c,d:float(np.interp(math.log(s['w']),np.log([d,c,b,a]),[0,1,1,0]))      # visible between widths a>b>c>d
def flat(img,s,ll,txt,size,a,track=16,wg=600,halo=.85,stretch=1.0):
    if a<=.004:return img
    al=text_layer([txt],'serif',120,wg,track=int(track*120/74));h,w=al.shape;P=gpos(s,ll);u=size/84.;q=[]
    for X,Y in ((0,0),(w,0),(w,h),(0,h)):
        x,y,z=project(s,P+[(X-w/2)*u,(h/2-Y)*u*stretch,0]);q.append((x,y))
        if z<=s['D']*.05:return img
    M=cv2.getPerspectiveTransform(np.float32([(0,0),(w,0),(w,h),(0,h)]),np.float32(q));gl=cv2.GaussianBlur(cv2.dilate(al,np.ones((11,11),np.uint8)),(0,0),9)
    A=cv2.warpPerspective(al,M,(W,H),flags=cv2.INTER_AREA)[...,None]*a*(.85+.15*_n());g=cv2.warpPerspective(gl,M,(W,H))[...,None]*a*halo
    img=img*(1-g)+PAPER*g;return img*(1-A)+INK*A
def _n():
    from eng import _ink_noise
    return _ink_noise(77)[...,None]
def sign(img,s,ll,txt,size,a,dx=0,dy=0,wg=600,dotr=0,ring=False,ta=None):
    if a<=.004:return img
    x,y,z=project(s,gpos(s,ll))
    if z<=0:return img
    if dotr:
        e=max(.45,math.cos(s['ti']));l=np.zeros((H,W),np.uint8);c=(int(round(x*8)),int(round(y*8)))
        cv2.ellipse(l,c,(int(dotr*8),int(dotr*e*8)),0,0,360,255,-1,cv2.LINE_AA,3)
        if ring:cv2.ellipse(l,c,(int((dotr+11)*8),int((dotr+11)*e*8)),0,0,360,255,5,cv2.LINE_AA,3)
        l=(l.astype(np.float32)/255*a)[...,None];hl=cv2.GaussianBlur(cv2.dilate(l,np.ones((9,9),np.uint8)),(0,0),6)[...,None]*.8;img=img*(1-hl)+PAPER*hl;img=img*(1-l)+INK*l
    ta=a if ta is None else ta
    if ta<=.004:return img
    al=text_layer([txt],'serif',size,wg);gl=cv2.GaussianBlur(cv2.dilate(al,np.ones((9,9),np.uint8)),(0,0),7)
    img=paste_alpha(img.astype(np.float32),gl,x+dx,y+dy,PAPER,.92*ta,rough=False);return paste_alpha(img,al,x+dx,y+dy,INK,ta)
@functools.lru_cache(None)
def big():return cv2.resize(fbm(H//2,W//2,150,61,4),(W,H))[...,None]
def ground(t,ns=6,fps=30):
    s=state(t);a,b=state(t-.25/fps)['c'],state(t+.25/fps)['c'];o=[np.zeros((H,W),np.float32) for _ in range(4)]
    k=max(0,int(s['l'])-3);zm=max(HM[k:])*s['ex']*1.02+1;fog=s['D']*5.5
    if DIVE:fog=lerp(fog,2600.,ease(clamp01((t-DIVE['t']-.55)/1.3)))
    C.frame(a,b,W,H,s['ex'],zm,fog,1.0,*o,ns);return s,o
def compose(s,o):
    ink,wash,mist,pap=[x[...,None] for x in o]
    bg=PAPER*1.03*(.92+.10*big())*(1+(pap-.5)*.16)*(1-.52*wash);bg=bg*(1-mist)+PAPER*1.05*mist
    return bg*(1-ink)+INK*ink
@functools.lru_cache(None)
def paint():return cv2.imread(f'{ROOT}/'+CFG.PAINT).astype(np.float32)
D0,D1=getattr(CFG,'DISSOLVE',(1e9,2e9))                       # map -> painting; without it the clip ends on the map
def field(t):
    P=paint();h,w=P.shape[:2];z=lerp(1.10,1.16,clamp01((t-D0+.25)/2.4));sc=max(W/w,H/h)*z;hz=getattr(CFG,'PAINT_HORIZON',.35);cx,cy=w*.5,h*hz;y0=H*hz
    M=np.float32([[sc,0,W/2-cx*sc],[0,sc,y0-cy*sc]]);return cv2.warpAffine(P,M,(W,H),flags=cv2.INTER_AREA if sc<1 else cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
def render(t,ns=6):
    v=clamp01((t-D0)/(D1-D0))
    if v<1:
        s,o=ground(t,ns);img=CFG.labels(sys.modules[__name__],compose(s,o),s)
    if v>0:
        f=field(t)
        if v>=1:img=f
        else:                                       # ink gives way to ink: both densities on the same paper
            p=PAPER*1.03;a=np.clip(img/p,.02,1.05);b=np.clip(f/p,.02,1.05);u=ease(v);m=ink_mask(v*1.02,seed=23,center=(.5,.36),soft=.30);img=p*a**(1-m)*b**m
    return np.clip(img*vignette(),0,255).astype(np.uint8)
if __name__=='__main__':
    import time
    for d in ('fr','out'):os.makedirs(d,exist_ok=True)
    m=sys.argv[1]
    if m=='stills':
        out=[]
        for t in map(float,sys.argv[2].split(',')):
            c=time.time();i=render(t);cv2.imwrite(f'fr/s_{t:05.2f}.jpg',i,[1,93]);print(t,round(time.time()-c,1),'s','w %.0f'%state(t)['w'],flush=True);out.append(cv2.resize(i,(432,768),interpolation=cv2.INTER_AREA))
        cv2.imwrite('fr/sheet.jpg',np.hstack(out),[1,80])
    elif m=='chunk':
        from encode import Writer
        i,n=int(sys.argv[2]),int(sys.argv[3]);T=round(DUR*30)
        with Writer(f'out/c{i}.mp4',crf=12) as w:
            for q in range(round(T*i/n),round(T*(i+1)/n)):w.write(np.ascontiguousarray(render(q/30)))
    elif m=='speed':
        p=None
        for i in range(0,round(DUR*30),3):
            s=state(i/30);x,y,zz=project(s,np.r_[DEST[0],DEST[1],0]);q=np.array([x,y])
            if p is not None:print(f'{i/30:5.2f}s {np.hypot(*(q-p))/3:7.1f} px/frame')
            p=q
