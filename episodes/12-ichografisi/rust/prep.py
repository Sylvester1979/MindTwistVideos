"""Data for the dust world: the voice as 48 bands x 100 Hz, the photo with depth as points, the narrator/tape timing."""
import subprocess, numpy as np, cv2, sys
sys.path.insert(0,'/home/user/ep12')
from tl12 import *
FF={'sport':'audio/sport.mp3','b':'audio/tape_b.mp3'}
SR=16000; NB=48; N=int(TOTAL*100)+200
S=np.zeros((N,NB),np.float32)
fq=np.fft.rfftfreq(1024,1/SR); ed=np.geomspace(110,5200,NB+1)
for n,(s,a,b) in SRC.items():
    if s not in FF: continue
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-ss',str(a),'-t',str(b-a),'-i',FF[s],'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout,np.float32)
    x=np.pad(x,(512,1024)); w=np.hanning(1024); k0=int(round(START[n]*100)); M=[]
    for i in range(int((b-a)*100)):
        P=np.abs(np.fft.rfft(x[i*160:i*160+1024]*w)); M.append([P[(fq>=ed[j]-8)&(fq<ed[j+1]+8)].mean()*(1+j/16) for j in range(NB)])
    M=np.array(M); M=M/np.percentile(M,99.3); M=np.clip(M,0,1.25)**.8
    M=np.clip(M-.10,0,None)
    M=cv2.GaussianBlur(M,(0,0),sigmaX=.7,sigmaY=1.6)
    S[k0:k0+len(M)]=M; print(n,M.shape,round(float(M.max()),2))
S.astype('float32').tofile('rust/voice.f32'); print(N)
# the wagon photo, 4984x3506: point = u,v (0..1), disparity, luminance, normal
im=cv2.imread('orig/x21.jpg',0); H0,W0=im.shape; d=np.load('depth/x21.npy').astype(np.float32)
W,H=1800,1266; g=cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255
g=cv2.bilateralFilter(g,7,.12,3)
d=cv2.resize(d,(W,H),interpolation=cv2.INTER_CUBIC); d=cv2.bilateralFilter(d,9,.05,4)
g[:22]=0;g[-24:]=0;g[:,:22]=0;g[:,-26:]=0
np.stack([g,d],-1).astype('float32').tofile('rust/wagon.f32'); print(W,H,d.min(),d.max())
