"""Round 5: stress-test promising spherical kernel shrinkage and landmark approximations.
Synthetic CPU benchmark. Independent datasets, held-out transformed runs; no labels used for fitting.
"""
import numpy as np
from scipy.stats import spearmanr
N,D,K=180,48,6

def unit(x):return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-12)
def gen(seed,regime):
 r=np.random.default_rng(seed); y=np.repeat(np.arange(K),N//K); centers=unit(r.normal(size=(K,D)))
 x=unit(1.05*centers[y]+.62*r.normal(size=(N,D))); G=x@x.T; views=[]
 for j in range(10):
  qrg=np.random.default_rng(seed*100+j); Q,_=np.linalg.qr(qrg.normal(size=(D,D)))
  if regime=='rotation': scales=np.ones(D); noise=0
  elif regime=='mild':scales=np.exp(qrg.normal(0,.07,D));noise=.025
  elif regime=='strong':scales=np.exp(qrg.normal(0,.18,D));noise=.055
  elif regime=='anisotropic':scales=np.exp(np.linspace(-.28,.28,D));noise=.025
  elif regime=='outlier':scales=np.exp(qrg.normal(0,.07,D));noise=.035
  z=(x@Q)*scales+noise*qrg.normal(size=x.shape)
  if regime=='outlier' and j%2==0:
   ids=qrg.choice(N,N//8,replace=False); z[ids]+=qrg.normal(0,.7,(len(ids),D))
  views.append(unit(z))
 return x,G,y,views

def grammetrics(grams,G,y):
 iu=np.triu_indices(N,1); p=[];rho=[];jac=[]
 for i,A in enumerate(grams):
  A=(A+A.T)/2; ai=A.copy();np.fill_diagonal(ai,-np.inf); ni=np.argpartition(ai,-10,axis=1)[:,-10:]
  for B0 in grams[i+1:]:
   B=(B0+B0.T)/2;p.append(np.linalg.norm(A-B,'fro')/np.linalg.norm(G,'fro'));rho.append(float(spearmanr(A[iu],B[iu]).statistic));bi=B.copy();np.fill_diagonal(bi,-np.inf); nj=np.argpartition(bi,-10,axis=1)[:,-10:];jac.append(np.mean([len(set(ni[q])&set(nj[q]))/10 for q in range(N)]))
 fidelity=np.mean([np.linalg.norm(A-G,'fro')/np.linalg.norm(G,'fro') for A in grams]);prec=[]
 for A in grams:
  B=A.copy();np.fill_diagonal(B,-np.inf);ix=np.argpartition(B,-10,axis=1)[:,-10:];prec.append(np.mean(y[ix]==y[:,None]))
 return np.array([np.mean(p),np.mean(rho),np.mean(jac),fidelity,np.mean(prec)])

def spectral_power(z,p):
 K0=z@z.T; w,U=np.linalg.eigh((K0+K0.T)/2);w=np.maximum(w,0);A=(U*w**p)@U.T;d=np.sqrt(np.maximum(np.diag(A),1e-12));return A/d[:,None]/d[None,:]
def fps(S,m):
 d=np.maximum(0,2-2*np.clip(S,-1,1));ids=[int(np.argmin(d.mean(0)))];near=d[ids[0]].copy()
 while len(ids)<m:
  j=int(np.argmax(near));ids.append(j);near=np.minimum(near,d[j])
 return np.array(ids)
def nys(K0,ids,reg=1e-5):
 C=K0[:,ids];W=(K0[np.ix_(ids,ids)]+K0[np.ix_(ids,ids)].T)/2;w,U=np.linalg.eigh(W); floor=reg*max(float(np.trace(W))/len(ids),1e-9); inv=(U*(1/np.maximum(w,floor)))@U.T;A=C@inv@C.T;d=np.sqrt(np.maximum(np.diag(A),1e-10));return A/d[:,None]/d[None,:]
def methods(views,cal):
 # Shared anchor IDs are picked from a calibration-only average cosine Gram.
 S=np.mean([z@z.T for z in cal],axis=0); ids={m:fps(S,m) for m in (16,32,48,64)}; out={}
 for p in (.35,.5,.65,.8):out[f'spectral_power_{p}']=[spectral_power(z,p) for z in views]
 # Cosine/RBF transformations; angular bandwidth from calibration median pair distance.
 sims=[z@z.T for z in cal]; med=float(np.median([np.median(np.arccos(np.clip(s[np.triu_indices(N,1)],-1,1))) for s in sims]));
 for tau in (.5,1,2):
  out[f'angular_rbf_{tau}']=[np.exp(-np.arccos(np.clip(z@z.T,-1,1))**2/(2*(tau*med)**2)) for z in views]
 for power in (2,3):out[f'cosine_poly_{power}']=[np.clip(z@z.T,0,1)**power for z in views]
 for m in (16,32,48,64):
  for name in ('nystrom','nys_power05'):
   arr=[]
   for z in views:
    A=nys(z@z.T,ids[m]);
    if name=='nys_power05':
     w,U=np.linalg.eigh((A+A.T)/2);w=np.maximum(w,0);A=(U*np.sqrt(w))@U.T;d=np.sqrt(np.maximum(np.diag(A),1e-12));A=A/d[:,None]/d[None,:]
    arr.append(A)
   out[f'{name}_{m}']=arr
 # Multi-scale landmark rows as a kernel approximation (average of scale-wise Nyström), not raw concatenation.
 idx=fps(S,64)
 for sets in ((16,32),(16,32,64)):
  idslist=[idx[:m] for m in sets]
  out['multi_nys_'+'_'.join(map(str,sets))]=[np.mean([nys(z@z.T,a) for a in idslist],axis=0) for z in views]
 return out

def run(seed,regime):
 x,G,y,v=gen(seed,regime); cal=v[:5]; test=v[5:]; result={'raw':[z@z.T for z in test]}; result.update(methods(test,cal));return {k:grammetrics(a,G,y) for k,a in result.items()}
if __name__=='__main__':
 for regime in ('rotation','mild','strong','anisotropic','outlier'):
  agg={}
  for seed in range(40):
   for k,v in run(900+seed,regime).items():agg.setdefault(k,[]).append(v)
  raw=np.stack(agg['raw']).mean(0)
  print('\nREGIME',regime,'independent datasets=40; raw=',np.round(raw,4).tolist())
  # Emit focused method ranking, emphasizing geometry stability with clean-fidelity guardrail.
  rows=[]
  for name,v in agg.items():
   a=np.stack(v);mu=a.mean(0);sd=a.std(0,ddof=1)
   if name=='raw' or name.startswith(('spectral_power','nys_power05','multi_nys','nystrom_','angular_rbf','cosine_poly')):
    rows.append((mu[0],name,mu,sd))
  for _,name,mu,sd in sorted(rows)[:22]:
   print(name,'mean±sd',' '.join(f'{a:.4f}±{b:.4f}' for a,b in zip(mu,sd)),'dPIP',round(mu[0]-raw[0],4),'drho',round(mu[1]-raw[1],4),'dJ',round(mu[2]-raw[2],4),'dF',round(mu[3]-raw[3],4))
