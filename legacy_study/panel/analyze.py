"""Offline panel analysis. Each row represents a change request, never a developer or a repair."""
from pathlib import Path
import pandas as pd,numpy as np
D=Path(__file__).resolve().parent
src=D/'data'
out=D/'results'
out.mkdir(exist_ok=True)
def write(stem,rows):
    pd.DataFrame(rows).to_csv(out/(stem+'.csv'),index=False,float_format='%.10g',lineterminator='\n')
flow=pd.read_csv(src/'flow.csv')
d=pd.read_csv(src/'items.csv').merge(flow[['pid','platform']],on='pid',validate='m:1').sort_values('row')
s=pd.read_csv(src/'scores.csv').sort_values(['yr','prior_votes'],ascending=[True,False])
assert not s.duplicated(['yr','prior_votes']).any()
assert (s.n>=s.m).all() and s.m.ge(0).all()
assert d.row.is_unique and d.year.between(2015,2023).all()
assert len(flow)==40 and flow.hits.sum()==pd.read_csv(src/'manifest.csv').n.sum()
assert d.groupby('pid').size().reindex(flow.pid,fill_value=0).tolist()==flow.eligible.tolist()
assert d.loc[d.days.notna(),'merged'].eq(1).all()
assert d.loc[d.days.notna()&d.days.ne(30),'within30'].eq(d.loc[d.days.notna()&d.days.ne(30),'days']<=30).all()
assert d.loc[d.merged==0,'within30'].eq(0).all()
f=pd.read_csv(src/'paths.csv')
assert f.row.is_unique and set(f.row)<=set(d[d.merged==1].row)
d['paths']=d.row.isin(f.row)
d['source_path']=d.row.isin(f.loc[f.other_source_paths.gt(0),'row'])
d['both_paths']=d.row.isin(f.loc[f.other_source_paths.gt(0)&f.test_paths.gt(0),'row'])
write('flow_summary',flow.drop(columns='answers').groupby('platform').sum(numeric_only=True).reset_index())
budgets=[1000,10000,100000]
rules=['Full','Posted']
by=[];sensitivity=[];projects=[];omits=[];ranks=[]
def outcomes(x):
    return dict(n=len(x),projects=x.pid.nunique(),answers=x.answer.nunique(),posted=int(x.posted.sum()),
        merged=int(x.merged.sum()),merge_projects=x[x.merged==1].pid.nunique(),closed=int(x.closed.sum()),
        timed_merges=x.days.count(),median_days=x.days.median() if x.days.count() else None,
        known_30=x.within30.count(),within30=int(x.within30.sum()),positive_time=int(x.time_field.eq('positive').sum()))
for label,w in d.groupby('platform'):
    for grp,x in [('all',w),('maintenance',w[w.maintenance==1]),('title',w[w.title==1]),('posted',w[w.posted==1]),('gap',w[w.posted==0])]:
        by.append(dict(platform=label,subset=grp,**outcomes(x)))
for rule,col in zip(rules,['n','m']):
    s['better']=s.groupby('yr')[col].cumsum()-s[col]
    x=d.merge(s[['yr','prior_votes',col,'better']],left_on=['year','prior_votes'],right_on=['yr','prior_votes'],how='left',validate='m:1')
    assert x.better.notna().all()
    ok=(x.posted==1)|(rule=='Full')
    assert x.loc[ok,col].gt(0).all()
    x['best']=(x.better+1).where(ok)
    x['worst']=(x.better+x[col]).where(ok)
    x['rule']=rule
    x=x[x.merged==1].copy()
    for k in budgets:x[f'p{k}']=((k-x.better)/x[col].where(x.best.notna())).clip(0,1).fillna(0)
    ranks.append(x[['row','pid','rule','best','worst']+[f'p{k}' for k in budgets]])
    def cov(g,k):
        p=g[f'p{k}']
        return dict(n=len(g),projects=g.pid.nunique(),excluded=g.best.isna().sum(),
            missed_score=g.best.gt(k).sum(),min_best=g.best.min(),guaranteed=g.worst.le(k).sum(),
            possible=g.best.le(k).sum(),expected=p.sum(),share=p.mean() if len(g) else None)
    for platform,a in x.groupby('platform'):
        a=a.sort_values('row')
        for k in budgets:
            p=f'p{k}'
            for key,sub in [('all',a),('first_by_answer',a.drop_duplicates('answer')),
                    ('early_update',a[a.early_update==1]),('maintenance',a[a.maintenance==1]),
                    ('title',a[a.title==1]),('maint_with_paths',a[(a.maintenance==1)&a.paths]),
                    ('maint_with_source',a[(a.maintenance==1)&a.source_path]),
                    ('maint_with_test_source',a[(a.maintenance==1)&a.both_paths])]:
                macro=sub.groupby('pid')[p].mean()
                sensitivity.append(dict(platform=platform,rule=rule,k=k,subset=key,
                    **cov(sub,k),macro=macro.mean() if len(macro) else None,positive_projects=(macro>0).sum()))
            for pid in flow[flow.platform==platform].pid:
                projects.append(dict(platform=platform,pid=pid,rule=rule,k=k,**cov(a[a.pid==pid],k)))
                if (a.pid==pid).any():omits.append(dict(platform=platform,excluded_project=pid,rule=rule,k=k,**cov(a[a.pid!=pid],k)))
write('outcomes',by)
write('sensitivity',sensitivity)
write('project_table',projects)
write('omit_one',omits)
write('ranks',pd.concat(ranks))
print(pd.DataFrame(by).to_string(index=False))
u=pd.DataFrame(sensitivity)
print(u[u.subset=='all'].to_string(index=False))
print(u[(u.k==10000)&(u.rule=='Full')][['platform','subset','n','projects','min_best','expected']].to_string(index=False))
print(pd.DataFrame(omits).groupby(['platform','rule','k']).share.agg(['min','max']))
