"""Check the frozen field observations and reported claims without the private cache or network."""
from pathlib import Path
import pandas as pd
import numpy as np
root=Path(__file__).resolve().parent
def read(n,folder='data'):return pd.read_csv(root/folder/(n+'.csv'))
def result(n):return read(n,'results')
flow=read('flow')
panel=pd.read_csv(root/'panel.csv')
panel.loc[panel.project=='facebook/react-native','project']='react/react-native'
assert (flow[list(panel.columns)]==panel).all().all() and flow.pid.is_unique
assert not flow.project.eq('gitlab-org/gitlab').any()
assert flow[flow.platform=='GitLab'].host.nunique()==6
assert (flow.hits==0).sum()==9 and (flow.merged==0).sum()==20
assert (read('manifest').groupby('pid').n.sum()==flow.set_index('pid').hits).all()
assert flow.groupby('platform')[['hits','literal','explicit','valid','unique','eligible','merged','dated']].sum().values.tolist()==[[570,570,163,163,158,96,37,37],[42,42,9,9,9,7,6,6]]
assert flow[['hit_absent','hit_zero','hit_positive']].sum().tolist()==[570,42,0]
assert read('crosscheck')[['main_count','check_count','discrepant']].sum().tolist()==[242,242,0]
t=read('issue_time')
assert t.status.eq('ok').all() and t[t.row==0].pid.nunique()==20
assert t.groupby(t.row>0)[['issues','absent','zero','positive']].sum().values.tolist()==[[251,0,251,0],[1,0,1,0]]
d=read('items').merge(flow[['pid','project','platform']],on='pid')
b=d[d.merged==1].copy()
assert set(t[t.row>0].row)==set(b[b.platform=='GitLab'].row)
assert b.answer.nunique()==43 and set(read('context').row)==set(b.row)
b=b.merge(read('context'),on='row',validate='1:1')
assert b.groupby('platform').attribution.sum().tolist()==[10,1]
v=read('paths')
assert len(v)==13 and v.row.is_unique
m=b[b.maintenance==1]
assert len(m)==12 and set(m.row)-set(v.row)==set(b[b.pid=='P22'].row)
q=m.merge(v,on='row')
assert len(q)==10 and q.other_source_paths.gt(0).sum()==8 and (q.test_paths.gt(0)&q.other_source_paths.gt(0)).sum()==1
w=result('outcomes')
assert w[w.subset=='all'][['n','projects','merged','merge_projects','within30','positive_time']].values.tolist()==[[96,18,37,15,27,0],[7,6,6,5,6,0]]
assert w[w.subset=='all'].median_days.round(2).tolist()==[2.11,1.24]
assert w[w.subset=='maintenance'][['n','merged']].values.tolist()==[[19,9],[3,3]]
p=result('paired')
assert np.allclose(p[p.subset=='all'][['full','posted']].round(2).to_numpy(),[[0,3],[9.69,7],[19.29,14],[0,0],[0,1],[3,2]])
r=result('ranks').merge(b,on=['row','pid'])
hits=r[(r.p1000==1)&(r.rule=='Posted')]
assert set(hits.project)=={'numpy/numpy','matplotlib/matplotlib','kubernetes/kubernetes'}
assert not hits.attribution.sum() and not hits.maintenance.sum()
assert len(r[(r.rule=='Full')&(r.p10000==1)&(r.posted==0)])==4
assert r[(r.rule=='Full')&(r.p10000>0)&(r.p10000<1)].p10000.round(3).tolist()==[.694]
assert p[(p.k==10000)&(p.subset=='early_update')][['n','full','posted']].round(2).values.tolist()==[[24,5.69,4],[4,0,0]]
assert p[(p.k==10000)&(p.subset=='attribution')][['n','full','posted']].values.tolist()==[[10,4,1],[1,0,1]]
assert p[(p.k==10000)&(p.subset=='maintenance')][['n','full','posted']].values.tolist()==[[9,3,1],[3,0,1]]
o=result('paired_omissions')
g=o[o.platform=='GitHub']
assert g[g.k==1000].delta_pp.min()>0 and g[g.k==10000].delta_pp.max()<0
assert g[g.omission=='pid'].groupby('k').delta_pp.agg(['min','max']).round(2).values[:2].tolist()==[[5.71,9.68],[-10.26,-2.17]]
print("Panel counts, omissions, worklog availability, linked citations and file-path checks agree.")
