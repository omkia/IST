"""Aggregate follow-up, using the original frame and a shared bootstrap draw."""
from pathlib import Path
import pandas as pd,numpy as np,os
os.chdir(Path(__file__).resolve().parents[2])
d=Path('legacy_study/evidence/results')
x=pd.read_csv(d/'source_counts.csv')
assert x.n.sum()==180 and x.query("assessment!='earlier'").n.sum()==84
old=pd.read_csv('legacy_study/audit/results/joint_counts.csv')
assert x.groupby(['stratum','synthesis']).n.sum().equals(old.groupby(['stratum','synthesis'])['size'].sum())
rng=np.random.default_rng(2026122811)
g=['shared','unrestricted_only','restricted_only']
w=pd.read_csv('legacy_study/results/audit_frame.csv').set_index('stratum').loc[g,'frame'].values
groups=[]
for s in g:
 a=x[x.stratum==s]
 assert a.n.sum()==60
 flags=np.repeat(np.array([a.synthesis!='indeterminate',a.synthesis=='incorrect',a.synthesis.isin(['incorrect','limited']),a.assessment=='C']).T,a.n.to_numpy(),axis=0)
 counts=np.vstack([flags.sum(0),flags[rng.integers(60,size=(20000,60))].sum(axis=1)])
 groups.append(counts*w[len(groups)]/60)
out=[]
for k,tag in enumerate(['incorrect','broad','broad_plus_caveat'],start=1):
 estimates=[]
 for j in [1,2]:
  z=groups[0]+groups[j]
  estimates.append(100*(z[:,k] if k<3 else z[:,2]+z[:,3])/z[:,0])
 p,q=estimates
 out.append([tag,p[0],q[0],p[0]-q[0],*np.quantile((p-q)[1:],[.025,.975])])
y=pd.DataFrame(out,columns='endpoint unrestricted restricted difference low high'.split())
assert np.allclose(y.difference.values[:2],[1.648491127,1.968000388])
print(y.round(3).to_string(index=False))
y.to_csv(d/'sensitivity.csv',index=False,float_format='%.10g',lineterminator='\n')
