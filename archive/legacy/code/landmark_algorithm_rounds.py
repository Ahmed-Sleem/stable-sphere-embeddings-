"""Two-round CPU screening of deterministic, data-driven landmark algorithms.
Synthetic proxy only; no encoder is trained and no learned landmark selector is used.
"""
import numpy as np, hashlib, time
from scipy.linalg import eigh
from scipy.stats import spearmanr

N,D,K=120,18,4
rng=np.random.default_rng(2026)
lab=np.repeat(np.arange(K),N//K)
cent=rng.normal(size=(K,D)); cent/=np.linalg.norm(cent,axis=1,keepdims=True)
X=cent[lab]*0.95+0.88*rng.normal(size=(N,D)); X/=np.linalg.norm(X,axis=1,keepdims=True)
G=X@X.T

def normrows(a): return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-12)
def dist2(a): return np.maximum(0,2-2*np.clip(a@a.T,-1,1))
def hash_order(): return sorted(range(N),key=lambda i:hashlib.sha256(f'doc-{i}'.encode()).hexdigest())
def fps(a,m,robust=False):
 D2=dist2(a); ids=[int(np.argmin(D2.mean(0)))]; md=D2[ids[0]].copy()
 for _ in range(1,min(m,N)):
  score=np.minimum(md,np.quantile(md,.98)) if robust else md
  j=int(np.argmax(score)); ids.append(j); md=np.minimum(md,D2[j])
 return np.array(ids)
def pivchol(a,m):
 # greedy pivoted Cholesky residual diagonal for linear kernel
 C=a@a.T; n=len(C); L=np.zeros((n,m)); residual=np.diag(C).copy(); ids=[]
 for t in range(min(m,n)):
  p=int(np.argmax(residual)); ids.append(p)
  if residual[p] < 1e-12: break
  col=(C[:,p]-(L[:,:t]@L[p,:t] if t else 0))/np.sqrt(residual[p]); L[:,t]=col
  residual=np.maximum(0,residual-col**2)
 return np.array(ids)
def dopt(a,m):
 C=a@a.T; ids=[]; rem=set(range(len(C))); L=np.zeros((len(C),m)); r=np.diag(C).copy()
 for t in range(min(m,len(C))):
  p=max(rem,key=lambda i:(r[i],-i)); rem.remove(p); ids.append(p)
  if r[p]<1e-12: break
  col=(C[:,p]-(L[:,:t]@L[p,:t] if t else 0))/np.sqrt(r[p]); L[:,t]=col; r=np.maximum(0,r-col**2)
 return np.array(ids)
def adaptive_fps(a,maxm=40):
 # stop when the next pivot explains less residual coverage than the empirical
 # nearest-neighbour distance scale (data-derived; no fixed anchor identities).
 D2=dist2(a); nn=np.sqrt(np.maximum(0,np.partition(D2,1,axis=1)[:,1])); floor=float(np.median(nn))
 ids=[int(np.argmin(D2.mean(0)))]; md=D2[ids[0]].copy()
 while len(ids)<min(maxm,N):
  j=int(np.argmax(md)); radius=float(np.sqrt(max(md[j],0)))
  if radius<=floor: break
  ids.append(j); md=np.minimum(md,D2[j])
 return np.array(ids),radius,floor
def stable_fps(a,m=8,B=8):
 counts=np.zeros(N)
 for b in range(B):
  e=np.random.default_rng(300+b).normal(size=a.shape)*.035
  ids=fps(normrows(a+e),m); counts[ids]+=1
 # deterministic select high frequency then break ties by input index
 return np.lexsort((np.arange(N),-counts))[:m]
def density_strat(a,m=8):
 D2=dist2(a); density=np.sort(D2,axis=1)[:,1:9].mean(1)
 # spread selection after ranking points by local density bands
 bins=np.quantile(density,np.linspace(0,1,m+1)); ids=[]
 for b in range(m):
  idx=np.flatnonzero((density>=bins[b]) & (density<=(bins[b+1] if b==m-1 else bins[b+1]-1e-12)))
  if len(idx): ids.append(int(idx[np.argmin(D2[idx].mean(1))]))
 return np.array(ids)
def signature(z,ids): return normrows(z@z[ids].T)
def multiscale(z,ids_list):
 parts=[signature(z,ids) for ids in ids_list]
 return normrows(np.concatenate([p/np.sqrt(len(parts)) for p in parts],axis=1))
def gram_from(z): return z@z.T
def folds(ids,nfold=4): return np.array_split(np.asarray(ids),nfold)
def lbo_kernels(z,ids,agg='mean',weights=None):
 ks=[]
 for block in folds(ids):
  sub=np.setdiff1d(ids,block,assume_unique=False)
  if len(sub)<1: continue
  r=signature(z,sub); q=r@r.T; q=q/np.outer(np.sqrt(np.diag(q)),np.sqrt(np.diag(q)))
  ks.append(q)
 A=np.stack(ks)
 if agg=='median': q=np.median(A,axis=0)
 elif agg=='trimmed':
  s=np.sort(A,axis=0); q=np.mean(s[1:-1],axis=0) if len(s)>3 else np.mean(A,axis=0)
 elif agg=='huber':
  med=np.median(A,axis=0); dev=np.abs(A-med); scale=np.median(dev,axis=0)+1e-6
  w=np.minimum(1,1.5*scale[None,:,:]/(dev+1e-12)); q=np.sum(w*A,axis=0)/np.sum(w,axis=0)
 elif agg=='weighted':
  if weights is None: weights=np.ones(len(A))
  q=np.average(A,axis=0,weights=weights)
 else: q=np.mean(A,axis=0)
 return (q+q.T)/2

def adaptive_scales(a):
 # take nested FPS snapshots whenever coverage radius drops by about half; stop by empirical NN floor
 ids,rad,floor=adaptive_fps(a)
 if len(ids)<4: return [fps(a,min(4,N))]
 D2=dist2(a); chosen=[ids[:min(4,len(ids))]]
 for m in range(8,min(len(ids),33),4): chosen.append(ids[:m])
 if len(chosen)==1: chosen.append(ids[:len(ids)])
 return chosen

# Round 1: 10 straightforward variants.
def round1():
 h=np.array(hash_order()); r=np.random.default_rng(5).choice(N,8,replace=False); f=fps(X,8); p=pivchol(X,8)
 ad,_,_=adaptive_fps(X)
 multi=[fps(X,m) for m in (4,8,16)]
 return {
 'R1_hash_uniform8':lambda z:signature(z,h[np.linspace(0,N-1,8,dtype=int)]),
 'R2_seeded_random8':lambda z:signature(z,r),
 'R3_farthest8':lambda z:signature(z,f),
 'R4_pivoted_cholesky8':lambda z:signature(z,p),
 'R5_adaptive_cover_stop':lambda z:signature(z,ad),
 'R6_fixed_multiscale_4_8_16':lambda z:multiscale(z,multi),
 'R7_adaptive_multiscale':lambda z:multiscale(z,adaptive_scales(X)),
 'R8_leave_block_out_mean':lambda z:kernel_embed(lbo_kernels(z,fps(X,16),'mean')),
 'R9_leave_block_out_median':lambda z:kernel_embed(lbo_kernels(z,fps(X,16),'median')),
 'R10_farthest_multiscale_lbo':lambda z:kernel_embed(lbo_kernels(z,np.unique(np.concatenate(multi)),'trimmed')),
 }
def kernel_embed(g):
 g=(g+g.T)/2; vals,vec=eigh(g,subset_by_index=(max(0,N-16),N-1)); vals=np.maximum(vals,0)
 return normrows(vec*np.sqrt(vals)[None,:])
# Round 2: improve reliability, robustness, and data-driven control.
def round2():
 f=fps(X,8); p=pivchol(X,8); ad,_,_=adaptive_fps(X)
 st=stable_fps(X,8); den=density_strat(X,8); dp=dopt(X,8)
 # leave-block-out with selected common fixed anchor pool
 pool=fps(X,24)
 # data-derived scales from adaptive cover snapshots
 scales=adaptive_scales(X)
 Trob=[]
 for b in range(10):
  xp=normrows(X+np.random.default_rng(900+b).normal(size=X.shape)*.035); Trob.append(xp@xp.T)
 TrobG=np.mean(Trob,axis=0)
 def reliability_lbo(z):
  qs=[]; ws=[]
  for block in folds(pool,6):
   sub=np.setdiff1d(pool,block); rr=signature(z,sub); q=rr@rr.T; q=q/np.outer(np.sqrt(np.diag(q)),np.sqrt(np.diag(q)))
   # higher coverage completeness gets a larger predeclared data-derived weight
   cov=np.sqrt(np.min(dist2(X[:,None,:] if False else X)[:,sub],axis=1).mean()+1e-12)
   qs.append(q); ws.append(1/(cov+1e-6))
  return kernel_embed(lbo_kernels(z,pool,'huber'))
 def adapt_reliability(z):
  return kernel_embed(.6*lbo_kernels(z,pool,'huber')+.4*TrobG)
 def influence_prune(z):
  # remove anchors with largest change in mean pair similarity when omitted
  base=lbo_kernels(z,pool,'mean'); scores=[]
  for j in pool:
   sub=np.setdiff1d(pool,[j]); r=signature(z,sub); q=r@r.T
   scores.append(np.mean(np.abs(q-base)))
  keep=np.delete(pool,int(np.argmax(scores))); return signature(z,keep)
 return {
 'R11_d_optimal_landmarks':lambda z:signature(z,dp),
 'R12_robust_clipped_farthest':lambda z:signature(z,fps_robust(X,8)),
 'R13_density_stratified_coverage':lambda z:signature(z,den),
 'R14_bootstrap_stable_pivots':lambda z:signature(z,st),
 'R15_adaptive_nested_scales':lambda z:multiscale(z,scales),
 'R16_anchor_leave_block_huber':lambda z:kernel_embed(lbo_kernels(z,pool,'huber')),
 'R17_robust_perturbation_reference':lambda z:kernel_embed(.5*lbo_kernels(z,pool,'huber')+.5*TrobG),
 'R18_influence_pruned_landmarks':influence_prune,
 'R19_bootstrap_weighted_block_ensemble':lambda z:kernel_embed(lbo_kernels(z,pool,'weighted',weights=np.arange(1,5))),
 'R20_adaptive_multiscale_robust_lbo':adapt_reliability,
 }
def fps_robust(a,m):
 D2=dist2(a); cap=np.quantile(D2,.95); ids=[int(np.argmin(D2.mean(0)))]; md=D2[ids[0]].copy()
 for _ in range(1,m):
  j=int(np.argmax(np.minimum(md,cap))); ids.append(j); md=np.minimum(md,D2[j])
 return np.array(ids)

def make_runs(seed,scenario):
 out=[]
 for r in range(8):
  rg=np.random.default_rng(seed*100+r); Q,_=np.linalg.qr(rg.normal(size=(D,D)))
  if scenario=='rotation_only': A=np.eye(D); noise=0.0
  elif scenario=='mild_drift': A=np.diag(np.exp(rg.normal(size=D)*.10)); noise=.025
  else: A=np.diag(np.exp(rg.normal(size=D)*.22)); noise=.055
  z=normrows((X@Q)@A + noise*rg.normal(size=X.shape)); out.append(z)
 return out

def scores(arr,runs):
 mats=[q@q.T for q in arr]; ref=[]; prs=[]; cor=[]; ov=[]; feat=[]
 iu=np.triu_indices(N,1);
 for i in range(len(mats)):
  ref.append(np.linalg.norm(mats[i]-G,'fro')/np.linalg.norm(G,'fro'))
  si=mats[i].copy(); np.fill_diagonal(si,-np.inf); ni=np.argpartition(si,-10,axis=1)[:,-10:]
  for j in range(i+1,len(mats)):
   prs.append(np.linalg.norm(mats[i]-mats[j],'fro')/np.linalg.norm(G,'fro'))
   cor.append(spearmanr(mats[i][iu],mats[j][iu]).statistic)
   sj=mats[j].copy(); np.fill_diagonal(sj,-np.inf); nj=np.argpartition(sj,-10,axis=1)[:,-10:]
   ov.append(np.mean([len(set(ni[x])&set(nj[x]))/10 for x in range(N)]))
 # same-class neighbor precision on average
 cls=[]
 for q in mats:
  t=q.copy(); np.fill_diagonal(t,-np.inf); ix=np.argpartition(t,-10,axis=1)[:,-10:]; cls.append(np.mean(lab[ix]==lab[:,None]))
 return (float(np.mean(prs)),float(np.mean(cor)),float(np.mean(ov)),float(np.mean(ref)),float(np.mean(cls)))

# old controls: raw Gram and all-run consensus; benchmark both on each scenario.
allout=[]
for scenario in ('rotation_only','mild_drift','strong_drift'):
 runs=make_runs(12,scenario)
 print('\nSCENARIO',scenario)
 print('BASE_RAW','|','|'.join(f'{x:.4f}' for x in scores(runs,runs)))
 # exact coordinate-only contrast: raw vector RMSE may move though Gram does not.
 methods={**round1(),**round2()}
 results=[]
 for name,fn in methods.items():
  t=time.perf_counter(); arr=[fn(z) for z in runs]; sec=time.perf_counter()-t
  q=scores(arr,runs); results.append((name,q,sec))
  print(name,'|','|'.join(f'{x:.4f}' for x in q),'|sec',f'{sec:.3f}')
 cons=kernel_embed(np.mean([z@z.T for z in runs],axis=0)); print('OLD_RUN_CONSENSUS','|','|'.join(f'{x:.4f}' for x in scores([cons]*8,runs)))
 allout.extend((scenario,name,q,sec) for name,q,sec in results)
