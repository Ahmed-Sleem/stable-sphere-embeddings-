"""Round 10: broader shape and drift generalization for the current candidate.
Disjoint document calibration/test; 20 seeds per geometry x drift. Synthetic only.
"""
import numpy as np
from scipy.stats import spearmanr
N,D,K,NTR=144,32,6,96

def unit(x):return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-12)
def make(seed,shape,drift):
 r=np.random.default_rng(seed); y=np.repeat(np.arange(K),N//K)
 if shape=='mixture':
  C=unit(r.normal(size=(K,D))); x=unit(1.0*C[y]+.65*r.normal(size=(N,D)))
 elif shape=='vMF':
  C=unit(r.normal(size=(K,D))); x=unit(1.8*C[y]+.48*r.normal(size=(N,D)))
 elif shape=='lowrank':
  q=8; B=r.normal(size=(q,D)); latent=r.normal(size=(N,q));x=unit(latent@B+.18*r.normal(size=(N,D)))
  # Labels from latent angular sectors, for a weak utility guardrail.
  angle=np.arctan2(latent[:,1],latent[:,0]); y=np.floor((angle+np.pi)/(2*np.pi/K)).astype(int)%K
 elif shape=='uniform':
  x=unit(r.normal(size=(N,D))); y=np.repeat(np.arange(K),N//K)
 G=x@x.T; views=[]
 for j in range(8):
  qrg=np.random.default_rng(seed*100+j);Q,_=np.linalg.qr(qrg.normal(size=(D,D)))
  if drift=='mild':s=np.exp(qrg.normal(0,.07,D));noise=.02
  elif drift=='strong':s=np.exp(qrg.normal(0,.18,D));noise=.05
  elif drift=='anisotropic':s=np.exp(np.linspace(-.25,.25,D));noise=.02
  elif drift=='outlier':s=np.exp(qrg.normal(0,.07,D));noise=.03
  else:s=np.ones(D);noise=0
  z=(x@Q)*s+noise*qrg.normal(size=x.shape)
  if drift=='outlier' and j%2==0:
   ids=qrg.choice(N,N//8,False);z[ids]+=qrg.normal(0,.6,(len(ids),D))
  views.append(unit(z))
 return x,G,y,views

def fps(S,candidates,m):
 D2=np.maximum(0,2-2*np.clip(S[np.ix_(candidates,candidates)],-1,1));ids=[int(np.argmin(D2.mean(0)))];near=D2[ids[0]].copy()
 while len(ids)<min(m,len(candidates)):
  j=int(np.argmax(near));ids.append(j);near=np.minimum(near,D2[j])
 return candidates[np.array(ids)]
def nys_power(Z,evalrows,ids,p=.8,reg=1e-4):
 C=Z[evalrows]@Z[ids].T;W=Z[ids]@Z[ids].T;w,U=np.linalg.eigh((W+W.T)/2);floor=reg*max(float(np.trace(W))/len(ids),1e-9)
 B=C@(U*(1/np.sqrt(np.maximum(w,floor))))@U.T;u,s,_=np.linalg.svd(B,full_matrices=False);A=(u*(s**(2*p)))@u.T;d=np.sqrt(np.maximum(np.diag(A),1e-10));return A/d[:,None]/d[None,:]
def scores(grams,G,y):
 n=len(y);iu=np.triu_indices(n,1);ps=[];rs=[];js=[]
 for i,A in enumerate(grams):
  A=(A+A.T)/2;aa=A.copy();np.fill_diagonal(aa,-np.inf);ia=np.argpartition(aa,-10,axis=1)[:,-10:]
  for B in grams[i+1:]:
   ps.append(np.linalg.norm(A-B,'fro')/np.linalg.norm(G,'fro'));rs.append(float(spearmanr(A[iu],B[iu]).statistic));bb=B.copy();np.fill_diagonal(bb,-np.inf);ib=np.argpartition(bb,-10,axis=1)[:,-10:];js.append(np.mean([len(set(ia[z])&set(ib[z]))/10 for z in range(n)]))
 fid=np.mean([np.linalg.norm(A-G,'fro')/np.linalg.norm(G,'fro') for A in grams]);cl=[]
 for A in grams:
  a=A.copy();np.fill_diagonal(a,-np.inf);ix=np.argpartition(a,-10,axis=1)[:,-10:];cl.append(np.mean(y[ix]==y[:,None]))
 return np.array([np.mean(ps),np.mean(rs),np.mean(js),fid,np.mean(cl)])
def run(seed,shape,drift):
 x,G,y,V=make(seed,shape,drift);tr=np.arange(NTR);te=np.arange(NTR,N);cal=V[:4];hold=V[4:];S=np.mean([z@z.T for z in cal],axis=0);ids=fps(S,tr,40);Gc=G[np.ix_(te,te)];out={'raw':[z[te]@z[te].T for z in hold]}
 for p in (.65,.8,.95):out[f'nys_p{p}']=[nys_power(z,te,ids,p) for z in hold]
 return {k:scores(v,Gc,y[te]) for k,v in out.items()}
if __name__=='__main__':
 for shape in ('mixture','vMF','lowrank','uniform'):
  for drift in ('rotation','mild','strong','anisotropic','outlier'):
   result=[run(6000+i,shape,drift) for i in range(20)];print('\n',shape,drift,'n=20')
   for name in ('raw','nys_p0.65','nys_p0.8','nys_p0.95'):
    a=np.stack([z[name] for z in result]);print(name,'mean',np.round(a.mean(0),4).tolist(),'sd',np.round(a.std(0,ddof=1),4).tolist())
