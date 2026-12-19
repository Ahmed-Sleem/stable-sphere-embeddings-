"""Round 17: noise-floor stopping ablation against one-SE CV stopping."""
import numpy as np
from spherical_landmark_round16 import unit,pivot_order,nys,N,D,NTR,GRID

def make8(seed,q,noise):
 r=np.random.default_rng(seed);B,_=np.linalg.qr(r.normal(size=(D,q)));T=r.normal(size=(N,q));x=unit(T@B.T+noise*r.normal(size=(N,D)));V=[]
 for j in range(8):
  g=np.random.default_rng(seed*100+j);Q,_=np.linalg.qr(g.normal(size=(D,D)));sc=np.exp(g.normal(0,.05,D));V.append(unit((x@Q)*sc+.015*g.normal(size=x.shape)))
 return x,V
def choose(V,tr,S):
 loss={m:[] for m in GRID};floors=[]
 for fold in range(4):
  val=tr[fold::4];fit=np.setdiff1d(tr,val);order=pivot_order(S,fit,max(GRID));Ks=np.stack([z[val]@z[val].T for z in V[:4]]);target=Ks.mean(0);floor=np.sqrt(np.mean(np.var(Ks,axis=0,ddof=1)))/max(np.linalg.norm(target)/np.sqrt(target.size),1e-12);floors.append(floor)
  for m in GRID:
   pred=np.mean([nys(z,val,order[:m]) for z in V[:4]],axis=0);loss[m].append(np.linalg.norm(pred-target,'fro')/np.linalg.norm(target,'fro'))
 means={m:np.mean(v) for m,v in loss.items()};best=min(GRID,key=lambda m:means[m]);se=np.std(loss[best],ddof=1)/2
 one_se=next(m for m in GRID if means[m]<=means[best]+se)
 target_floor=float(np.mean(floors));noise_stop=next((m for m in GRID if means[m]<=target_floor),GRID[-1])
 return one_se,noise_stop,means,target_floor

def metrics(outs,G):
 p=np.mean([np.linalg.norm(a-b,'fro')/np.linalg.norm(G,'fro') for i,a in enumerate(outs) for b in outs[i+1:]])
 fid=np.mean([np.linalg.norm(a-G,'fro')/np.linalg.norm(G,'fro') for a in outs])
 return p,fid
if __name__=='__main__':
 for q in (4,8,16,32):
  for noise in (.01,.10):
   vals=[]
   for i in range(20):
    x,V=make8(35000+i,q,noise);tr=np.arange(NTR);te=np.arange(NTR,N);cal=V[:4];hold=V[4:];S=np.mean([z@z.T for z in cal],axis=0);m1,m2,loss,floor=choose(cal,tr,S);ord=pivot_order(S,tr,max(GRID));G=x@x.T;Gte=G[np.ix_(te,te)];raw=[z[te]@z[te].T for z in hold];a=[nys(z,te,ord[:m1]) for z in hold];b=[nys(z,te,ord[:m2]) for z in hold];vals.append((m1,m2,metrics(raw,Gte),metrics(a,Gte),metrics(b,Gte),floor))
   A=np.asarray(vals,dtype=object);m1s=np.array([z[0] for z in vals]);m2s=np.array([z[1] for z in vals]);print('\nq',q,'noise',noise,'oneSE',np.unique(m1s,return_counts=True),'noiseFloor',np.unique(m2s,return_counts=True))
   for j,name in ((2,'raw'),(3,'oneSE'),(4,'noiseStop')):
    z=np.array([v[j] for v in vals],float);print(name,'pairPIP,fidelity',np.round(z.mean(0),4).tolist())
