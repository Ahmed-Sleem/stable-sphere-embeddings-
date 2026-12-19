"""Small synthetic geometry screen; proxy mechanisms, not encoder training."""
import numpy as np
from scipy.linalg import eigh, orthogonal_procrustes
from scipy.stats import spearmanr

RNG = np.random.default_rng(31)
n, d_in, d_out, n_classes = 144, 20, 12, 4
labels = np.repeat(np.arange(n_classes), n // n_classes)
centers = RNG.normal(size=(n_classes, d_in))
centers /= np.linalg.norm(centers, axis=1, keepdims=True)
X = centers[labels] * 1.1 + 0.75 * RNG.normal(size=(n, d_in))
X /= np.linalg.norm(X, axis=1, keepdims=True)
G_ref = X @ X.T

def norm_rows(z): return z / np.maximum(np.linalg.norm(z, axis=1, keepdims=True), 1e-12)
def centered_gram(z):
    z=z-z.mean(0,keepdims=True); return z@z.T
def embed_from_gram(g, dim=d_out):
    g=(g+g.T)/2
    vals, vecs=eigh(g, subset_by_index=(max(0,n-dim),n-1))
    vals=np.maximum(vals,0)
    z=vecs*np.sqrt(vals)[None,:]
    return norm_rows(z)
def geom_error(g): return np.linalg.norm(g-G_ref,'fro')/np.linalg.norm(G_ref,'fro')
def cls_neighbor_precision(g,k=8):
    s=g.copy(); np.fill_diagonal(s,-np.inf)
    ix=np.argpartition(s,-k,axis=1)[:,-k:]
    return float(np.mean(labels[ix]==labels[:,None]))
def metrics(embs):
    gs=[z@z.T for z in embs]
    errs=[]; cors=[]
    iu=np.triu_indices(n,1); ref=G_ref[iu]
    for a in range(len(gs)):
        for b in range(a+1,len(gs)):
            errs.append(np.linalg.norm(gs[a]-gs[b],'fro')/np.linalg.norm(G_ref,'fro'))
            cors.append(spearmanr(gs[a][iu],gs[b][iu]).statistic)
    return {'pair_gram_err_mean':float(np.mean(errs)), 'pair_gram_err_max':float(np.max(errs)),
            'pair_geom_spearman_mean':float(np.mean(cors)),
            'ref_gram_err_mean':float(np.mean([geom_error(g) for g in gs])),
            'class_neighbor_precision_mean':float(np.mean([cls_neighbor_precision(g) for g in gs]))}

# Independent run outputs: seed changes init and noisy finite-training endpoint.
raw=[]
for seed in range(8):
    rng=np.random.default_rng(100+seed)
    # Distinct learned linear map per run; small run-specific optimization/measurement noise.
    W=rng.normal(size=(d_in,d_out)); W/=np.sqrt(d_in)
    z=norm_rows(X@W + 0.10*rng.normal(size=(n,d_out)))
    raw.append(z)

# Same fixed seed, same deterministic path is an exact replay control.
rng=np.random.default_rng(123)
W=rng.normal(size=(d_in,d_out))/np.sqrt(d_in)
fixed=norm_rows(X@W + 0.10*np.random.default_rng(999).normal(size=(n,d_out)))
replay_a=norm_rows(X@W + 0.10*np.random.default_rng(999).normal(size=(n,d_out)))

# Candidate 1: shared reference geometry blend (proxy for adding Gram loss during training).
# The target is the known input geometry here; real study must choose a legitimate train-only reference.
blend=[]
for z in raw:
    g=z@z.T
    for alpha in (0.25,0.50,0.75):
        blend.append((alpha,embed_from_gram((1-alpha)*g+alpha*G_ref)))

# Candidate 2: consensus mean Gram among independent runs; each run's output is replaced by shared consensus.
G_cons=np.mean([z@z.T for z in raw],axis=0)
cons=embed_from_gram(G_cons)

# Candidate 3: shared-coordinate-anchor alignment (Procrustes) to fixed-seed run.
# For row-matched points, it changes coordinates but not each run's Gram geometry.
proc=[]
for z in raw:
    q,_=orthogonal_procrustes(z,fixed)
    proc.append(z@q)

# Candidate 4: shared deterministic initialization; same seed locks repeat, but no cross-seed benefit.
shared=[]
for seed in range(8):
    rng=np.random.default_rng(123)
    W0=rng.normal(size=(d_in,d_out))/np.sqrt(d_in)
    eps=np.random.default_rng(seed+800).normal(size=(n,d_out))*0.10
    shared.append(norm_rows(X@W0+eps))

print('SYNTHETIC SCREEN: n=144,din=20,dout=12,4 clusters,8 independent runs')
print('same_seed_exact_replay=',bool(np.array_equal(replay_a,fixed)))
for name, arr in [('ordinary_independent_runs',raw),('fixed_seed_shared_init_noise_varies',shared),('posthoc_procrustes_alignment',proc)]:
    print(name,metrics(arr))
for alpha in (0.25,0.50,0.75):
    arr=[z for a,z in blend if a==alpha]
    print(f'reference_gram_blend_proxy_alpha_{alpha}',metrics(arr))
print('multi_run_mean_gram_consensus_single_shared_output',
      {'within_ensemble_pair_error':0.0,'reference_gram_err':geom_error(cons@cons.T),
       'class_neighbor_precision':cls_neighbor_precision(cons@cons.T),
       'cost_note':'requires all independent runs before output; not single-fit'} )

# Coordinate-only variation control: same globe under eight orthogonal rotations.
rotated=[]
for seed in range(8):
    q,_=np.linalg.qr(np.random.default_rng(seed+400).normal(size=(d_out,d_out)))
    rotated.append(raw[0]@q)
print('coordinate_rotation_only_control',metrics(rotated),
      'raw_coordinate_rmse_mean=',float(np.mean([np.sqrt(np.mean((rotated[0]-z)**2)) for z in rotated[1:]])))
