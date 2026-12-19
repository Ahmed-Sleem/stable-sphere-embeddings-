"""Round 7: out-of-sample document split for multi-scale/LBO spherical landmarks.
Landmarks selected only among calibration documents. Test metrics on disjoint documents.
"""
import numpy as np
from scipy.stats import spearmanr
N,D,K=144,32,6; NTR=96; GRID=(8,12,16,24,32,40)
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-12)
def data(seed,regime):
 r=np.random.default_rng(seed); y=np.repeat(np.arange(K),N//K); cen=unit(r.normal(size=(K,D)));x=unit(1.0*cen[y]+.65*r.normal(size=(N,D)));G=x@x.T;views=[]
 for j in range(8):
  qrg=np.random.default_rng(seed*100+j);Q,_=np.linalg.qr(qrg.normal(size=(D,D)))
  if regime=='mild':s=np.exp(qrg.normal(0,.07,D));noise=.02
  elif regime=='strong':s=np.exp(qrg.normal(0,.18,D));noise=.05
  elif regime=='outlier':s=np.exp(qrg.normal(0,.07,D));noise=.03
  else:s=np.exp(np.linspace(-.25,.25,D));noise=.02
  z=(x@Q)*s+noise*qrg.normal(size=x.shape)
  if regime=='outlier' and j%2==0:
   ix=qrg.choice(N,N//8,False);z[ix]+=qrg.normal(0,.6,(len(ix),D))
  views.append(unit(z))
 return x,G,y,views

def fps(S,candidates,m):
 S=S[np.ix_(candidates,candidates)];D2=np.maximum(0,2-2*np.clip(S,-1,1));ids=[int(np.argmin(D2.mean(0)))];near=D2[ids[0]].copy()
 while len(ids)<min(m,len(candidates)):
  j=int(np.argmax(near));ids.append(j);near=np.minimum(near,D2[j])
 return candidates[np.array(ids)]
def nys_cross(Z,anchor_rows,eval_rows,ids,reg=1e-4,power=1):
 # Same-run cosine kernel, projected via fixed reference-document landmarks.
 C=Z[eval_rows]@Z[ids].T
 W=Z[ids]@Z[ids].T
 w,U=np.linalg.eigh((W+W.T)/2);floor=reg*max(float(np.trace(W))/len(ids),1e-9);inv=(U*(1/np.maximum(w,floor)))@U.T
 A=C@inv@C.T;A=(A+A.T)/2
 if power!=1:
  ev,V=np.linalg.eigh(A);A=(V*np.maximum(ev,0)**power)@V.T
 d=np.sqrt(np.maximum(np.diag(A),1e-10));return A/d[:,None]/d[None,:]
def nys_power_fast(Z,eval_rows,ids,power=.8,reg=1e-4):
 # Exact power of the rank-m Nyström Gram without an n_eval x n_eval eigendecomposition.
 C=Z[eval_rows]@Z[ids].T; W=Z[ids]@Z[ids].T
 w,U=np.linalg.eigh((W+W.T)/2); floor=reg*max(float(np.trace(W))/len(ids),1e-9)
 B=C@(U*(1/np.sqrt(np.maximum(w,floor))))@U.T
 u,s,_=np.linalg.svd(B,full_matrices=False); A=(u*(s**(2*power)))@u.T
 d=np.sqrt(np.maximum(np.diag(A),1e-10)); return A/d[:,None]/d[None,:]

def met(grams,G,y):
 n=len(y);iu=np.triu_indices(n,1);p=[];r=[];j=[]
 for i,A in enumerate(grams):
  A=(A+A.T)/2;ai=A.copy();np.fill_diagonal(ai,-np.inf);ia=np.argpartition(ai,-10,axis=1)[:,-10:]
  for B in grams[i+1:]:
   p.append(np.linalg.norm(A-B,'fro')/np.linalg.norm(G,'fro'));r.append(spearmanr(A[iu],B[iu]).statistic);bi=B.copy();np.fill_diagonal(bi,-np.inf);ib=np.argpartition(bi,-10,axis=1)[:,-10:];j.append(np.mean([len(set(ia[k])&set(ib[k]))/10 for k in range(n)]))
 f=np.mean([np.linalg.norm(A-G,'fro')/np.linalg.norm(G,'fro') for A in grams]); c=[]
 for A in grams:
  B=A.copy();np.fill_diagonal(B,-np.inf);ix=np.argpartition(B,-10,axis=1)[:,-10:];c.append(np.mean(y[ix]==y[:,None]))
 return np.array([np.mean(p),np.mean(r),np.mean(j),f,np.mean(c)])
def evalone(seed,regime):
 x,G,y,V=data(seed,regime); tr=np.arange(NTR);te=np.arange(NTR,N); cal=V[:4];hold=V[4:];S=np.mean([z@z.T for z in cal],axis=0)
 # Landmark IDs are chosen only from training documents.
 out={'raw':[z[np.ix_(te,range(D))]@z[np.ix_(te,range(D))].T for z in hold]}
 for m in GRID:
  ids=fps(S,tr,m); out[f'nys{m}']=[nys_cross(z,tr,te,ids) for z in hold]
  if m>=16:
   for pp in (.65,.8,.95):out[f'nys{m}_power{pp}']=[nys_cross(z,tr,te,ids,power=pp) for z in hold]
   if m==40:
    rawlist=[z[te]@z[te].T for z in hold]; powered=[nys_cross(z,tr,te,ids,power=.8) for z in hold]
    for alpha in (.25,.5,.75):out[f'blend_alpha{alpha}']=[alpha*a+(1-alpha)*b for a,b in zip(rawlist,powered)]
 # Leave-block-out: average over overlapping omitted-block landmark sets; regularize against omitted blocks.
 for m in (24,32,40):
  ids=fps(S,tr,m)
  for block in (4,8):
   preds=[]
   for z in hold:
    fold=[]
    for start in range(0,m,block):
     keep=np.r_[np.arange(start),np.arange(start+block,m)]
     if len(keep)>=8:fold.append(nys_cross(z,tr,te,ids[keep]))
    preds.append(np.mean(fold,axis=0))
   out[f'lbo{m}_b{block}']=preds
 # Multi-scale: use nested Nyström estimates with equal weighted similarity averaging.
 for sizes in ((12,24,40),(16,32,40)):
  ids0=fps(S,tr,max(sizes));pred=[]
  for z in hold:
   ks=[nys_cross(z,tr,te,ids0[:m]) for m in sizes];pred.append(np.mean(ks,axis=0))
  out['multi'+'_'.join(map(str,sizes))]=pred
 # Calibration-only CV to choose m. Split train docs into 3 folds; fit landmark ordering on folds' train docs.
 # CV score is kernel reconstruction error on held-out calibration rows (no test documents involved).
 cv={m:[] for m in GRID}
 for fold in range(3):
  val=tr[fold::3]; fit=np.setdiff1d(tr,val); Sfit=np.mean([z@z.T for z in cal],axis=0); order=fps(Sfit,fit,max(GRID))
  for m in GRID:
   preds=[nys_cross(z,fit,val,order[:m]) for z in cal]; target=np.mean([z[val]@z[val].T for z in cal],axis=0)
   cv[m].append(np.mean([np.linalg.norm(a-target,'fro')/np.linalg.norm(target,'fro') for a in preds]))
 chosen=min(GRID,key=lambda m:np.mean(cv[m]))
 ids=fps(S,tr,chosen);out['cv_selected']=[nys_cross(z,tr,te,ids) for z in hold]
 return chosen,{k:met(a,G[np.ix_(te,te)],y[te]) for k,a in out.items()}
if __name__=='__main__':
 for regime in ('mild','strong','anisotropic','outlier'):
  results=[evalone(2500+i,regime) for i in range(30)];choices=[r[0] for r in results];print('\n',regime,'n=30 CV m choices',{m:choices.count(m) for m in GRID})
  for name in ('raw','nys16','nys24','nys32','nys40','nys40_power0.65','nys40_power0.8','nys40_power0.95','blend_alpha0.25','blend_alpha0.5','blend_alpha0.75','lbo32_b4','lbo40_b4','multi_12_24_40','multi_16_32_40','cv_selected'):
   if name not in results[0][1]:continue
   a=np.stack([r[1][name] for r in results]);print(name,'mean',np.round(a.mean(0),4).tolist(),'sd',np.round(a.std(0,ddof=1),4).tolist())
