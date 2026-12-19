"""Round 20: calibrate safety-gate strictness against vMF failures and controls."""
import numpy as np
from spherical_landmark_round10 import make,scores,N,NTR
from spherical_landmark_round14 import cv_count,pivot_order,nys

def ret(a,b):
 aa=a.copy();bb=b.copy();np.fill_diagonal(aa,-np.inf);np.fill_diagonal(bb,-np.inf);ia=np.argpartition(aa,-10,axis=1)[:,-10:];ib=np.argpartition(bb,-10,axis=1)[:,-10:];return np.mean([len(set(ia[i])&set(ib[i]))/10 for i in range(len(a))])
def gate(cal,tr,ids,rho_floor,ret_floor):
 raw=[z[tr]@z[tr].T for z in cal];pairs=np.triu_indices(len(tr),1);raw_st=np.mean([np.linalg.norm(a-b,'fro')/np.mean([np.linalg.norm(z,'fro') for z in raw]) for i,a in enumerate(raw) for b in raw[i+1:]]);cand=[]
 for p in (.65,.8,.9,1.0):
  out=[nys(z,tr,ids,p) for z in cal];r=np.mean([ret(a,b) for a,b in zip(out,raw)]);rho=np.mean([np.corrcoef(a[pairs],b[pairs])[0,1] for a,b in zip(out,raw)]);st=np.mean([np.linalg.norm(a-b,'fro')/np.mean([np.linalg.norm(z,'fro') for z in out]) for i,a in enumerate(out) for b in out[i+1:]])
  if r>=ret_floor and rho>=rho_floor and st<raw_st:cand.append((st,p))
 return min(cand)[1] if cand else None

def run(seed,shape,drift):
 x,G,y,V=make(seed,shape,drift);tr=np.arange(NTR);te=np.arange(NTR,N);cal=V[:4];hold=V[4:];S=np.mean([z@z.T for z in cal],axis=0);m=cv_count(cal,tr,S,pivot_order);ids=pivot_order(S,tr,m);raw=[z[te]@z[te].T for z in hold];ref=G[np.ix_(te,te)];result={'raw':scores(raw,ref,y[te])};
 for tag,rho,ret0 in (('loose',.98,.95),('strict',.995,.98)):
  p=gate(cal,tr,ids,rho,ret0);pred=[nys(z,te,ids,p) for z in hold] if p is not None else raw;result[tag]=(p,scores(pred,ref,y[te]))
 return result
if __name__=='__main__':
 for shape,drifts in (('mixture',('strong','anisotropic')),('vMF',('mild','strong','anisotropic','outlier')),('lowrank',('strong','outlier'))):
  for drift in drifts:
   R=[run(70000+i,shape,drift) for i in range(30)];print('\n',shape,drift)
   for k in ('raw','loose','strict'):
    if k=='raw':A=np.stack([x[k] for x in R]);print(k,'mean',np.round(A.mean(0),4).tolist());continue
    ps=[x[k][0] for x in R];A=np.stack([x[k][1] for x in R]);print(k,'active',sum(p is not None for p in ps),'p_counts',{p:ps.count(p) for p in set(ps)},'mean',np.round(A.mean(0),4).tolist())
