# The hornet, made light and ready to move: python3 -I wasp.py germana.glb wasp.glb
# The model is one frozen body in 278 loose pieces. Each piece is recognised by where it sits and written with a number (_PART) that scenes/wasp.js bends:
# 0 thorax, 1 2 front wings (left, right), 3 4 hind wings, 5 legs, 6 head, 7 abdomen. Textures go from 4096 to 2048 or 1024.
import json,struct,io,sys,numpy as np
from PIL import Image
f=open(sys.argv[1],'rb').read(); n=struct.unpack('<I',f[12:16])[0]; g=json.loads(f[20:20+n]); B=f[20+n+8:]
DT={5123:np.uint16,5125:np.uint32,5126:np.float32,5121:np.uint8}; NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def acc(i):
    a=g['accessors'][i]; v=g['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); c=NC[a['type']]; d=DT[a['componentType']]; st=v.get('byteStride',0)
    if st and st!=c*np.dtype(d).itemsize: return np.lib.stride_tricks.as_strided(np.frombuffer(B,d,offset=o,count=1),(a['count'],c),(st,np.dtype(d).itemsize)).copy()
    return np.frombuffer(B,d,offset=o,count=a['count']*c).reshape(-1,c).copy()
allP=[];allI=[];mid=[];off=0
for mi in (2,3,4):
    p=g['meshes'][mi]['primitives'][0]; P=acc(p['attributes']['POSITION']); I=acc(p['indices']).reshape(-1,3).astype(int); allP.append(P); allI.append(I+off); mid+= [mi]*len(P); off+=len(P)
P=np.vstack(allP); I=np.vstack(allI); mid=np.array(mid)
q=np.round(P/0.02).astype(np.int64); _,inv=np.unique(q,axis=0,return_inverse=True); inv=inv.ravel()
par=np.arange(inv.max()+1)
def find(x):
    while par[x]!=x: par[x]=par[par[x]]; x=par[x]
    return x
for a,b,c in inv[I]:
    ra,rb,rc=find(a),find(b),find(c); par[rb]=ra; par[find(rc)]=find(ra)
root=np.array([find(i) for i in range(len(par))])[inv]
parts=np.zeros(len(P),np.float32)
u,c=np.unique(root,return_counts=True)
for r in u:
    X=P[root==r]; m=X.mean(0); lo,hi=X.min(0),X.max(0)
    if abs(m[0])>10 and lo[1]>2 and (hi[0]-lo[0])>15: k=1 if m[2]>5 and m[0]>0 else 2 if m[2]>5 else 3 if m[0]>0 else 4   # front L/R, hind L/R
    elif (m[2]>11 and abs(m[0])<6.6 and m[1]>-9) or (m[2]>15 and m[1]>-5): k=6
    elif m[2]<-3 and lo[1]>-6.6 and abs(m[0])<4: k=7   # abdomen
    elif m[1]<-2 : k=5                                  # legs
    else: k=0
    parts[root==r]=k
print({int(k):int((parts==k).sum()) for k in np.unique(parts)})
out=[];off=0;blob=bytearray();views=[];accs=[];prims=[];mats=[];imgs=[];texs=[]
def view(b,t=None):
    while len(blob)%4: blob.append(0)
    v={'buffer':0,'byteOffset':len(blob),'byteLength':len(b)}; 
    if t: v['target']=t
    views.append(v); blob.extend(b); return len(views)-1
def ac(a,ct,ty,t,mm=False):
    d={'bufferView':view(a.tobytes(),t),'componentType':ct,'count':len(a),'type':ty}
    if mm: d['min']=a.min(0).tolist(); d['max']=a.max(0).tolist()
    accs.append(d); return len(accs)-1
def img(ti,size,q=88):
    im=g['images'][g['textures'][ti]['source']]; v=g['bufferViews'][im['bufferView']]; I=Image.open(io.BytesIO(B[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])); print('tex',ti,I.size,I.mode); I=I.convert('RGB'); 
    if max(I.size)>size: I=I.resize((size,size),Image.LANCZOS)
    b=io.BytesIO(); I.save(b,'JPEG',quality=q); imgs.append({'bufferView':view(b.getvalue()),'mimeType':'image/jpeg'}); texs.append({'source':len(imgs)-1,'sampler':0}); return len(texs)-1
for mi in (2,3,4):
    p=g['meshes'][mi]['primitives'][0]; N=acc(p['attributes']['NORMAL']); UV=acc(p['attributes']['TEXCOORD_0']); X=acc(p['attributes']['POSITION']); I=acc(p['indices']).reshape(-1,3).astype(np.uint32); pt=parts[off:off+len(X)]; off+=len(X)
    m=g['materials'][p['material']]['pbrMetallicRoughness']; print(json.dumps(m)); t0=img(m['baseColorTexture']['index'],2048 if mi!=4 else 1024); t1=img(m['metallicRoughnessTexture']['index'],1024)
    pb={'baseColorTexture':{'index':t0},'metallicRoughnessTexture':{'index':t1}}
    for wing in (0,1):
        w=(pt[I[:,0]]>=1)&(pt[I[:,0]]<=4); J=I[w==bool(wing)]
        if not len(J): continue
        us,inv=np.unique(J,return_inverse=True); J=inv.reshape(-1,3).astype(np.uint32)
        mats.append({'name':'wing' if wing else 'body','pbrMetallicRoughness':pb,'doubleSided':True})
        prims.append({'attributes':{'POSITION':ac(X[us].astype(np.float32),5126,'VEC3',34962,True),'NORMAL':ac(N[us].astype(np.float32),5126,'VEC3',34962),'TEXCOORD_0':ac(UV[us].astype(np.float32),5126,'VEC2',34962),'_PART':ac(pt[us].astype(np.float32),5126,'SCALAR',34962)},'indices':ac(J.reshape(-1),5125,'SCALAR',34963),'material':len(mats)-1}); print(mi,'wing' if wing else 'body',len(us),len(J))
G={'asset':{'version':'2.0','generator':'mindtwist wasp.py'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0,'name':'wasp'}],'meshes':[{'primitives':prims}],'materials':mats,'textures':texs,'images':imgs,'samplers':[{'magFilter':9729,'minFilter':9987}],'accessors':accs,'bufferViews':views,'buffers':[{'byteLength':len(blob)}]}
j=json.dumps(G).encode(); j+=b' '*(-len(j)%4); 
while len(blob)%4: blob.append(0)
open(sys.argv[2],'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(blob))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(blob),b'BIN\0')+bytes(blob))

