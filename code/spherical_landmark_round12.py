"""Round 12: data-driven landmark selector ablation at fixed budgets."""
import numpy as np
from spherical_landmark_round10 import make,nys_power,scores,N,D,K,NTR

def fps(S,c,m):
 D2=np.maximum(0,2-2*np.clip(S[np.ix_(c,c)],-1,1));ids=[int(np.argmin(D2.mean(0)))];near=D2[ids[0]].copy()
 while len(ids)<m:
  j=int(np.argmax(near));ids.append(j);near=np.minimum(near,D2[j])
 return c[np.array(ids)]
def pivot(S,c,m):
 # Greedy kernel pivoted-Cholesky residual variance selection.
 A=(S[np.ix_(c,c)]+S[np.ix_(c,c)].T)/2;diag=np.maximum(np.diag(A).copy(),0);L=np.zeros((len(c),m));ids=[]
 for t in range(m):
  p=int(np.argmax(diag));ids.append(p);den=np.sqrt(max(diag[p],1e-12));v=(A[:,p]-L[:,:t]@L[p,:t])/den;L[:,t]=v;diag=np.maximum(diag-v*v,0);diag[ids]=-np.inf
 return c[np.asarray(ids)]
def central(S,c,m):return c[np.argsort(-S[np.ix_(c,c)].mean(0))[:m]]
def leverage(S,c,m):
 A=(S[np.ix_(c,c)]+S[np.ix_(c,c)].T)/2;w,U=np.linalg.eigh(A);U=U[:,np.argsort(w)[-m:]];score=np.sum(U*U,axis=1);return c[np.argsort(-score)[:m]]
def run(seed,shape,drift):
 x,G,y,V=make(seed,shape,drift);tr=np.arange(NTR);te=np.arange(NTR,N);cal=V[:4];test=V[4:];S=np.mean([z@z.T for z in cal],axis=0);ref=G[np.ix_(te,te)];out={}
 for m in (24,32,40):
  sels={'fps':fps(S,tr,m),'pivot':pivot(S,tr,m),'central':central(S,tr,m),'leverage':leverage(S,tr,m)}
  rg=np.random.default_rng(seed+m);sels['random']=rg.choice(tr,m,replace=False)
  for name,ids in sels.items():
   out[f'{name}{m}']=[nys_power(z,te,ids,.8) for z in test]
 return {name:scores(a,ref,y[te]) for name,a in out.items()}
if __name__=='__main__':
 for shape in ('mixture','vMF'):
  for drift in ('mild','strong','anisotropic','outlier'):
   R=[run(10000+i,shape,drift) for i in range(20)];print('\n',shape,drift)
   for m in (24,32,40):
    for sel in ('fps','pivot','central','leverage','random'):
     a=np.stack([r[f'{sel}{m}'] for r in R]);print(sel,m,np.round(a.mean(0),4).tolist(),np.round(a.std(0,ddof=1),4).tolist())
