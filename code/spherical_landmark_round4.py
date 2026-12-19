"""Round 4: controlled normal spherical-embedding geometry benchmark.
CPU NumPy/SciPy. Synthetic proxy, no encoder training. Methods are unsupervised and
select document landmarks from geometry, not labels or hard-coded identities.
"""
import numpy as np
from scipy.stats import spearmanr

N,D,K=160,32,5

def unit(x): return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-12)
def make(seed,regime):
 r=np.random.default_rng(seed); y=np.repeat(np.arange(K),N//K)
 # Unequal cluster concentration and a continuous spherical component avoid an overly easy toy.
 centers=unit(r.normal(size=(K,D))); x=unit(centers[y]*.68+r.normal(size=(N,D))*.73)
 # independent full-rank latent directions give a second, non-cluster structure
 x=unit(.82*x+.18*unit(r.normal(size=(N,D))))
 G=x@x.T; views=[]
 for j in range(8):
  qrg=np.random.default_rng(seed*1000+j); q,_=np.linalg.qr(qrg.normal(size=(D,D)))
  if regime=='rotation': a=np.eye(D); noise=.0
  elif regime=='mild': a=np.diag(np.exp(qrg.normal(0,.08,D))); noise=.025
  elif regime=='strong': a=np.diag(np.exp(qrg.normal(0,.20,D))); noise=.06
  elif regime=='anisotropic':
   ev=np.exp(np.linspace(-.30,.30,D)); a=np.diag(ev);noise=.025
  z=unit((x@q)@a+noise*qrg.normal(size=(N,D)))
  views.append(z)
 return x,G,y,views

def metrics(outputs,G,y):
 grams=[(z@z.T+ (z@z.T).T)/2 for z in outputs]; iu=np.triu_indices(N,1); pip=[];rho=[];jac=[]
 for a in range(len(grams)):
  A=grams[a].copy();np.fill_diagonal(A,-np.inf); ai=np.argpartition(A,-10,axis=1)[:,-10:]
  for b in range(a+1,len(grams)):
   B=grams[b]; pip.append(np.linalg.norm(grams[a]-B,'fro')/np.linalg.norm(G,'fro'))
   rho.append(float(spearmanr(grams[a][iu],B[iu]).statistic))
   C=B.copy();np.fill_diagonal(C,-np.inf);bi=np.argpartition(C,-10,axis=1)[:,-10:]
   jac.append(np.mean([len(set(ai[i])&set(bi[i]))/10 for i in range(N)]))
 fidelity=np.mean([np.linalg.norm(A-G,'fro')/np.linalg.norm(G,'fro') for A in grams])
 cls=[]
 for A in grams:
  C=A.copy();np.fill_diagonal(C,-np.inf);ix=np.argpartition(C,-10,axis=1)[:,-10:]
  cls.append(np.mean(y[ix]==y[:,None]))
 return np.array([np.mean(pip),np.mean(rho),np.mean(jac),fidelity,np.mean(cls)])

def psd_from_gram(G):
 w,U=np.linalg.eigh((G+G.T)/2);return w,U

def spectral(z,power=1.0,rank=None,subtract=0):
 G=z@z.T; w,U=psd_from_gram(G); w=np.maximum(w,0)
 if rank is not None:
  ids=np.argsort(w)[::-1]; keep=ids[:rank]; out=(U[:,keep]*w[keep]**power)@U[:,keep].T
 else:
  floor=np.quantile(w,.45) if subtract=='median' else 0
  v=np.maximum(w-floor,0)**power;out=(U*v)@U.T
 diag=np.maximum(np.diag(out),1e-10);return out/np.sqrt(diag[:,None]*diag[None,:])

def fps_from_similarity(S,m):
 d=np.maximum(0,2-2*np.clip(S,-1,1)); ids=[int(np.argmin(d.mean(0)))]; nearest=d[ids[0]].copy()
 while len(ids)<m:
  p=int(np.argmax(nearest));ids.append(p);nearest=np.minimum(nearest,d[p])
 return np.array(ids)

def nystrom(G,ids,ridge):
 C=G[:,ids];W=G[np.ix_(ids,ids)]; W=(W+W.T)/2
 # stable inverse using eigenvalue floor relative to trace
 w,U=np.linalg.eigh(W);floor=max(ridge*max(float(np.trace(W))/len(ids),1e-10),1e-10)
 inv=(U*(1/np.maximum(w,floor)))@U.T
 A=C@inv@C.T; d=np.sqrt(np.maximum(np.diag(A),1e-10));return A/(d[:,None]*d[None,:])

def process_views(views,G,method,ids=None):
 out=[]
 for z in views:
  if method=='raw': A=z@z.T
  elif method=='center_unit': A=unit(z-z.mean(0));A=A@A.T
  elif method.startswith('pca'):
   rank=int(method.split('_')[1]);A=spectral(z,power=1,rank=rank)
  elif method.startswith('power'):
   p=float(method.split('_')[1]);A=spectral(z,power=p)
  elif method=='noise_floor':A=spectral(z,power=1,subtract='median')
  elif method.startswith('nys'):
   _,m,reg=method.split('_'); A=nystrom(z@z.T,ids,int(m),) if False else nystrom(z@z.T,ids,float(reg))
  elif method.startswith('lbo'):
   _,m,b,reg=method.split('_');m=int(m);b=int(b); pieces=[]
   # Deterministic circular block omissions; same content-free rule each view.
   for start in range(0,m,b):
    keep=np.r_[np.arange(start),np.arange(start+b,m)]
    if len(keep)>=3: pieces.append(nystrom(z@z.T,ids[keep],float(reg)))
   A=np.mean(pieces,axis=0)
  out.append(A)
 return out

def experiment(seed,regime):
 x,G,y,views=make(seed,regime)
 # Landmark set is selected from the average cosine Gram on first four calibration views;
 # evaluation uses the four remaining views. Across views this selection uses IDs only, no labels.
 cal=views[:4]; test=views[4:]
 S=np.mean([z@z.T for z in cal],axis=0)
 # Keep selection invariant to per-view rotations, and balance coverage vs centrality.
 results={}
 for meth in ('raw','center_unit','pca_8','pca_16','pca_24','power_0.5','power_0.75','power_1.25','noise_floor'):
  # Calibration estimates operation parameters only; output measured on heldout views.
  outs=process_views(test,G,meth);results[meth]=metrics_from_grams(outs,G,y)
 for select in ('fps','central'):
  for m in (8,16,24,32):
   ids=fps_from_similarity(S,m) if select=='fps' else np.argsort(-S.mean(0))[:m]
   meth=f'nys_{m}_0.001'; results[f'{select}_{meth}']=metrics_from_grams(process_views(test,G,meth,ids),G,y)
   if m>=16:
    for b in (4,8):
     if b<m:
      lm=f'lbo_{m}_{b}_0.001';results[f'{select}_{lm}']=metrics_from_grams(process_views(test,G,lm,ids),G,y)
 # Multi-scale candidates from a common FPS order; nested scales; equal feature-energy concatenation.
 ids=fps_from_similarity(S,32)
 for scales in ((8,16),(8,16,32),(16,24,32)):
  outs=[]
  for z in test:
   blocks=[]
   for m in scales:
    ids_m=ids[:m]; blocks.append((z@z[ids_m].T)/np.sqrt(len(scales)))
   f=unit(np.concatenate(blocks,axis=1));outs.append(f@f.T)
  results['multiscale_'+'-'.join(map(str,scales))]=metrics_from_grams(outs,G,y)
 return results

def metrics_from_grams(grams,G,y):
 grams=[(A+A.T)/2 for A in grams];iu=np.triu_indices(N,1);p=[];r=[];j=[]
 for a in range(len(grams)):
  A=grams[a].copy();np.fill_diagonal(A,-np.inf);ai=np.argpartition(A,-10,axis=1)[:,-10:]
  for b in range(a+1,len(grams)):
   B=grams[b];p.append(np.linalg.norm(A if False else grams[a]-B,'fro')/np.linalg.norm(G,'fro'));r.append(float(spearmanr(grams[a][iu],B[iu]).statistic));C=B.copy();np.fill_diagonal(C,-np.inf);bi=np.argpartition(C,-10,axis=1)[:,-10:];j.append(np.mean([len(set(ai[i])&set(bi[i]))/10 for i in range(N)]))
 f=np.mean([np.linalg.norm(A-G,'fro')/np.linalg.norm(G,'fro') for A in grams]);cl=[]
 for A in grams:
  C=A.copy();np.fill_diagonal(C,-np.inf);ix=np.argpartition(C,-10,axis=1)[:,-10:];cl.append(np.mean(y[ix]==y[:,None]))
 return np.array([np.mean(p),np.mean(r),np.mean(j),f,np.mean(cl)])

if __name__=='__main__':
 for regime in ('rotation','mild','strong','anisotropic'):
  agg={}
  for seed in range(30):
   for name,val in experiment(500+seed,regime).items():agg.setdefault(name,[]).append(val)
  print('\nREGIME',regime,'n_independent_datasets',30)
  print('method | pair PIP↓ | Gram rho↑ | neighbor Jaccard↑ | clean fidelity↓ | class NN↑')
  for name,rows in sorted(agg.items()):
   a=np.stack(rows);mu=a.mean(0);sd=a.std(0,ddof=1)
   print(name,'|',' '.join(f'{v:.4f}±{s:.4f}' for v,s in zip(mu,sd)))
