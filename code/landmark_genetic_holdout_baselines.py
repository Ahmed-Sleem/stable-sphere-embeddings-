import json,numpy as np
import landmark_genetic_search as s
records=s.make_records(True);bc=s.baseline_cache(records)
out={k:{f'{cell[0]}|{cell[1]}':np.asarray(v).tolist() for cell,v in s.summarize(arr,records).items()} for k,arr in bc.items()}
for k,v in out.items():print(k,'overall',np.round(np.mean(list(v.values()),axis=0),5).tolist())
open('/home/user/landmark_genetic_holdout_baselines.json','w').write(json.dumps(out,indent=2))
