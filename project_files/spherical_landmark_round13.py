"""Round 13: cross-validated stopping on nested kernel-pivot landmarks."""
import numpy as np
from spherical_landmark_round10 import make,nys_power,scores,N,D,K,NTR
from spherical_landmark_round12 import pivot
GRID=(8,12,16,20,24,28,32,36,40)
def nys_raw(Z,rows,ids,reg=1e-4):
 C=Z[rows]@Z[ids].T;W=Z[ids]@Z[ids].T;w,U=np.linalg.eigh((W+W.T)/2);f=reg*max(float(np.trace(W))/len(ids),1e-9);A=C@(U*(1/np.maximum(w,f)))@U.T@C.T;d=np.sqrt(np.maximum(np.diag(A),1e-10));return A/d[:,None]/d[None,:]
def choose_m(cal,tr,S):
 losses={m:[] for m in GRID}
 for fold in range(3):
  val=tr[fold::3];fit=np.setdiff1d(tr,val);order=pivot(S,fit,max(GRID));target=np.mean([z[val]@z[val].T for z in cal],axis=0)
  for m in GRID:
   ids=order[:m];errs=[np.linalg.norm(nys_raw(z,val,ids)-target,'fro')/np.linalg.norm(target,'fro') for z in cal];losses[m].append(float(np.mean(errs)))
 means={m:np.mean(v) for m,v in losses.items()};best=min(GRID,key=lambda m:means[m]);se=np.std(losses[best],ddof=1)/np.sqrt(3) if len(losses[best])>1 else 0
 chosen=next(m for m in GRID if means[m]<=means[best]+se)
 return chosen,means,losses

def run(seed,shape,drift):
 x,G,y,V=make(seed,shape,drift);tr=np.arange(NTR);te=np.arange(NTR,N);cal=V[:4];test=V[4:];S=np.mean([z@z.T for z in cal],axis=0);m,mu,cv=choose_m(cal,tr,S);ids=pivot(S,tr,m);ref=G[np.ix_(te,te)];out={'raw':[z[te]@z[te].T for z in test],'adaptive':[nys_power(z,te,ids,.8) for z in test]}
 return m,{k:scores(v,ref,y[te]) for k,v in out.items()}
if __name__=='__main__':
 for shape in ('mixture','vMF','lowrank','uniform'):
  for drift in ('mild','strong','anisotropic','outlier'):
   r=[run(12000+i,shape,drift) for i in range(20)];ms=[z[0] for z in r];print('\n',shape,drift,'m', {m:ms.count(m) for m in GRID})
   for key in ('raw','adaptive'):
    a=np.stack([z[1][key] for z in r]);print(key,np.round(a.mean(0),4).tolist(),np.round(a.std(0,ddof=1),4).tolist())
