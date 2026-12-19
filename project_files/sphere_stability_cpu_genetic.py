"""Unified CPU proxy screen + five genetic generations. NOT neural encoder training.
Reuses the frozen 144-point/8-mock-run challenge from landmark_15_method_screen.py
so all historical fixed-matrix methods and GA candidates are paired on one challenge.
"""
import runpy, json, hashlib
import numpy as np
from scipy.stats import spearmanr

# Run and capture the historical 15-method same-challenge benchmark definitions.
D=runpy.run_path('/home/user/landmark_15_method_screen.py')
X,G,raw,methods,emb,normgram,labels = (D[k] for k in ['X','G','raw','methods','emb','normgram','labels'])
N=len(X); iu=np.triu_indices(N,1)

def mean_effective_rank(arr):
 vals=[]
 for z in arr:
  s=np.linalg.svd(z-z.mean(axis=0,keepdims=True),compute_uv=False)**2
  p=s/max(float(s.sum()),1e-12);p=p[p>1e-15]
  vals.append(float(np.exp(-np.sum(p*np.log(p)))))
 return float(np.mean(vals))

def metrics(arr):
 gs=[z@z.T for z in arr]; errs=[]; rhos=[]; ovs=[]
 for i in range(len(gs)):
  ai=gs[i].copy(); np.fill_diagonal(ai,-np.inf); ia=np.argpartition(ai,-10,axis=1)[:,-10:]
  for j in range(i+1,len(gs)):
   b=gs[j]; errs.append(np.linalg.norm(gs[i]-b,'fro')/np.linalg.norm(G,'fro'))
   rhos.append(spearmanr(gs[i][iu],b[iu]).statistic)
   bj=b.copy();np.fill_diagonal(bj,-np.inf);ib=np.argpartition(bj,-10,axis=1)[:,-10:]
   ovs.append(np.mean([len(set(ia[r])&set(ib[r]))/10 for r in range(N)]))
 fidelity=float(np.mean([np.linalg.norm(q-G,'fro')/np.linalg.norm(G,'fro') for q in gs]))
 cls=float(np.mean([np.mean(labels[np.argpartition((z@z.T)-np.eye(N)*2,-10,axis=1)[:,-10:]]==labels[:,None]) for z in arr]))
 return {'pip':float(np.mean(errs)),'rho':float(np.mean(rhos)),'jaccard10':float(np.mean(ovs)),'fidelity':fidelity,'class_nn':cls,'effective_rank':mean_effective_rank(arr)}

rawm=metrics(raw)
# Metric logic unit tests: known exact/rotation invariance, collapse warning, and noise dose.
ident_metrics=metrics([raw[0],raw[0].copy()])
rngq=np.random.default_rng(333);Q,_=np.linalg.qr(rngq.normal(size=(raw[0].shape[1],raw[0].shape[1])))
rot=raw[0]@Q
rotation_test={'gram_max_abs_diff':float(np.max(np.abs(raw[0]@raw[0].T-rot@rot.T))),
               'pip':metrics([raw[0],rot])['pip'],'rho':metrics([raw[0],rot])['rho'],
               'jaccard10':metrics([raw[0],rot])['jaccard10']}
# Pathological collapsed representation: near-identical document rows, replicated across runs.
cbase=np.ones((N,raw[0].shape[1]))/np.sqrt(raw[0].shape[1]); collapse=[]
for _ in range(8):
 z=cbase+1e-5*(X@np.ones((X.shape[1],raw[0].shape[1])));z=z/np.maximum(np.linalg.norm(z,axis=1,keepdims=True),1e-12);collapse.append(z)
collapse_metrics=metrics(collapse)
noise_dose=[]; refw=np.random.default_rng(444).normal(size=(X.shape[1],raw[0].shape[1]))/np.sqrt(X.shape[1]); clean=X@refw;clean=clean/np.maximum(np.linalg.norm(clean,axis=1,keepdims=True),1e-12)
for sig in [0,.02,.05,.1,.2,.4]:
 arr=[]
 for seed in range(8):
  rr=np.random.default_rng(1000+seed); z=clean+sig*rr.normal(size=clean.shape);z=z/np.maximum(np.linalg.norm(z,axis=1,keepdims=True),1e-12);arr.append(z)
 noise_dose.append({'sigma':sig,'metrics':metrics(arr)})
metric_tests={'identical_copy':ident_metrics,'orthogonal_rotation_control':rotation_test,
              'collapse_control':collapse_metrics,'noise_dose_response':noise_dose}
# Same-seed replay control for one raw synthetic run (same X, RNG seed, computation).
# Recreate one baseline draw with the same explicit seed.
def replay_raw_exact(seed=100):
 r=np.random.default_rng(seed); W=r.normal(size=(X.shape[1],raw[0].shape[1]))/np.sqrt(X.shape[1]); Y=X@W+0.10*r.normal(size=(len(X),raw[0].shape[1])); return Y/np.maximum(np.linalg.norm(Y,axis=1,keepdims=True),1e-12)
raw_replay=replay_raw_exact(); raw_replay_exact=bool(np.array_equal(raw[0],raw_replay)); raw_replay_maxdiff=float(np.max(np.abs(raw[0]-raw_replay)))
raw_replay_hash=hashlib.sha256(raw_replay.tobytes()).hexdigest()
# Recompute every historical method in a fresh invocation, retaining per-method outputs.
method_out={name:[fn(z) for z in raw] for name,fn in methods.items()}
historical={name:metrics(arr) for name,arr in method_out.items()}
# Screen ordering uses all-metric eligibility: >=5% PIP gain, rho/Jaccard not down >.01,
# fidelity no worse by >.05 absolute, class NN no worse by >.03 (toy-only thresholds).
def eligible(m):
 return (m['pip']<=.95*rawm['pip'] and m['rho']>=rawm['rho']-.01 and
         m['jaccard10']>=rawm['jaccard10']-.01 and m['fidelity']<=rawm['fidelity']+.05 and
         m['class_nn']>=rawm['class_nn']-.03)
def utility(m):
 # Only used after eligibility; geometry stabilization weighted with quality constraints.
 return 0.45*(rawm['pip']-m['pip'])/max(rawm['pip'],1e-12)+0.2*(m['rho']-rawm['rho'])+0.2*(m['jaccard10']-rawm['jaccard10'])-0.1*(m['fidelity']-rawm['fidelity'])+0.05*(m['class_nn']-rawm['class_nn'])
ranked=sorted(historical,key=lambda n:(not eligible(historical[n]),-utility(historical[n]),historical[n]['pip']))
print('\n=== Fresh fixed-challenge raw baseline ===')
print(json.dumps(rawm,sort_keys=True))
print('\n=== All 15 historical method families, same fixed challenge ===')
for rank,name in enumerate(ranked,1): print(rank,name,'eligible='+str(eligible(historical[name])),json.dumps(historical[name],sort_keys=True))
short5=ranked[:5]
print('\n=== Provisional top-five seed methods (screen only) ===')
for rank,name in enumerate(short5,1):print(rank,name)

# Genetic representation: method family + amount of the family transform retained in a
# Gram-space blend with the raw run.  This makes no-op fallback explicit (alpha=0) and
# prevents safety-only rank inflation. All candidates use the same raw seeds/data.
def candidate(cfg):
 fams=cfg['families']; a=float(cfg['alpha']); outs=[]
 for i,z in enumerate(raw):
  g0=z@z.T
  targets=[method_out[f][i]@method_out[f][i].T for f in fams]
  g1=np.mean(targets,axis=0)
  outs.append(emb(normgram((1-a)*g0+a*g1)))
 return outs

def evaluate(cfg):
 m=metrics(candidate(cfg));return {'config':cfg,'metrics':m,'eligible':eligible(m),'utility':utility(m),'delta_pip_vs_raw':(m['pip']-rawm['pip'])/rawm['pip']}
# Diverse 10-config start: top-five seed methods at two restrained strengths.
init=[]
for fam in short5: init.append({'families':[fam],'alpha':0.55})
for fam in short5: init.append({'families':[fam],'alpha':0.85})
# Deduplicate; all ten are distinct by construction.
pop=init
archive=[]; survivor_log=[]
# Mutations rotate families through ranked methods and tune blend strength; preserve five elites.
for gen in range(1,6):
 evaluated=[evaluate(c) for c in pop]
 evaluated.sort(key=lambda r:(not r['eligible'],-r['utility'],r['metrics']['pip']))
 survivors=[r['config'] for r in evaluated[:5]]
 archive.append({'generation':gen,'tested':evaluated,'survivors':survivors})
 print(f'\n=== GEN {gen}: tested 10; retained 5 ===')
 for i,r in enumerate(evaluated,1):print(i,r['config'],'eligible='+str(r['eligible']),'u=%.6f'%r['utility'],json.dumps(r['metrics'],sort_keys=True))
 survivor_log.append(survivors)
 if gen==5:break
 children=[]
 # Five offspring are formed only by recombining/mutating genes of retained parents.
 # No eliminated family is reintroduced from the historical registry.
 for i,p in enumerate(survivors):
  q=survivors[(i+1)%len(survivors)]
  fams=list(dict.fromkeys(p['families']+q['families']))[:2]
  alpha=float(np.clip((p['alpha']+q['alpha'])/2 + (0.05 if (gen+i)%2 else -0.05),0.2,1.0))
  child={'families':fams,'alpha':round(alpha,2)}
  if child in survivors or child in children:
   child={'families':p['families'][:],'alpha':round(float(np.clip(p['alpha']+0.05,0.2,1)),2)}
  children.append(child)
 pop=survivors+children

# Exact replay checks for each full initialization method and each G5 survivor config.
def replay_check(cfg):
 a=candidate(cfg); b=candidate(cfg)
 maxv=max(float(np.max(np.abs(x-y))) for x,y in zip(a,b))
 maxg=max(float(np.max(np.abs(x@x.T-y@y.T))) for x,y in zip(a,b))
 h=hashlib.sha256(b''.join(x.astype(np.float64).tobytes() for x in a)).hexdigest()
 return {'config':cfg,'exact_array_match':bool(all(np.array_equal(x,y) for x,y in zip(a,b))),
         'max_abs_vector_diff':maxv,'max_abs_gram_diff':maxg,'output_sha256':h}
init_replay=[replay_check({'families':[fam],'alpha':0.85}) for fam in short5]
final_replay=[replay_check(c) for c in archive[-1]['survivors']]
# Independent-seed holdout is deliberately not mixed with this tiny screen; final report
# is a development proxy, and a separate fixed challenge is required before real encoder work.
result={'scope':'CPU synthetic post-processing proxy only; not neural encoder stability evidence',
 'challenge':{'source':'landmark_15_method_screen.py','n':N,'input_dim':X.shape[1],'embedding_dim':raw[0].shape[1],'mock_runs':len(raw),'labels_groups':int(len(np.unique(labels))),'fixed_data_rng_seed':31,'mock_run_seeds':[100+i for i in range(len(raw))]},
 'baseline_raw':rawm,'metric_logic_controls':metric_tests,'raw_same_seed_replay':{'exact_array_match':raw_replay_exact,'max_abs_diff':raw_replay_maxdiff,'sha256_seed100':raw_replay_hash},'historical_methods':historical,'historical_screen_ranked':ranked,'provisional_top5':short5,
 'genetic_search':archive,'init_population_exact_replay':init_replay,'gen5_survivors_exact_replay':final_replay,'fitness_guardrails':{'relative_pip_gain_min':0.05,'rho_drop_max':0.01,'jaccard_drop_max':0.01,'fidelity_worsening_max':0.05,'class_nn_drop_max':0.03},
 'warning':'The target geometry is known synthetic input geometry; all figures are exploratory and optimistic. No real encoder or retraining was run.'}
with open('/home/user/sphere_stability_cpu_genetic_results.json','w') as f:json.dump(result,f,indent=2)
print('\nSaved /home/user/sphere_stability_cpu_genetic_results.json')
