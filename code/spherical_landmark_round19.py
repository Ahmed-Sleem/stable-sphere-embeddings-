"""Round 19: final paired evaluation against user's explicit baselines.
Pure kernel pivoting replaces the heuristic FPS×pivot score; all results synthetic.
"""
import csv,numpy as np
from spherical_landmark_round10 import make,scores,N,NTR
from spherical_landmark_round14 import cv_count,fps_order,pivot_order,nys,gate_power
from scipy.stats import bootstrap

def run(seed,shape,drift):
 x,G,y,V=make(seed,shape,drift);tr=np.arange(NTR);te=np.arange(NTR,N);cal=V[:4];hold=V[4:];S=np.mean([z@z.T for z in cal],axis=0);m=cv_count(cal,tr,S,pivot_order);ids={'pivot':pivot_order(S,tr,m),'fps':fps_order(S,tr,m),'central':tr[np.argsort(-S[np.ix_(tr,tr)].mean(0))[:m]],'random':np.random.default_rng(seed+4444).choice(tr,m,False)};ref=G[np.ix_(te,te)]
 result={'raw':scores([z[te]@z[te].T for z in hold],ref,y[te])}
 for name,inds in ids.items():result[name+'_landmark']=scores([nys(z,te,inds,1) for z in hold],ref,y[te])
 p=gate_power(cal,tr,ids['pivot'],threshold=.95,rho_floor=.98);cand=[nys(z,te,ids['pivot'],p) for z in hold] if p is not None else [z[te]@z[te].T for z in hold]
 result['guarded_pivot']=scores(cand,ref,y[te]);return m,p,result
if __name__=='__main__':
 rows=[]
 for shape in ('mixture','vMF','lowrank','uniform'):
  for drift in ('mild','strong','anisotropic','outlier'):
   R=[run(50000+i,shape,drift) for i in range(30)];ms=[r[0] for r in R];ps=[r[1] for r in R];print('\n',shape,drift,'n=30 m_avg',round(float(np.mean(ms)),1),'p_counts',{p:ps.count(p) for p in set(ps)})
   for method in ('raw','random_landmark','central_landmark','fps_landmark','pivot_landmark','guarded_pivot'):
    A=np.stack([r[2][method] for r in R]);print(method,np.round(A.mean(0),4).tolist(),np.round(A.std(0,ddof=1),4).tolist())
    for i,r in enumerate(R):rows.append((shape,drift,i,r[0],str(r[1]),method,*r[2][method]))
   # paired bootstrap deltas on PIP,rho,Jaccard against raw
   rng=np.random.default_rng(123)
   for method in ('random_landmark','central_landmark','fps_landmark','pivot_landmark','guarded_pivot'):
    delta=np.stack([r[2][method][:3]-r[2]['raw'][:3] for r in R]);boot=np.stack([delta[rng.integers(0,len(delta),len(delta))].mean(0) for _ in range(3000)]);lo,hi=np.quantile(boot,[.025,.975],axis=0);print('paired_delta',method,'mean',np.round(delta.mean(0),4).tolist(),'95CI',np.round(lo,4).tolist(),np.round(hi,4).tolist())
 with open('/home/user/spherical_round19_perseed.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow(['shape','drift','seed_index','selected_m','selected_p','method','PIP','Gram_rho','Jaccard10','fidelity','class_NN']);w.writerows(rows)
