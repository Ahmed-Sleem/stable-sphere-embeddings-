"""Round 6: data-adaptive spectral-power choice, selected only on calibration runs.
50 independent spherical datasets x four drift conditions; held-out runs evaluate the selected p.
"""
import numpy as np
from scipy.stats import spearmanr
from spherical_landmark_round5 import gen,grammetrics,spectral_power
GRID=(.3,.4,.5,.6,.7,.8,1.0)
def pick_p(cal,overlap_floor=.90):
 # For each candidate, calculate calibration-run stability and fidelity to each raw view.
 # Select least PIP among those retaining >=90% of the original top-10 neighbor sets.
 scores=[]
 for p in GRID:
  transformed=[spectral_power(z,p) for z in cal]; raw=[z@z.T for z in cal]
  # neighbor-retention computed per run, not against labels or hidden clean geometry.
  retained=[]
  for a,b in zip(transformed,raw):
   aa=a.copy();bb=b.copy();np.fill_diagonal(aa,-np.inf);np.fill_diagonal(bb,-np.inf)
   ia=np.argpartition(aa,-10,axis=1)[:,-10:];ib=np.argpartition(bb,-10,axis=1)[:,-10:]
   retained.append(np.mean([len(set(ia[i])&set(ib[i]))/10 for i in range(len(a))]))
  # Calculate candidate pairwise disagreement directly on calibration runs.
  den=np.mean([np.linalg.norm(a,'fro') for a in transformed]); dif=[]
  for i,a in enumerate(transformed):
   for b in transformed[i+1:]:dif.append(np.linalg.norm(a-b,'fro')/max(den,1e-12))
  score=(float(np.mean(dif)),float(np.mean(retained)),p)
  if score[1]>=overlap_floor:scores.append(score)
 if not scores:return 1.0,[]
 return min(scores,key=lambda t:t[0])[2],scores

def stability(grams):
 vals=[]
 for i,a in enumerate(grams):
  for b in grams[i+1:]: vals.append(np.linalg.norm(a-b,'fro')/np.mean([np.linalg.norm(x,'fro') for x in grams]))
 return float(np.mean(vals))
def test(seed,regime):
 x,G,y,v=gen(seed,regime);cal=v[:5];held=v[5:]
 p,scores=pick_p(cal)
 meth={'raw':[z@z.T for z in held], 'fixed05':[spectral_power(z,.5) for z in held], 'adaptive':[spectral_power(z,p) for z in held]}
 return p,{k:grammetrics(gs,G,y) for k,gs in meth.items()},scores
if __name__=='__main__':
 for regime in ('rotation','mild','strong','anisotropic','outlier'):
  res=[test(1400+i,regime) for i in range(50)];ps=[r[0] for r in res]
  print('\n',regime,'n=50','selected_p_counts',{p:ps.count(p) for p in GRID},'mean_p',round(float(np.mean(ps)),3))
  for name in ('raw','fixed05','adaptive'):
   arr=np.stack([r[1][name] for r in res]);print(name,'mean',np.round(arr.mean(0),4).tolist(),'sd',np.round(arr.std(0,ddof=1),4).tolist())
