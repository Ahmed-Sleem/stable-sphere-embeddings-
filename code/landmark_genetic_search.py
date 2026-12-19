"""Five-generation elitist search for landmark methods; synthetic CPU proxies only.
Protocol: see landmark_genetic_workflow.md. Output records all populations and heldout checks.
"""
import json, hashlib, time, csv
from pathlib import Path
import numpy as np
import spherical_landmark_round10 as sim
import spherical_landmark_round14 as r14

SHAPES=('mixture','vMF','lowrank','uniform')
DRIFTS=('mild','strong','anisotropic','outlier')
SEARCH_REPS=8
HOLD_REPS=20
MGRID=(8,12,16,20,24,28,32,36,40)

def cfg(sel,count,power): return {'selector':sel,'count':count,'power':power}
def key(g): return (g['selector'],g['count'],g['power'])
def label(g): return f"{g['selector']}-{g['count']}-{g['power']}"
def orderer(selector):
 return {'fps':r14.fps_order,'pivot':r14.pivot_order,'hybrid':r14.joint_order}[selector]
def count_cvnoise(cal,tr,S,order_fn):
 losses={m:[] for m in MGRID}; floors=[]
 for fold in range(3):
  val=tr[fold::3];fit=np.setdiff1d(tr,val);order=order_fn(S,fit,max(MGRID));Ks=np.stack([z[val]@z[val].T for z in cal]);target=Ks.mean(0)
  floors.append(float(np.sqrt(np.mean(np.var(Ks,axis=0,ddof=1)))/max(np.linalg.norm(target)/np.sqrt(target.size),1e-12)))
  for m in MGRID:
   e=[np.linalg.norm(r14.nys(z,val,order[:m],1.0)-target,'fro')/np.linalg.norm(target,'fro') for z in cal];losses[m].append(float(np.mean(e)))
 target_floor=float(np.mean(floors));return next((m for m in MGRID if np.mean(losses[m])<=target_floor),MGRID[-1])

def select_m(g,cal,tr,S):
 if g['count'].startswith('fixed'):return int(g['count'][5:])
 fn=orderer(g['selector'])
 if g['count']=='cv1se':return r14.cv_count(cal,tr,S,fn)
 if g['count']=='cvnoise':return count_cvnoise(cal,tr,S,fn)
 raise ValueError(g['count'])

def candidate_grams(g,cal,hold,tr,te,S,seed):
 m=select_m(g,cal,tr,S);ids=orderer(g['selector'])(S,tr,m)
 mode=g['power'];
 if mode=='gLoose':p=r14.gate_power(cal,tr,ids,threshold=.95,rho_floor=.98)
 elif mode=='gStrict':p=r14.gate_power(cal,tr,ids,threshold=.98,rho_floor=.995)
 else:p=float(mode)
 raw=[z[te]@z[te].T for z in hold]
 if p is None:return raw,m,None
 return [r14.nys(z,te,ids,p) for z in hold],m,p

def make_records(holdout=False):
 records=[]; base=99000 if holdout else 90000; reps=HOLD_REPS if holdout else SEARCH_REPS
 for si,shape in enumerate(SHAPES):
  for di,drift in enumerate(DRIFTS):
   for q in range(reps):
    seed=base+si*10000+di*1000+q
    x,G,y,V=sim.make(seed,shape,drift);tr=np.arange(96);te=np.arange(96,144);cal=V[:4];hold=V[4:]
    S=np.mean([z@z.T for z in cal],axis=0)
    raw=[z[te]@z[te].T for z in hold]
    mbase=32;rg=np.random.default_rng(seed+44001);rand=rg.choice(tr,mbase,replace=False);cent=tr[np.argsort(-S[np.ix_(tr,tr)].mean(0))[:mbase]]
    baselines={'RAW':sim.scores(raw,hold,)} if False else {'RAW':sim.scores(raw,G[np.ix_(te,te)],y[te]),
      'RANDOM32':sim.scores([r14.nys(z,te,rand,1.0) for z in hold],G[np.ix_(te,te)],y[te]),
      'CENTRAL32':sim.scores([r14.nys(z,te,cent,1.0) for z in hold],G[np.ix_(te,te)],y[te])}
    records.append({'seed':seed,'shape':shape,'drift':drift,'x':x,'G':G,'y':y,'cal':cal,'hold':hold,'tr':tr,'te':te,'S':S,'base':baselines})
 return records

def eval_genome(g,records):
 vals=[];mvals=[];pvals=[]
 for a in records:
  gs,m,p=candidate_grams(g,a['cal'],a['hold'],a['tr'],a['te'],a['S'],a['seed']);mvals.append(m);pvals.append(p)
  vals.append(sim.scores(gs,a['G'][np.ix_(a['te'],a['te'])],a['y'][a['te']]))
 return np.asarray(vals),np.asarray(mvals),pvals

def summarize(vals,records):
 # Cell means preserve equal weighting across morphology/drift, not number of points.
 cells={}
 for i,r in enumerate(records):cells.setdefault((r['shape'],r['drift']),[]).append(vals[i])
 return {k:np.mean(v,axis=0) for k,v in cells.items()}

def rank_cfg(g,vals,records,base_cache):
 cand=summarize(vals,records);raw=summarize(base_cache['RAW'],records)
 safe=[];pipg=[];rhog=[];jg=[];fidg=[];classg=[]
 for cell,a in cand.items():
  b=raw[cell]; d=a-b;is_class=cell[0]!='uniform'
  ok=(d[1]>=-.003 and d[2]>=-.010 and d[3]<=.010 and (not is_class or d[4]>=-.010))
  safe.append(ok)
  if ok:pipg.append((b[0]-a[0])/max(b[0],1e-6));rhog.append(d[1]);jg.append(d[2]);fidg.append(d[3]);classg.append(d[4])
 safe_frac=float(np.mean(safe)); gain=float(np.median(pipg)) if pipg else -1.0
 # Lexicographic: safe coverage first, then stability improvement, then rho/Jaccard, then lower cost via count.
 score=(safe_frac,gain,float(np.median(rhog)) if rhog else -1,float(np.median(jg)) if jg else -1,-float(np.mean(vals[:,0])))
 return {'config':g,'score':score,'safe_cells':int(sum(safe)),'total_cells':len(safe),'mean_metrics':vals.mean(0).tolist(),'mean_selected_m':float(np.mean([0]))}

def baseline_cache(records):
 out={k:[] for k in ('RAW','RANDOM32','CENTRAL32')}
 for r in records:
  for k in out:out[k].append(r['base'][k])
 return {k:np.stack(v) for k,v in out.items()}

def mutate(parent,op):
 g=dict(parent)
 if op==0:
  g['selector']={'hybrid':'pivot','fps':'pivot','pivot':'fps'}[g['selector']]
 elif op==1:
  g['count']={'fixed24':'cv1se','fixed32':'cvnoise','fixed40':'cv1se','cv1se':'cvnoise','cvnoise':'cv1se'}[g['count']]
 elif op==2:
  g['power']={'1.0':'0.95','0.95':'0.9','0.9':'gLoose','gLoose':'gStrict','gStrict':'0.95'}[g['power']]
 elif op==3:
  g['power']={'gLoose':'gStrict','gStrict':'gLoose','1.0':'gStrict','0.95':'gLoose','0.9':'gStrict'}[g['power']]
 else:
  g['selector']='pivot';g['count']='cv1se' if g['count']!='cvnoise' else 'cvnoise';g['power']='gStrict'
 return g

def offspring(parents,existing,round_no):
 children=[];notes=[];kinds=[0,1,2,3,4]
 for i,p in enumerate(parents):
  op=(i+round_no-1)%5;child=mutate(p,op);fallback=0
  while key(child) in existing or any(key(child)==key(x) for x in children):
   op=(op+1)%5;child=mutate(p,op);fallback+=1
   if fallback>8:break
  if key(child) not in existing and all(key(child)!=key(x) for x in children):
   children.append(child);notes.append({'parent':label(p),'child':label(child),'mutation_op':op,'round':round_no})
 # Ensure exactly 5, use deterministic recipes if mutation collisions.
 fill=[cfg('pivot','cvnoise','0.95'),cfg('pivot','cv1se','gLoose'),cfg('fps','cv1se','0.95'),cfg('pivot','fixed32','gStrict'),cfg('hybrid','cvnoise','gStrict')]
 for c in fill:
  if len(children)>=5:break
  if key(c) not in existing and all(key(c)!=key(x) for x in children):children.append(c);notes.append({'parent':'top5-mix','child':label(c),'mutation_op':'fallback_mix','round':round_no})
 return children[:5],notes

def bootstrap_delta(vals,base,records,seed=3,B=2000):
 rng=np.random.default_rng(seed);delta=vals-base; # paired records
 means=[]
 # per condition equal weighting; bootstrap rows within each cell
 idxs={k:[i for i,r in enumerate(records) if (r['shape'],r['drift'])==k] for k in set((r['shape'],r['drift']) for r in records)}
 for _ in range(B):
  cellmeans=[]
  for ix in idxs.values():
   s=rng.choice(ix,len(ix),replace=True);cellmeans.append(delta[s].mean(0))
  means.append(np.mean(cellmeans,axis=0))
 return np.mean([np.mean([delta[ix].mean(0) for ix in idxs.values()],axis=0)]),np.quantile(means,.025,axis=0),np.quantile(means,.975,axis=0)

def main():
 t0=time.time();search=make_records(False);bases=baseline_cache(search)
 pop=[cfg('fps','fixed24','1.0'),cfg('pivot','fixed24','1.0'),cfg('hybrid','fixed24','1.0'),cfg('fps','fixed32','0.9'),cfg('pivot','fixed32','0.9'),cfg('hybrid','fixed32','0.9'),cfg('pivot','cv1se','gLoose'),cfg('pivot','cvnoise','gLoose'),cfg('pivot','cv1se','gStrict'),cfg('hybrid','cv1se','gStrict')]
 seen={};generations=[]
 for gen in range(1,6):
  cur=[]
  for g in pop:
   k=key(g)
   if k not in seen:
    vals,ms,ps=eval_genome(g,search);seen[k]={'vals':vals,'m':ms,'p':ps,'g':g}
   rec=rank_cfg(g,seen[k]['vals'],search,bases);rec['mean_selected_m']=float(np.mean(seen[k]['m']));rec['power_counts']={str(p):seen[k]['p'].count(p) for p in set(seen[k]['p'])};cur.append(rec)
  cur.sort(key=lambda z:z['score'],reverse=True);survivors=[r['config'] for r in cur[:5]]
  generations.append({'generation':gen,'tested':[{'config':r['config'],'score':r['score'],'safe_cells':r['safe_cells'],'total_cells':r['total_cells'],'mean_metrics':r['mean_metrics'],'mean_selected_m':r['mean_selected_m'],'power_counts':r['power_counts']} for r in cur],'survivors':survivors})
  print('GEN',gen,'SURVIVORS')
  for r in cur[:5]:print(label(r['config']),'score',np.round(r['score'],5).tolist(),'safe',f"{r['safe_cells']}/{r['total_cells']}",'m',round(r['mean_selected_m'],1),'p',r['power_counts'],'metrics',np.round(r['mean_metrics'],4).tolist())
  if gen<5:
   children,notes=offspring(survivors,{key(g) for g in survivors},gen+1);generations[-1]['offspring_notes']=notes;pop=survivors+children
 # Holdout only after all selection; no parameter reselection on holdout.
 hold=make_records(True);holdbase=baseline_cache(hold);final=[]
 for g in generations[-1]['survivors']:
  vals,ms,ps=eval_genome(g,hold);rank=rank_cfg(g,vals,hold,holdbase);rank['mean_selected_m']=float(ms.mean());rank['p_counts']={str(p):ps.count(p) for p in set(ps)}
  final.append(rank)
 print('HOLDOUT independent_seed_conditions:')
 for r in sorted(final,key=lambda z:z['score'],reverse=True):print(label(r['config']),'score',np.round(r['score'],5).tolist(),'safe',f"{r['safe_cells']}/{r['total_cells']}",'m',round(r['mean_selected_m'],1),'p',r['p_counts'],'metrics',np.round(r['mean_metrics'],4).tolist())
 results={'protocol':'landmark_genetic_workflow.md','search_reps_per_cell':SEARCH_REPS,'holdout_reps_per_cell':HOLD_REPS,'shapes':SHAPES,'drifts':DRIFTS,'generations':generations,'holdout_final':final,'baseline_search_means':{k:{f'{cell[0]}|{cell[1]}':np.asarray(value).tolist() for cell,value in summarize(v,search).items()} for k,v in bases.items()},'elapsed_seconds':time.time()-t0}
 Path('/home/user/landmark_genetic_search_results.json').write_text(json.dumps(results,indent=2,default=lambda o:float(o) if isinstance(o,np.floating) else str(o)))
 print('TOTAL_SECONDS',round(time.time()-t0,1))
if __name__=='__main__':main()
