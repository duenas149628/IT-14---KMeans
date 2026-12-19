import json, numpy as np,pandas as pd
import app
from sklearn.metrics import silhouette_score
from associations import compare
from sklearn import config_context
from threadpoolctl import threadpool_limits
data=app.load_dataset(app.dataset)
row=app.detail(2)
model=row['results']
points=np.asarray(app.dashboard_rows(row))
np.testing.assert_allclose(points[:,:6],data)
z=((data-data.mean())/data.std(ddof=0)).to_numpy()
v=np.linalg.eigvalsh(np.cov(z.T))[::-1]
np.testing.assert_allclose(v/v.sum(),[a['share'] for a in model['variance']],atol=1e-9)
print('Original measurements, variance and groups verified',flush=True)
run=app.LearnerClusters(data)
with config_context(working_memory=128),threadpool_limits(limits=1):
 for e in model['evaluation']:
  m=run.models[e['view'],e['k']]
  score=silhouette_score(z,m.labels_)
  np.testing.assert_allclose([score,m.inertia_],[e['silhouette'],e['inertia']],rtol=1e-7)
  print(e['view'],e['k'],round(score,6),flush=True)
flags=app.encode(data,app.fit_ranges(data))
result=compare(flags)
for rule in model['rules']:
 a=flags[rule['antecedents'].split(' & ')].all(axis=1)
 b=flags[rule['consequents']]
 conf=b[a].mean()
 np.testing.assert_allclose([(a&b).mean(),conf,conf/b.mean()],[rule[k] for k in ['support','confidence','lift']],atol=1e-8)
assert len(model['rules'])==len(result['Apriori'][1])
print('Checked rules',len(model['rules']))
