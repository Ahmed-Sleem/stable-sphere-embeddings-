"""Round 15: paired baseline/selector comparison; separate kernel FPS vs geometric FPS.
Fixed m=24 isolates selector effect; p=1 and p=.9 isolate spectral adjustment.
"""
import csv, numpy as np
from spherical_landmark_round10 import make,scores,N,D,K,NTR
from spherical_landmark_round14 import fps_order,pivot_order,joint_order
M=24

def run(seed,shape,drift):
 x,G,y,V=make(seed,shape,drift);tr=np.arange(NTR);te=np.arange(NTR,N);cal=V[:4];hold=V[4:];S=np.mean([z@z.T for z in cal],axis=0);ref=G[np.ix_(te,te)]
 rng=np.random.default_rng(seed+9876)
 ids={'fps':fps_order(S,tr,M),'pivot':pivot_order(S,tr,M),'hybrid':joint_order(S,tr,M),'central':tr[np.argsort(-S[np.ix_(tr,tr)].mean(0))[:M]],'random':rng.choice(tr,M,False)}
 outs={'raw':[z[te]@z[te].T for z in hold]}
 for name,sel in ids.items():outs[name+'_nys_p1']=[__import__('spherical_landmark_round10').nys_power(z,te,sel,1.0) for z in hold]
 outs['hybrid_nys_p09']=[__import__('spherical_landmark_round10').nys_power(z,te,ids['hybrid'],.9) for z in hold]
 return {k:scores(v,ref,y[te]) for k,v in outs.items()}
if __name__=='__main__':
 rows=[]
 for shape in ('mixture','vMF','lowrank'):
  for drift in ('mild','strong','anisotropic'):
   R=[run(20000+i,shape,drift) for i in range(25)]
   names=list(R[0])
   for i,r in enumerate(R):
    for method,vals in r.items():rows.append((shape,drift,i,method,*vals))
   print('\n',shape,drift,'n=25')
   for method in names:
    A=np.stack([r[method] for r in R]);print(method,np.round(A.mean(0),4).tolist())
   # Paired bootstrap CIs for hybrid vs raw on principal geometry metrics.
   rng=np.random.default_rng(77)
   for method in ('hybrid_nys_p1','hybrid_nys_p09','pivot_nys_p1','fps_nys_p1','random_nys_p1','central_nys_p1'):
    X=np.stack([r[method]-r['raw'] for r in R]);boots=[]
    for _ in range(2000):boots.append(X[rng.integers(0,len(X),len(X))].mean(0))
    lo,hi=np.quantile(boots,[.025,.975],axis=0);print('paired_delta',method,'mean',np.round(X.mean(0),4).tolist(),'95CI',np.round(lo,4).tolist(),np.round(hi,4).tolist())
 with open('/home/user/spherical_round15_perseed.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow(['shape','drift','seed_index','method','PIP','Gram_rho','Jaccard10','fidelity','class_NN']);w.writerows(rows)
