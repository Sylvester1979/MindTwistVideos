"""ep12 thumbnail sketches from the film's own 3D frames, layout of the channel (cream serif capitals, small red line)."""
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
S=__import__("sys").argv[1]+"/"; W,H=1080,1920; CREAM=np.array([212,234,244],np.float32); RED=np.array([48,56,240],np.float32)
def word(t,size,tr):
    f=ImageFont.truetype('/home/user/ep12/fonts/EBGaramond.ttf',size); f.set_variation_by_axes([800]); im=Image.new('L',(int(sum(f.getlength(c)+tr for c in t)+size),int(size*1.7)),0); d=ImageDraw.Draw(im); x=size/2
    for c in t: d.text((x,size*.25),c,font=f,fill=255); x+=f.getlength(c)+tr
    a=np.asarray(im).astype(np.float32)/255; y,x=np.where(a>.02); return a[y.min():y.max()+1,x.min():x.max()+1]
def fit(t,w): a=word(t,340,9); return cv2.resize(a,(w,int(a.shape[0]*w/a.shape[1])),interpolation=3)
def frame(src): 
    if src[0]=='v': v=cv2.VideoCapture(S+'fin/end.mp4'); v.set(1,int(src[1:])); return v.read()[1]
    return cv2.imread(S+f'fin/k/{src}.png')
def shot(src,cx,cy,z,face,lift=.68):       # centre and zoom of the crop, face centre/radius in the source
    i=frame(src).astype(np.float32); M=np.float32([[z,0,W/2-cx*z],[0,z,H/2-cy*z]]); x=cv2.warpAffine(i,M,(W,H),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REFLECT)/255; x=np.clip(x,0,1)
    fx,fy,r=face[0]*z+M[0,2],face[1]*z+M[1,2],face[2]*z; yy,xx=np.mgrid[0:H,0:W]; g=np.exp(-(((xx-fx)/r)**2+((yy-fy)/(r*1.25))**2)*1.2)[...,None]; x=x*(1-g)+x**lift*g
    m=x.mean(2,keepdims=True); x=m+(x-m)*1.12; x=np.clip(x,0,1); x+=.12*(x-.5)*4*x*(1-x); v=np.clip(np.hypot((xx-W/2)/W,(yy-H*.55)/H)*1.35-.35,0,1)[...,None]; x*=1-.55*v
    x*=(1-.50*np.clip(1-yy/760,0,1)**1.1)[...,None]; o=np.clip(x,0,1)*255; return o+.5*(o-cv2.GaussianBlur(o,(0,0),1.6))
def put(img,L):                            # (text, width or size, colour, big, y)
    P=[]; sh=np.zeros((H,W),np.float32)
    for t,w,c,big,y in L:
        a=fit(t,w) if big else word(t,w,3); x=(W-a.shape[1])//2; P.append((a,x,y,c)); sh[y+7:y+7+a.shape[0],x+5:x+5+a.shape[1]]=np.maximum(sh[y+7:y+7+a.shape[0],x+5:x+5+a.shape[1]],a)
    img=img*(1-np.clip(.6*cv2.GaussianBlur(sh,(0,0),24)+.6*cv2.GaussianBlur(sh,(0,0),6),0,.88))[...,None]
    b=max(y+a.shape[0] for a,_,y,_ in P)+30; m=np.clip((b-np.mgrid[0:H,0:W][0])/60,0,1)*(min(y for *_,y,_ in P)<600); l=img.mean(2); img=img*(1-m*np.clip((l-70)/90,0,1)*.62)[...,None]      # a lit lamp behind a letter eats it
    for a,x,y,c in P: q=img[y:y+a.shape[0],x:x+a.shape[1]]; q[:]=q*(1-a[...,None])+c*a[...,None]; print('  ',x,y,a.shape)
    return np.uint8(np.clip(img,0,255))
T=[put(shot('03/k0165',655,835,1.28,(810,620,120),.55),[('ΔΕΝ ΗΞΕΡΕ',860,CREAM,1,110),('ότι τον',118,RED,0,236),('ΗΧΟΓΡΑΦΟΥΝ',980,CREAM,1,372)]),
   put(shot('v113',596,858,1.12,(640,690,210),.62),[('«ΒΛΕΠΕΤΕ',800,CREAM,1,100),('ΦΑΝΤΑΣΜΑΤΑ»',980,RED,1,275)]),
   put(shot('06/k0239',562,1000,1.05,(620,720,300),.60),[('Η ΚΡΥΦΗ',640,CREAM,1,1330),('ΗΧΟΓΡΑΦΗΣΗ',980,RED,1,1520)])]
T.append(put(shot('03/k0165',655,835,1.28,(810,620,120),.55),[('Η ΚΑΝΟΝΙΚΗ',900,CREAM,1,100),('φωνή του',128,RED,0,232),('ΧΙΤΛΕΡ',760,CREAM,1,376)]))      # after the user's title
for n,t in zip('ABCD',T): cv2.imwrite(S+f'thumb/ep12_thumb_{n}.jpg',t,[1,95])
s=[cv2.resize(t,(630,1120),interpolation=3) for t in T]; p=np.full((1120,200,3),24,np.uint8)
for i,t in enumerate(T[:3]): p[40+i*350:40+i*350+320,10:190]=cv2.resize(t,(180,320),interpolation=3)
g=np.full((1120,14,3),24,np.uint8); cv2.imwrite(S+'thumb/ep12_thumb_idees.jpg',np.hstack([s[0],g,s[1],g,s[2],p]),[1,92])
