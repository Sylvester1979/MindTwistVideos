# flat.py OLD.pkl NEW.pkl OUT.pkl: after swap.py. Where the new cloth folded over itself (tiny pits), the change eases out from its neighbours until no face is turned over
import pickle,sys,numpy as np,scipy.sparse as sp
A,B=[pickle.load(open(p,'rb')) for p in sys.argv[1:3]]; A={n:v for n,_,v,_ in A}; o=[]
def fn(v,f): n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); return n/np.maximum(np.linalg.norm(n,axis=1),1e-14)[:,None]
for n,m,v,F in B:
    if n in('jacket','shirt'):
        f=np.array(F); v0=np.array(A[n],float); O=np.array(v,float)-v0; O0=O.copy(); N=len(v); _,w=np.unique(v0.round(6),axis=0,return_inverse=True); w=w.ravel(); k=w.max()+1
        e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); e=w[np.concatenate([e,e[:,::-1]])]; M=sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(k,k)).tocsr(); M.data[:]=1; M=sp.diags(1/np.maximum(np.asarray(M.sum(1)).ravel(),1))@M
        C=sp.coo_matrix((np.ones(N),(w,np.arange(N))),(k,N)).tocsr(); C=sp.diags(1/np.asarray(C.sum(1)).ravel())@C; a=fn(v0,f); P=C@O; big=np.linalg.norm(np.cross(v0[f[:,1]]-v0[f[:,0]],v0[f[:,2]]-v0[f[:,0]]),axis=1)>1e-9; W=np.zeros(k)
        for it in range(400):
            b=fn(v0+P[w],f); bad=((a*b).sum(1)<.2)&big
            if it%40==0: print(n,it,'turned',bad.sum())
            if not bad.any(): break
            q=np.zeros(k); q[w[f[bad]].ravel()]=1
            for _ in range(4): q=np.maximum(q,.75*(M@q>0)*np.maximum(q,(M@q)))
            q=np.minimum(q,1)[:,None]; P=(1-.6*q)*P+.6*q*(M@P)
        X=v0+P[w]; d=np.linalg.norm(X-np.array(v),axis=1)*1000; print(n,'end',bad.sum(),'after',it,'moved >0.3 mm',(d>.3).sum(),'max mm',d.max().round(1)); v=X.astype(np.float32)
    o.append((n,m,v,F))
pickle.dump(o,open(sys.argv[3],'wb'))
