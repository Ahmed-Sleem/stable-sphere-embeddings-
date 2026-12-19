"""Round 18: fixed-seed deterministic replay check on the synthetic proxy only."""
import hashlib,json,numpy as np
from spherical_landmark_round10 import make,NTR,N
from spherical_landmark_round14 import joint_order,fps_order,pivot_order,nys

def digest(a):return hashlib.sha256(np.ascontiguousarray(a).view(np.uint8)).hexdigest()
def nys_embed(Z,eval_rows,ids,p=.9):
 C=Z[eval_rows]@Z[ids].T;W=Z[ids]@Z[ids].T;w,U=np.linalg.eigh((W+W.T)/2);floor=1e-4*max(float(np.trace(W))/len(ids),1e-9);B=C@(U*(1/np.sqrt(np.maximum(w,floor))))@U.T;u,s,_=np.linalg.svd(B,full_matrices=False);E=u*(s**p);return E/np.maximum(np.linalg.norm(E,axis=1,keepdims=True),1e-12)
def run(data_seed=4242,method_seed=17):
 x,G,y,V=make(data_seed,'mixture','mild');tr=np.arange(NTR);te=np.arange(NTR,N);S=np.mean([z@z.T for z in V[:4]],axis=0);m=32
 out={'raw':V[4][te], 'pivot-nystrom':nys_embed(V[4],te,pivot_order(S,tr,m),.9), 'merged-nystrom':nys_embed(V[4],te,joint_order(S,tr,m),.9)}
 rg=np.random.default_rng(method_seed);ids=rg.choice(tr,24,False);out['random-landmark']=nys_embed(V[4],te,ids,.9)
 return {k:{'sha256':digest(v),'shape':v.shape,'finite':bool(np.isfinite(v).all()),'row_norm_mean':float(np.mean(np.linalg.norm(v,axis=1)))} for k,v in out.items()}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
