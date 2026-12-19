"""Round 3: cross-fitted algorithmic landmark-consensus/shrinkage test."""
import numpy as np, os
from scipy.linalg import eigh
from scipy.stats import spearmanr
N,D,K=120,18,4
rg0=np.random.default_rng(int(os.environ.get('DATA_SEED','2026'))); y=np.repeat(np.arange(K),N//K); c=rg0.normal(size=(K,D)); c/=np.linalg.norm(c,axis=1,keepdims=True)
X=c[y]*.95+.88*rg0.normal(size=(N,D)); X/=np.linalg.norm(X,axis=1,keepdims=True); G=X@X.T
norm=lambda a:a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-12)
def dist2(a):return np.maximum(0,2-2*np.clip(a@a.T,-1,1))
def fps(a,m):
 D2=dist2(a); ids=[int(np.argmin(D2.mean(0)))]; md=D2[ids[0]].copy()
 for _ in range(1,min(m,N)):
  j=int(np.argmax(md));ids.append(j);md=np.minimum(md,D2[j])
 return np.array(ids)
def adaptive(a,maxm=40):
 D2=dist2(a); nn=np.sqrt(np.partition(D2,1,axis=1)[:,1]); floor=np.median(nn); ids=[int(np.argmin(D2.mean(0)))]; md=D2[ids[0]].copy()
 while len(ids)<maxm:
  j=int(np.argmax(md))
  if np.sqrt(md[j])<=floor:break
  ids.append(j);md=np.minimum(md,D2[j])
 return np.array(ids)
def runs(seed,drift):
 out=[]
 for r in range(10):
  qrg=np.random.default_rng(seed*100+r); Q,_=np.linalg.qr(qrg.normal(size=(D,D)))
  noise=.03 if drift=='mild' else .055; scale=.1 if drift=='mild' else .22
  A=np.diag(np.exp(qrg.normal(size=D)*scale))
  out.append(norm((X@Q)@A+noise*qrg.normal(size=X.shape)))
 return out
def psd_embed(g):
 v,u=np.linalg.eigh((g+g.T)/2); ix=np.argsort(v)[-16:]; z=u[:,ix]*np.sqrt(np.maximum(v[ix],0))[None,:]; return norm(z)
def gram(z):return z@z.T
def nystrom_ref(ids):
 C=G[:,ids]; W=G[np.ix_(ids,ids)]; q=C@np.linalg.pinv(W+1e-5*np.eye(len(ids)))@C.T
 d=np.sqrt(np.maximum(np.diag(q),1e-12)); return q/np.outer(d,d)
def metrics(arr):
 gs=[gram(z) if z.ndim==2 and z.shape[1]<N else z for z in arr]; iu=np.triu_indices(N,1); E=[];R=[];O=[]
 for i in range(len(gs)):
  a=gs[i].copy();np.fill_diagonal(a,-np.inf);ai=np.argpartition(a,-10,axis=1)[:,-10:]
  for j in range(i+1,len(gs)):
   b=gs[j];E.append(np.linalg.norm(gs[i]-b,'fro')/np.linalg.norm(G,'fro'));R.append(spearmanr(gs[i][iu],b[iu]).statistic)
   t=b.copy();np.fill_diagonal(t,-np.inf);bi=np.argpartition(t,-10,axis=1)[:,-10:];O.append(np.mean([len(set(ai[k])&set(bi[k]))/10 for k in range(N)]))
 refs=[np.linalg.norm(g-G,'fro')/np.linalg.norm(G,'fro') for g in gs]
 cls=[]
 for g in gs:
  t=g.copy();np.fill_diagonal(t,-np.inf);ii=np.argpartition(t,-10,axis=1)[:,-10:];cls.append(np.mean(y[ii]==y[:,None]))
 return np.mean(E),np.mean(R),np.mean(O),np.mean(refs),np.mean(cls)

def robust_mean(arr,kind):
 a=np.stack(arr)
 if kind=='mean':q=a.mean(0)
 elif kind=='median':q=np.median(a,0)
 elif kind=='trimmed':q=np.sort(a,axis=0)[1:-1].mean(0)
 elif kind=='huber':
  m=np.median(a,0); dev=np.abs(a-m); s=np.median(dev,0)+1e-6; w=np.minimum(1,1.5*s/(dev+1e-12));q=(w*a).sum(0)/w.sum(0)
 return (q+q.T)/2

def screen(drift):
 allr=runs(44,drift); train=allr[:5]; test=allr[5:]
 raw=[gram(z) for z in test]
 print('\n',drift,'raw',tuple(round(float(x),4) for x in metrics(raw)))
 # Reference geometries estimated only from independent training seeds
 for kind in ['mean','median','trimmed','huber']:
  gc=robust_mean([gram(z) for z in train],kind)
  for lam in [.2,.4,.6,.8]:
   pred=[(1-lam)*gram(z)+lam*gc for z in test]
   print(kind,'shrink',lam,tuple(round(float(x),4) for x in metrics(pred)))
 # landmark reference ensemble
 for m in [8,16,32]:
  ids=fps(X,m); ref=nystrom_ref(ids)
  ks=[]
  for z in train:
   r=norm(z@z[ids].T);q=r@r.T;d=np.sqrt(np.maximum(np.diag(q),1e-12));ks.append(q/np.outer(d,d))
  gc=robust_mean(ks,'huber')
  for lam in [.3,.6]:
   pred=[(1-lam)*gram(z)+lam*gc for z in test]
   print('anchor_huber',m,'shrink',lam,tuple(round(float(x),4) for x in metrics(pred)))
 # data-adaptive lambda: choose by held-in leave-one-seed-out predictive error among reference runs
 gc=robust_mean([gram(z) for z in train],'huber'); lambdas=[0,.2,.4,.6,.8]
 losses=[]
 for lam in lambdas:
  vals=[]
  for i,z in enumerate(train):
   others=[gram(q) for j,q in enumerate(train) if j!=i]; target=robust_mean(others,'huber')
   pred=(1-lam)*gram(z)+lam*target
   vals.append(np.linalg.norm(pred-target,'fro')/np.linalg.norm(target,'fro'))
  losses.append(np.mean(vals))
 lam=lambdas[int(np.argmin(losses))]
 pred=[(1-lam)*gram(z)+lam*gc for z in test]
 print('LOO_selected_lambda',lam,'cv_losses',np.round(losses,4).tolist(),'test',tuple(round(float(x),4) for x in metrics(pred)))

screen('mild');screen('strong')
