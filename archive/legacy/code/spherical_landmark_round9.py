"""Round 9: strictly cross-fitted p selection for out-of-sample Nyström features.
Calibration documents choose the spectral power; disjoint documents evaluate it.
"""
from spherical_landmark_round7 import data,fps,nys_cross,met,N,D,K,NTR,GRID
import numpy as np
PGRID=(.5,.65,.8,.9,1.0)
def nnret(A,B,k=10):
 a=A.copy();b=B.copy();np.fill_diagonal(a,-np.inf);np.fill_diagonal(b,-np.inf);ia=np.argpartition(a,-k,axis=1)[:,-k:];ib=np.argpartition(b,-k,axis=1)[:,-k:]
 return float(np.mean([len(set(ia[i])&set(ib[i]))/k for i in range(len(A))]))
def select_power(cal,tr,ids,ret_floor=.90):
 raw=[z[tr]@z[tr].T for z in cal]; scored=[]
 for p in PGRID:
  out=[nys_cross(z,tr,tr,ids,power=p) for z in cal]
  retain=np.mean([nnret(a,b) for a,b in zip(out,raw)])
  # Pairwise run-to-run PIP, normalized by mean calibration kernel norm.
  den=np.mean([np.linalg.norm(a,'fro') for a in out]);errs=[]
  for i,a in enumerate(out):
   for b in out[i+1:]:errs.append(np.linalg.norm(a-b,'fro')/den)
  if retain>=ret_floor:scored.append((np.mean(errs),p,retain))
 return (min(scored)[1] if scored else 1.0),scored

def evalone(seed,regime):
 x,G,y,V=data(seed,regime);tr=np.arange(NTR);te=np.arange(NTR,N);cal=V[:4];test=V[4:];S=np.mean([z@z.T for z in cal],axis=0);ids=fps(S,tr,32)
 p,cv=select_power(cal,tr,ids); ref=G[np.ix_(te,te)]; names={'raw':[z[te]@z[te].T for z in test]}
 for powr in (.65,.8,1.0):names[f'fixed{powr}']=[nys_cross(z,tr,te,ids,power=powr) for z in test]
 names['adaptive']=[nys_cross(z,tr,te,ids,power=p) for z in test]
 return p,{k:met(v,ref,y[te]) for k,v in names.items()}
if __name__=='__main__':
 for reg in ('mild','strong','anisotropic','outlier'):
  r=[evalone(4000+i,reg) for i in range(40)];ps=[x[0] for x in r];print('\n',reg,'n=40 selected powers',{p:ps.count(p) for p in PGRID})
  for name in ('raw','fixed0.65','fixed0.8','fixed1.0','adaptive'):
   a=np.stack([x[1][name] for x in r]);print(name,'mean',np.round(a.mean(0),4).tolist(),'sd',np.round(a.std(0,ddof=1),4).tolist())
