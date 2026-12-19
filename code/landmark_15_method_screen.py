"""CPU-only synthetic proxy screen: 10 landmark variants + 5 other stabilizers.
No neural encoder training; output transformations are deliberately labeled proxies.
"""
import numpy as np
from scipy.linalg import eigh
from scipy.stats import spearmanr

# synthetic text-like spherical cloud
rng0=np.random.default_rng(31); n,din,dout,K=144,20,12,4
labels=np.repeat(np.arange(K),n//K)
centers=rng0.normal(size=(K,din)); centers/=np.linalg.norm(centers,axis=1,keepdims=True)
X=centers[labels]*1.1+0.75*rng0.normal(size=(n,din)); X/=np.linalg.norm(X,axis=1,keepdims=True)
G=X@X.T; norm=lambda z:z/np.maximum(np.linalg.norm(z,axis=1,keepdims=True),1e-12)
raw=[]
for s in range(8):
 r=np.random.default_rng(100+s); W=r.normal(size=(din,dout))/np.sqrt(din)
 raw.append(norm(X@W+0.10*r.normal(size=(n,dout))))

def emb(Ker,dim=dout):
 Ker=(Ker+Ker.T)/2
 vals,vec=eigh(Ker,subset_by_index=(max(0,n-dim),n-1)); vals=np.maximum(vals,0)
 z=vec*np.sqrt(vals)[None,:]; return norm(z)
def normgram(q):
 d=np.sqrt(np.maximum(np.diag(q),1e-12)); return q/np.outer(d,d)
def nys(ids):
 C=G[:,ids]; W=G[np.ix_(ids,ids)]; return normgram(C@np.linalg.pinv(W+1e-5*np.eye(len(ids)))@C.T)
def blend(z,T,a=.8): return emb((1-a)*(z@z.T)+a*T)
def fps_ids(m):
 # deterministic farthest-point covering, first is point farthest from global mean
 sims=X@X.T; first=int(np.argmin(sims.mean(0))); ids=[first]; mind=1-sims[first]
 for _ in range(1,m):
  j=int(np.argmax(mind)); ids.append(j); mind=np.minimum(mind,1-sims[j])
 return np.array(ids)
def perturb_stability():
 mats=[]
 for s in range(6):
  q=np.random.default_rng(600+s).normal(size=X.shape)*.08
  xp=norm(X+q); mats.append(xp@xp.T)
 return np.var(mats,axis=0)

def metrics(arr):
 gs=[z@z.T for z in arr]; iu=np.triu_indices(n,1); er=[]; rho=[]; ov=[]
 for i in range(len(gs)):
  a=gs[i].copy(); np.fill_diagonal(a,-np.inf); ai=np.argpartition(a,-10,axis=1)[:,-10:]
  for j in range(i+1,len(gs)):
   b=gs[j]; er.append(np.linalg.norm(gs[i]-b,'fro')/np.linalg.norm(G,'fro'))
   rho.append(spearmanr(gs[i][iu],b[iu]).statistic)
   q=b.copy(); np.fill_diagonal(q,-np.inf); bi=np.argpartition(q,-10,axis=1)[:,-10:]
   ov.append(np.mean([len(set(ai[r])&set(bi[r]))/10 for r in range(n)]))
 ref=np.mean([np.linalg.norm(g-G,'fro')/np.linalg.norm(G,'fro') for g in gs])
 cls=np.mean([np.mean(labels[np.argpartition((z@z.T)-np.eye(n)*2,-10,axis=1)[:,-10:]]==labels[:,None]) for z in arr])
 return (float(np.mean(er)),float(np.mean(rho)),float(np.mean(ov)),float(ref),float(cls))

m=8
ids_fixed=np.linspace(0,n-1,m,dtype=int)
ids_random=np.random.default_rng(212).choice(n,m,replace=False)
ids_fps=fps_ids(m)
var=perturb_stability()
ids_stable=np.argsort(var.mean(0))[:m]
ids_uncertain=np.argsort(var.mean(0))[-m:]
T_fixed=nys(ids_fixed); T_random=nys(ids_random); T_fps=nys(ids_fps); T_stable=nys(ids_stable); T_uncertain=nys(ids_uncertain)
# v01-10 landmark family
methods={}
methods['L1_fixed_uniform_landmarks']=lambda z:blend(z,T_fixed)
methods['L2_seeded_random_landmarks']=lambda z:blend(z,T_random)
methods['L3_farthest_coverage_landmarks']=lambda z:blend(z,T_fps)
# perturbation-stable landmarks: take low-variance anchors and target kernel
methods['L4_perturbation_stable_landmarks']=lambda z:blend(z,T_stable)
# uncertain landmarks stress test, expected possibly worse
methods['L5_perturbation_uncertain_landmarks']=lambda z:blend(z,T_uncertain)
# multiscale landmark kernels average
ids8=fps_ids(8); ids16=fps_ids(16); ids32=fps_ids(32)
T_multi=normgram((nys(ids8)+nys(ids16)+nys(ids32))/3)
methods['L6_multiscale_landmark_tether']=lambda z:blend(z,T_multi)
# per-row uncertainty adaptive blend from raw neighbor entropy to common stable landmark geometry
T_adapt=T_stable

def adaptive(z):
 s=z@z.T; np.fill_diagonal(s,-np.inf); top=np.partition(s,-12,axis=1)[:,-12:]
 p=np.exp((top-top.max(1,keepdims=True))/.15); p/=p.sum(1,keepdims=True)
 h=-(p*np.log(np.maximum(p,1e-12))).sum(1)/np.log(12); a=np.clip(.9*h,0,.9)[:,None]
 target=emb(T_adapt); return norm((1-a)*z+a*target)
methods['L7_uncertainty_adaptive_landmarks']=adaptive
# reliability-weighted pair tether from relation variance under tiny reference perturbations
relvar=var; relw=1/(1+relvar/.01); relw/=relw.max()
def reliability(z):
 out=z@z.T+.8*relw*(G-z@z.T); np.fill_diagonal(out,1); return emb(out)
methods['L8_pair_reliability_weighted_tether']=reliability
# leave-one-anchor-block-out ensemble (6 subkernels)
pool=fps_ids(12); blocks=np.array_split(pool,3); T_loo=normgram(np.mean([nys(np.setdiff1d(pool,b)) for b in blocks],axis=0))
methods['L9_leave_block_out_anchor_ensemble']=lambda z:blend(z,T_loo)
# capped trust: blend toward target but cap per-row angular movement to 0.2 rad

def capped(z):
 t=emb(T_fps); mix=norm(.2*z+.8*t); cos=np.sum(z*mix,axis=1).clip(-1,1); ang=np.arccos(cos); f=np.minimum(1,.2/np.maximum(ang,1e-9))[:,None]
 return norm((1-f)*z+f*mix)
methods['L10_capped_anchor_trust_region']=capped
# Five non-landmark candidates
# N1 local top-k rank-skeleton target
s=G.copy(); np.fill_diagonal(s,-np.inf); ii=np.argpartition(s,-10,axis=1)[:,-10:]; A=np.zeros_like(G)
for i in range(n): A[i,ii[i]]=np.maximum(G[i,ii[i]],0)
A=np.maximum(A,A.T); Q=A@A.T; T_local=normgram(Q)
methods['N1_local_rank_skeleton']=lambda z:blend(z,T_local)
# N2 shared PCA coordinates with residual
C=X-X.mean(0); _,_,vt=np.linalg.svd(C,full_matrices=False); Zp=norm(X@vt[:dout].T)
methods['N2_shared_PCA_residual']=lambda z:norm(.4*z+.6*Zp)
# N3 conventional full Gram tether control
methods['N3_full_Gram_reference_tether']=lambda z:blend(z,G,.5)
# N4 average perturbed reference geometries (robust target)
Gs=[]
for s0 in range(8):
 xp=norm(X+np.random.default_rng(900+s0).normal(size=X.shape)*.08); Gs.append(xp@xp.T)
T_rob=normgram(np.mean(Gs,axis=0))
methods['N4_perturbation_ensemble_reference']=lambda z:blend(z,T_rob)
# N5 coordinate gauge fixing by Procrustes; should not alter Gram stability

def proc(z):
 u,_,vt2=np.linalg.svd(z.T@Zp,full_matrices=False); return z@(u@vt2)
methods['N5_Procrustes_coordinate_gauge']=proc

print('ID | PIPerr | GramRho | NNoverlap10 | RefErr | classNNprecision')
base=metrics(raw); print('BASE independent |',*base,sep=' | ')
for name,fn in methods.items():
 arr=[fn(z) for z in raw]; print(name,'|',' | '.join(f'{x:.4f}' for x in metrics(arr)))
# Existing 8-run consensus control; not a single-run algorithm.
cons=emb(np.mean([z@z.T for z in raw],axis=0)); print('OLD all-run Gram consensus |',' | '.join(f'{x:.4f}' for x in (0,1,1,np.linalg.norm(cons@cons.T-G,'fro')/np.linalg.norm(G,'fro'),metrics([cons]*2)[-1])))
