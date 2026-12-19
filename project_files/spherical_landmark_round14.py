"""Round 14: merge FPS coverage + pivoted residual selection; conservative raw fallback.
Calibration-only landmark count/power selection, disjoint held-out documents.
"""
import numpy as np
from scipy.stats import spearmanr
from spherical_landmark_round10 import make,scores,N,D,K,NTR
MGRID=(8,12,16,20,24,28,32,36,40);PGRID=(.65,.8,.9,1.0)
def joint_order(S,c,m):
 A=(S[np.ix_(c,c)]+S[np.ix_(c,c)].T)/2;dist=np.maximum(0,2-2*np.clip(A,-1,1));n=len(c);ids=[int(np.argmin(dist.mean(0)))];nearest=dist[ids[0]].copy();L=np.zeros((n,m));res=np.maximum(np.diag(A).copy(),0)
 for t in range(1,m):
  fs=nearest/max(float(nearest.max()),1e-12);ps=np.maximum(res,0)/max(float(np.max(np.maximum(res,0))),1e-12);fs[ids]=0;ps[ids]=0;score=np.sqrt(np.maximum(fs*ps,0));score[ids]=-np.inf;p=int(np.argmax(score));ids.append(p)
  den=np.sqrt(max(res[p],1e-12));v=(A[:,p]-L[:,:t]@L[p,:t])/den;L[:,t]=v;res=np.maximum(res-v*v,0);res[ids]=-np.inf
 return c[np.array(ids)]
def fps_order(S,c,m):
 D2=np.maximum(0,2-2*np.clip(S[np.ix_(c,c)],-1,1));ids=[int(np.argmin(D2.mean(0)))];near=D2[ids[0]].copy()
 while len(ids)<m:
  p=int(np.argmax(near));ids.append(p);near=np.minimum(near,D2[p])
 return c[np.array(ids)]
def pivot_order(S,c,m):
 A=(S[np.ix_(c,c)]+S[np.ix_(c,c)].T)/2;n=len(c);diag=np.maximum(np.diag(A).copy(),0);L=np.zeros((n,m));ids=[]
 for t in range(m):
  p=int(np.argmax(diag));ids.append(p);v=(A[:,p]-L[:,:t]@L[p,:t])/np.sqrt(max(diag[p],1e-12));L[:,t]=v;diag=np.maximum(diag-v*v,0);diag[ids]=-np.inf
 return c[np.array(ids)]
def nys(z,rows,ids,p=1,reg=1e-4):
 C=z[rows]@z[ids].T;W=z[ids]@z[ids].T;w,U=np.linalg.eigh((W+W.T)/2);fl=reg*max(float(np.trace(W))/len(ids),1e-9);B=C@(U*(1/np.sqrt(np.maximum(w,fl))))@U.T;u,s,_=np.linalg.svd(B,full_matrices=False);A=(u*(s**(2*p)))@u.T;d=np.sqrt(np.maximum(np.diag(A),1e-10));return A/d[:,None]/d[None,:]
def cv_count(cal,tr,S,order_fn):
 loss={m:[] for m in MGRID}
 for fold in range(3):
  val=tr[fold::3];fit=np.setdiff1d(tr,val);order=order_fn(S,fit,max(MGRID));target=np.mean([z[val]@z[val].T for z in cal],axis=0)
  for m in MGRID:
   L=[nys(z,val,order[:m]) for z in cal];loss[m].append(np.mean([np.linalg.norm(a-target,'fro')/np.linalg.norm(target,'fro') for a in L]))
 means={m:np.mean(v) for m,v in loss.items()};best=min(MGRID,key=lambda m:means[m]);se=np.std(loss[best],ddof=1)/np.sqrt(3);return next(m for m in MGRID if means[m]<=means[best]+se)
def retention(a,b,k=10):
 aa=a.copy();bb=b.copy();np.fill_diagonal(aa,-np.inf);np.fill_diagonal(bb,-np.inf);ia=np.argpartition(aa,-k,axis=1)[:,-k:];ib=np.argpartition(bb,-k,axis=1)[:,-k:];return np.mean([len(set(ia[i])&set(ib[i]))/k for i in range(len(a))])
def gate_power(cal,tr,ids,threshold=.95,rho_floor=.98):
 raw=[z[tr]@z[tr].T for z in cal];raw_err=[]
 for i,a in enumerate(raw):
  for b in raw[i+1:]:raw_err.append(np.linalg.norm(a-b,'fro')/np.mean([np.linalg.norm(q,'fro') for q in raw]))
 rawerr=np.mean(raw_err);eligible=[]
 for p in PGRID:
  pred=[nys(z,tr,ids,p) for z in cal];ret=np.mean([retention(a,b) for a,b in zip(pred,raw)]);rho=np.mean([spearmanr(a[np.triu_indices(len(a),1)],b[np.triu_indices(len(b),1)]).statistic for a,b in zip(pred,raw)])
  errs=[]
  for i,a in enumerate(pred):
   for b in pred[i+1:]:errs.append(np.linalg.norm(a-b,'fro')/np.mean([np.linalg.norm(q,'fro') for q in pred]))
  stability=np.mean(errs)
  if ret>=threshold and rho>=rho_floor and stability<rawerr:eligible.append((stability,p,ret,rho))
 if not eligible:return None
 return min(eligible)[1]
def run(seed,shape,drift):
 x,G,y,V=make(seed,shape,drift);tr=np.arange(NTR);te=np.arange(NTR,N);cal=V[:4];hold=V[4:];S=np.mean([z@z.T for z in cal],axis=0)
 m=cv_count(cal,tr,S,joint_order);ids=joint_order(S,tr,m);p=gate_power(cal,tr,ids);raw=[z[te]@z[te].T for z in hold];out=[nys(z,te,ids,p) for z in hold] if p is not None else raw
 return m,p,{'raw':scores(raw,G[np.ix_(te,te)],y[te]),'gated':scores(out,G[np.ix_(te,te)],y[te])}
if __name__=='__main__':
 for shape in ('mixture','vMF','lowrank','uniform'):
  for drift in ('mild','strong','anisotropic','outlier'):
   R=[run(15000+i,shape,drift) for i in range(20)];ms=[x[0] for x in R];ps=[x[1] for x in R];print('\n',shape,drift,'m_counts',{m:ms.count(m) for m in MGRID},'p_counts',{p:ps.count(p) for p in set(ps)})
   for key in ('raw','gated'):
    a=np.stack([z[2][key] for z in R]);print(key,np.round(a.mean(0),4).tolist(),np.round(a.std(0,ddof=1),4).tolist())
