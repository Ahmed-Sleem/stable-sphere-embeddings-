"""Cross-fitted test of a data-driven multi-scale landmark consensus algorithm.
Synthetic only; no neural training, no learned selector, no manually fixed anchor IDs.
"""
import numpy as np
from scipy.stats import spearmanr

def unit(a):return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-12)
def synth(seed,n=120,d=18,k=4):
 r=np.random.default_rng(seed); y=np.repeat(np.arange(k),n//k)
 c=r.normal(size=(k,d)); c/=np.linalg.norm(c,axis=1,keepdims=True)
 x=unit(c[y]*.95+.88*r.normal(size=(n,d)))
 return x,y

def anchor_path(x):
 # Greedy max-min coverage gives a deterministic nested candidate order.
 # Select anchor count by a Nyström one-standard-error rule: estimate kernel
 # reconstruction error, bootstrap uncertainty over rows, then choose the smallest
 # subset statistically indistinguishable from the best reconstruction.
 sim=np.clip(x@x.T,-1,1); G=np.maximum(0,(sim+sim.T)/2); d2=np.maximum(0,2-2*sim)
 order=[int(np.argmin(d2.mean(0)))]; nearest=d2[order[0]].copy()
 while len(order)<len(x):
  p=int(np.argmax(nearest)); order.append(p); nearest=np.minimum(nearest,d2[p])
 order=np.asarray(order); errors=[]; rowerrs=[]
 for m in range(1,len(x)+1):
  ids=order[:m]; C=G[:,ids]; W=G[np.ix_(ids,ids)]
  ridge=np.finfo(float).eps*max(1.0,float(np.trace(W)))*m
  approx=C@np.linalg.pinv(W+ridge*np.eye(m))@C.T
  e=(G-approx)**2; row=np.mean(e,axis=1); rowerrs.append(row); errors.append(float(row.mean()))
 errors=np.asarray(errors); best=int(np.argmin(errors)); se=float(np.std(rowerrs[best],ddof=1))
 sizes=[]
 for mult in (1,2,3):
  eligible=np.flatnonzero(errors<=errors[best]+mult*se)
  if len(eligible): sizes.append(int(eligible[0]+1))
 sizes=sorted(set(sizes))
 return order[:sizes[0]], [order[:m] for m in sizes], errors, se

def output_signature(z,anchors): return unit(np.clip(z@z[anchors].T,-1,1))
def gram(z):return z@z.T
def metrics(embs,x,y):
 gs=[gram(z) for z in embs]; G=x@x.T; iu=np.triu_indices(len(x),1); ee=[];rr=[];oo=[]
 for i in range(len(gs)):
  a=gs[i].copy();np.fill_diagonal(a,-np.inf);ai=np.argpartition(a,-10,axis=1)[:,-10:]
  for j in range(i+1,len(gs)):
   b=gs[j];ee.append(np.linalg.norm(gs[i]-b,'fro')/np.linalg.norm(G,'fro'));rr.append(spearmanr(gs[i][iu],b[iu]).statistic)
   q=b.copy();np.fill_diagonal(q,-np.inf);bi=np.argpartition(q,-10,axis=1)[:,-10:];oo.append(np.mean([len(set(ai[r])&set(bi[r]))/10 for r in range(len(x))]))
 fidelity=np.mean([np.linalg.norm(g-G,'fro')/np.linalg.norm(G,'fro') for g in gs])
 cls=[]
 for g in gs:
  s=g.copy();np.fill_diagonal(s,-np.inf); ix=np.argpartition(s,-10,axis=1)[:,-10:];cls.append(np.mean(y[ix]==y[:,None]))
 return np.array([np.mean(ee),np.mean(rr),np.mean(oo),fidelity,np.mean(cls)])

def runs(x,seed,drift,nruns=12):
 Z=[];d=x.shape[1]
 for j in range(nruns):
  rg=np.random.default_rng(seed*100+j);q,_=np.linalg.qr(rg.normal(size=(d,d)))
  if drift=='rotation':a=np.eye(d);noise=0
  elif drift=='mild':a=np.diag(np.exp(rg.normal(size=d)*.10));noise=.025
  else:a=np.diag(np.exp(rg.normal(size=d)*.22));noise=.055
  Z.append(unit((x@q)@a+noise*rg.normal(size=x.shape)))
 return Z

def robust_anchor_consensus(train,x,ids):
 # Per document-anchor element: median across training runs. Then row-normalize.
 A=np.stack([np.clip(z@z[ids].T,-1,1) for z in train])
 med=np.median(A,axis=0)
 # Leave-one-anchor-out influence estimates reliability; anchors with extreme influence get lower weight.
 influence=[]
 for j in range(len(ids)):
  keep=np.arange(len(ids))!=j
  loo=np.median(A[:,:,keep],axis=0)
  influence.append(np.mean(np.abs(loo-med[:,keep])))
 infl=np.asarray(influence); w=1/(1+infl/(np.median(infl)+1e-9)); w=w/w.mean()
 return unit(med*w[None,:]),w

def run_case(seed,drift):
 x,y=synth(seed); z=runs(x,seed,drift); ids,scales,curve,se=anchor_path(x)
 ref=z[:6]; test=z[6:]
 base=metrics(test,x,y)
 # Each held-out run in canonical coordinates to same training-only anchors.
 single=[output_signature(q,ids) for q in test]
 single_m=metrics(single,x,y)
 # Each candidate run's full, adaptive landmark signature; multiple scales are concatenated
 # with equal energy, using only scales detected from the coverage curve.
 multi=[]
 for q in test:
  parts=[output_signature(q,a)/np.sqrt(len(scales)) for a in scales]
  multi.append(unit(np.concatenate(parts,axis=1)))
 multi_m=metrics(multi,x,y)
 # Build consensus only from reference seeds; evaluate cross-fit held-out embeddings.
 cons,w=robust_anchor_consensus(ref,x,ids)
 test_sig=[output_signature(q,ids) for q in test]
 rows=[]
 for lam in (0,.25,.5,.75,1):
  out=[unit((1-lam)*s+lam*cons) for s in test_sig]
  rows.append((lam,metrics(out,x,y)))
 # LOO-based lambda: choose on reference runs, optimizing leave-one-run-out prediction error.
 cand=(0,.25,.5,.75,1); losses=[]
 for lam in cand:
  err=[]
  for i,z0 in enumerate(ref):
   tr=[q for j,q in enumerate(ref) if i!=j]
   target,_=robust_anchor_consensus(tr,x,ids)
   si=output_signature(z0,ids); pred=unit((1-lam)*si+lam*target)
   err.append(np.linalg.norm(gram(pred)-gram(target),'fro')/np.linalg.norm(gram(target),'fro'))
  losses.append(np.mean(err))
 lam=cand[int(np.argmin(losses))]
 loo=next(v for a,v in rows if a==lam)
 return {'seed':seed,'scenario':drift,'n_anchors':len(ids),'n_scales':len(scales),'base':base,'single':single_m,'multiscale':multi_m,'lambda_sweep':rows,'loo_lambda':lam,'loo_losses':losses,'loo_test':loo,'anchor_weight_minmax':(float(w.min()),float(w.max()))}

if __name__=='__main__':
 for scenario in ('rotation','mild','strong'):
  results=[run_case(s,scenario) for s in range(100,110)]
  print('\nSCENARIO',scenario,'independent_synthetic_datasets=10')
  for key in ('base','single','multiscale','loo_test'):
   a=np.stack([r[key] for r in results]);print(key,'mean',np.round(a.mean(0),4).tolist(),'sd',np.round(a.std(0,ddof=1),4).tolist())
  print('adaptive_anchor_count_mean_sd',round(np.mean([r['n_anchors'] for r in results]),2),round(np.std([r['n_anchors'] for r in results],ddof=1),2),'scales_mean',round(np.mean([r['n_scales'] for r in results]),2))
  print('loo_lambda_choices',[r['loo_lambda'] for r in results])
  for lam in (0,.25,.5,.75,1):
   a=np.stack([dict(r['lambda_sweep'])[lam] for r in results]);print('lambda',lam,'mean',np.round(a.mean(0),4).tolist())
