"""Round 11: geometry-aware calibration gate across multiple embedding morphologies."""
import numpy as np
from spherical_landmark_round10 import make,fps,nys_power,scores,N,D,K,NTR
PGRID=(.5,.65,.8,.9,1.0)
def retention(a,b,k=10):
 aa=a.copy();bb=b.copy();np.fill_diagonal(aa,-np.inf);np.fill_diagonal(bb,-np.inf);ia=np.argpartition(aa,-k,axis=1)[:,-k:];ib=np.argpartition(bb,-k,axis=1)[:,-k:]
 return np.mean([len(set(ia[i])&set(ib[i]))/k for i in range(len(a))])
def choose(cal,tr,ids,threshold=.9):
 raw=[z[tr]@z[tr].T for z in cal];cand=[]
 for p in PGRID:
  pred=[nys_power(z,tr,ids,p) for z in cal]; ret=np.mean([retention(a,b) for a,b in zip(pred,raw)])
  den=np.mean([np.linalg.norm(a,'fro') for a in pred]);err=[]
  for i,a in enumerate(pred):
   for b in pred[i+1:]:err.append(np.linalg.norm(a-b,'fro')/den)
  if ret>=threshold:cand.append((float(np.mean(err)),p,float(ret)))
 return min(cand)[1] if cand else 1.0

def run(seed,shape,drift):
 x,G,y,V=make(seed,shape,drift);tr=np.arange(NTR);te=np.arange(NTR,N);cal=V[:4];test=V[4:];S=np.mean([z@z.T for z in cal],axis=0);ids=fps(S,tr,40);p=choose(cal,tr,ids)
 out={'raw':[z[te]@z[te].T for z in test], 'gated':[nys_power(z,te,ids,p) for z in test]};return p,{k:scores(v,G[np.ix_(te,te)],y[te]) for k,v in out.items()}
if __name__=='__main__':
 for shape in ('mixture','vMF','lowrank','uniform'):
  for drift in ('mild','strong','anisotropic','outlier'):
   r=[run(8000+i,shape,drift) for i in range(20)];ps=[a[0] for a in r];print('\n',shape,drift,'selected', {p:ps.count(p) for p in PGRID})
   for name in ('raw','gated'):
    a=np.stack([z[1][name] for z in r]);print(name,np.round(a.mean(0),4).tolist(),np.round(a.std(0,ddof=1),4).tolist())
