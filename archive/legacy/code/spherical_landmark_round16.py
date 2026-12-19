"""Round 16: test cross-validated stopping against known latent ranks and noise."""
import numpy as np
GRID=(4,8,12,16,24,32,40,48,64);N,D,NTR=180,64,120

def unit(a):return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-12)
def make(seed,q,noise):
 r=np.random.default_rng(seed);B,_=np.linalg.qr(r.normal(size=(D,q)));T=r.normal(size=(N,q));x=unit(T@B.T+noise*r.normal(size=(N,D)));views=[]
 for j in range(6):
  rg=np.random.default_rng(seed*100+j);Q,_=np.linalg.qr(rg.normal(size=(D,D)));sc=np.exp(rg.normal(0,.05,D));views.append(unit((x@Q)*sc+.015*rg.normal(size=x.shape)))
 return x,views
def pivot_order(S,c,m):
 A=(S[np.ix_(c,c)]+S[np.ix_(c,c)].T)/2;d=np.maximum(np.diag(A).copy(),0);L=np.zeros((len(c),m));idx=[]
 for t in range(m):
  p=int(np.argmax(d));idx.append(p);v=(A[:,p]-L[:,:t]@L[p,:t])/np.sqrt(max(d[p],1e-12));L[:,t]=v;d=np.maximum(d-v*v,0);d[idx]=-np.inf
 return c[np.array(idx)]
def nys(Z,rows,ids):
 C=Z[rows]@Z[ids].T;W=Z[ids]@Z[ids].T;w,U=np.linalg.eigh((W+W.T)/2);f=1e-4*max(float(np.trace(W))/len(ids),1e-9);A=C@(U*(1/np.maximum(w,f)))@U.T@C.T;d=np.sqrt(np.maximum(np.diag(A),1e-10));return A/d[:,None]/d[None,:]
def cv_count(V,tr,S):
 loss={m:[] for m in GRID}
 for fold in range(4):
  val=tr[fold::4];fit=np.setdiff1d(tr,val);order=pivot_order(S,fit,max(GRID));target=np.mean([z[val]@z[val].T for z in V],axis=0)
  for m in GRID:
   vals=[np.linalg.norm(nys(z,val,order[:m])-target,'fro')/np.linalg.norm(target,'fro') for z in V];loss[m].append(float(np.mean(vals)))
 mu={m:np.mean(v) for m,v in loss.items()};best=min(GRID,key=lambda m:mu[m]);se=np.std(loss[best],ddof=1)/np.sqrt(len(loss[best]));choice=next(m for m in GRID if mu[m]<=mu[best]+se)
 return choice,mu
if __name__=='__main__':
 for q in (4,8,16,32,48):
  for noise in (.01,.10):
   choices=[]
   for i in range(20):
    x,V=make(30000+i,q,noise);tr=np.arange(NTR);S=np.mean([z@z.T for z in V],axis=0);m,_=cv_count(V[:4],tr,S);choices.append(m)
   print('latent_rank',q,'noise',noise,'selected_counts',{m:choices.count(m) for m in GRID},'mean',round(float(np.mean(choices)),2))
