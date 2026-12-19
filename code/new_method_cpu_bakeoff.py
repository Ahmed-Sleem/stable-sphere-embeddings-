"""CPU geometry-proxy bakeoff for candidate cross-run embedding stabilizers.
Not encoder training; every method is applied to synthetic run outputs.
"""
import numpy as np
from scipy.linalg import eigh
from scipy.stats import spearmanr

rng=np.random.default_rng(31)
n,din,dout,K=144,20,12,4
labels=np.repeat(np.arange(K),n//K)
centers=rng.normal(size=(K,din)); centers/=np.linalg.norm(centers,axis=1,keepdims=True)
X=centers[labels]*1.1+0.75*rng.normal(size=(n,din)); X/=np.linalg.norm(X,axis=1,keepdims=True)
Gref=X@X.T

def norm(Z): return Z/np.maximum(np.linalg.norm(Z,axis=1,keepdims=True),1e-12)
def psd_embedding(G,dim=dout):
    G=(G+G.T)/2
    vals,vecs=eigh(G,subset_by_index=(max(0,len(G)-dim),len(G)-1))
    vals=np.maximum(vals,0)
    return norm(vecs*np.sqrt(vals)[None,:])
def clean_gram(G):
    Z=psd_embedding(G)
    return Z@Z.T

def rawrun(seed):
    rr=np.random.default_rng(100+seed); W=rr.normal(size=(din,dout))/np.sqrt(din)
    return norm(X@W+0.10*rr.normal(size=(n,dout)))
raw=[rawrun(i) for i in range(8)]

def metrics(embs):
    grams=[z@z.T for z in embs]; iu=np.triu_indices(n,1); errs=[]; cor=[]; overlaps=[]
    for i in range(len(grams)):
      s=grams[i].copy(); np.fill_diagonal(s,-np.inf); nn_i=np.argpartition(s,-10,axis=1)[:,-10:]
      for j in range(i+1,len(grams)):
        a,b=grams[i],grams[j]
        errs.append(np.linalg.norm(a-b,'fro')/np.linalg.norm(Gref,'fro'))
        cor.append(spearmanr(a[iu],b[iu]).statistic)
        t=b.copy(); np.fill_diagonal(t,-np.inf); nn_j=np.argpartition(t,-10,axis=1)[:,-10:]
        overlaps.append(np.mean([len(set(nn_i[r])&set(nn_j[r]))/10 for r in range(n)]))
    return {'pair_PIP_error':float(np.mean(errs)), 'pair_Gram_spearman':float(np.mean(cor)),
            'neighbor_overlap10':float(np.mean(overlaps)),
            'reference_error':float(np.mean([np.linalg.norm(g-Gref,'fro')/np.linalg.norm(Gref,'fro') for g in grams])),
            'same_class_neighbor_precision':float(np.mean([np.mean(labels[np.argpartition((z@z.T)-np.eye(n)*2,-10,axis=1)[:,-10:]]==labels[:,None]) for z in embs]))}

# Existing comparator: fixed-strength whole-Gram reference tether.
def fixed_ref(z,a=.5): return psd_embedding((1-a)*(z@z.T)+a*Gref)
# Candidate 1: confidence-weighted reference relation tether. Trust reference edges
# more when the reference similarity is strong; weak/ambiguous relations remain model-led.
def confidence_tether(z,a=.75):
    g=z@z.T; conf=np.clip((np.abs(Gref)-0.05)/0.55,0,1)**1.5
    out=g+a*conf*(Gref-g); np.fill_diagonal(out,1)
    return psd_embedding(out)
# Candidate 2: sparse anchor-star tether: only a fixed set of 24 anchor relations
# supplies the shared target geometry, hence O(n*m_anchor) target storage.
def anchor_star(z,a=.75,m=24):
    ids=np.linspace(0,n-1,m,dtype=int); A=Gref[:,ids]
    ga=A@A.T; d=np.sqrt(np.maximum(np.diag(ga),1e-12)); ga=ga/np.outer(d,d)
    g=z@z.T
    return psd_embedding((1-a)*g+a*ga)
# Candidate 3: local rank-skeleton tether. Use only top-10 reference neighbors
# per point, weighted by positive cosine, then PSD-project and blend.
def local_skeleton(z,a=.75,k=10):
    S=Gref.copy(); np.fill_diagonal(S,-np.inf); ix=np.argpartition(S,-k,axis=1)[:,-k:]
    A=np.zeros_like(Gref)
    for i in range(n): A[i,ix[i]]=np.maximum(Gref[i,ix[i]],0)
    A=np.maximum(A,A.T); d=np.sqrt(np.maximum(np.diag(A@A.T),1e-12));
    # normalize rows of graph features to make a valid PSD kernel
    q=A@A.T; dq=np.sqrt(np.maximum(np.diag(q),1e-12)); q=q/np.outer(dq,dq)
    return psd_embedding((1-a)*(z@z.T)+a*q)
# Candidate 4: shared-subspace residual tether. Project each run partly into a
# common data-derived PCA subspace; retain residual run-specific signal.
def shared_subspace(z,beta=.60):
    C=X-X.mean(0,keepdims=True); _,_,vt=np.linalg.svd(C,full_matrices=False)
    shared=norm(X@vt[:dout].T)
    return norm((1-beta)*z+beta*shared)
# Candidate 5: pairwise-reliability controller; estimate each relation's uncertainty
# across an auxiliary set of reference perturbations, then impose stronger tether only
# on relations stable under small input noise. This tests uncertainty gating, not learning.
def reliability_gate(z,a=.85):
    # perturb reference vectors to estimate pair reliability (fixed perturbation bank)
    gs=[]
    for seed in range(4):
        eps=np.random.default_rng(700+seed).normal(size=X.shape)*0.08
        xp=norm(X+eps); gs.append(xp@xp.T)
    var=np.var(gs,axis=0); w=1/(1+var/0.01); w=(w-w.min())/(w.max()-w.min()+1e-12)
    g=z@z.T; out=g+a*w*(Gref-g); np.fill_diagonal(out,1)
    return psd_embedding(out)
# New candidate: uncertainty-adaptive anchor trust. Per-document tether weight is
# larger when its current neighbor distribution is diffuse; confident rows move less.
def adaptive_anchor_trust(z,lam=.80,k=12):
    C=X-X.mean(0,keepdims=True); _,_,vt=np.linalg.svd(C,full_matrices=False)
    ref=norm(X@vt[:dout].T)
    s=z@z.T; np.fill_diagonal(s,-np.inf); top=np.partition(s,-k,axis=1)[:,-k:]
    p=np.exp((top-top.max(axis=1,keepdims=True))/.15); p/=p.sum(axis=1,keepdims=True)
    h=-(p*np.log(np.maximum(p,1e-12))).sum(axis=1)/np.log(k)
    beta=np.clip(lam*h,0,0.9)[:,None]
    return norm((1-beta)*z+beta*ref)

methods={
 'ordinary_independent_runs':raw,
 'old_fixed_full_gram_tether': [fixed_ref(z,.50) for z in raw],
 'new_confidence_weighted_relation_tether':[confidence_tether(z) for z in raw],
 'new_sparse_anchor_star_tether':[anchor_star(z) for z in raw],
 'new_local_rank_skeleton_tether':[local_skeleton(z) for z in raw],
 'new_shared_subspace_residual_tether':[shared_subspace(z) for z in raw],
 'new_input_perturbation_reliability_gate':[reliability_gate(z) for z in raw],
 'new_uncertainty_adaptive_anchor_trust':[adaptive_anchor_trust(z) for z in raw],
 'old_mean_gram_consensus':[psd_embedding(np.mean([q@q.T for q in raw],axis=0)) for _ in raw],
}
print(f'SYNTHETIC n={n} d_in={din} d_out={dout} classes={K} independent_runs=8')
print('G_ref class_neighbor_precision=',float(np.mean([np.mean(labels[np.argpartition((Gref)-np.eye(n)*2,-10,axis=1)[:,-10:]]==labels[:,None]) for _ in [0]])))
for name,arr in methods.items(): print(name,metrics(arr))
