"""Additional domains and documented feedback with fixed v2 forecasts. Offline."""
from pathlib import Path
import numpy as np
import pandas as pd
import sys
HERE=Path(__file__).resolve().parent
D=HERE.parent
sys.path.insert(0,str(D))
import study
NEW=pd.read_csv(HERE/'sources.csv').site.tolist()
DEV=study.SITES[:2]
OLD=study.SITES[2:]
GROUPS={'later':DEV,'original':OLD,'new':NEW,'external':OLD+NEW,'without_dba':OLD[:2]+NEW,'combined':DEV+OLD+NEW}
def inputs():
    model=pd.read_csv(D/'results'/'model.csv')
    tr=study.prepare()[1]
    fits,_=study.fit(tr)
    full=[]
    for site in DEV+OLD+NEW:
        root=D if site in DEV+OLD else HERE
        a=pd.read_csv(root/'data'/(site+'.csv'))
        a['row']=np.arange(1,len(a)+1)
        a=a[a.year>=2022].copy()
        a['site']=site
        a['who']=site+'-'+a.owner.astype(str)
        a['constant']=0
        a['recent']=a.recency
        a['cross']=a.posted*6+2*a.recency+a.focal
        a['days7']=np.minimum(a.minutes/1440,7)
        a['days1']=np.minimum(a.minutes/1440,1)
        assert not a.empty
        assert (a.action7==(a.edit7|a.comment7)).all()
        w=pd.read_csv(root/'data'/(site+'_windows.csv')).query('year>=2022')
        assert w.n.sum()==len(a) and w.after.sum()==a.action7.sum()
        for key,(p,t) in study.predict(a,fits,7).items():
            lookup=model[(model.horizon==7)&(model.method==key)].set_index('cell')
            assert np.allclose(p,a[key].map(lookup.pred),atol=1e-9,rtol=0)
            assert np.allclose(t,a[key].map(lookup.days),atol=1e-8,rtol=0)
            a['p_'+key]=p
            a['bs_'+key]=(p-a.action7)**2
            if key=='cross':a['choose']=(.5*p>.02*t).astype(int)
        a['post_diff']=a.bs_cross-a.bs_posted
        a['rec_diff']=a.bs_cross-a.bs_recent
        a['day']=.5*a.action1-.02*a.days1
        a['week']=.5*a.action7-.02*a.days7
        a['select']=a.choose*a.week
        a['net_diff']=a.day-a['select']
        a['simple_diff']=a.bs_recent-a.bs_posted
        a['week_ceiling']=a.action7-a.action1-.02*(a.days7-a.days1)
        full.append(a)
    x=pd.concat(full,ignore_index=True)
    for frame,group in [('temporal',DEV),('transfer',OLD)]:
        z=x[x.site.isin(group)]
        for k in study.METHODS:
            v=pd.read_csv(D/'results'/'forecast.csv')
            b=v.loc[(v.frame==frame)&(v.method==k),'brier'].item()
            assert abs(z['bs_'+k].mean()-b)<1e-9
    return x
def resample(x):
    # Separate clusters by site. Retain each site's original weight in each estimand.
    r=np.random.default_rng(746128)
    z={}
    for site,g in x.groupby('site',sort=True):
        sums=g.groupby('who')[['post_diff','rec_diff','net_diff','simple_diff','week_ceiling']].sum()
        sizes=g.groupby('who').size().to_numpy()
        table=np.column_stack([sizes,sums.to_numpy()])
        chunks=[]
        for _ in range(50):
            idx=r.integers(len(table),size=(100,len(table)))
            v=table[idx].sum(1)
            chunks.append(v[:,1:]/v[:,:1])
        z[site]=np.vstack(chunks)
    return z
def transfer(x):
    scores=[];effects=[];omit=[];sims=resample(x)
    for label,group in [*GROUPS.items(),*((s,[s]) for s in NEW+OLD+DEV)]:
        cases=x[x.site.isin(group)]
        by=cases.groupby('site')
        scores.append(dict(frame=label,n=len(cases),owners=cases.who.nunique(),actions=cases.action7.sum(),one=cases.action1.sum(),
            edits=cases.edit7.sum(),events_rate=cases.action7.mean(),p_cross=cases.p_cross.mean(),
            **{k:cases['bs_'+k].mean() for k in study.METHODS},auc=study.auc(cases.action7.to_numpy(),cases.p_cross.to_numpy()),
            day100=100*cases.day.mean(),select100=100*cases['select'].mean(),week100=100*cases.week.mean(),
            extra_actions=cases.action7.sum()-cases.action1.sum(),extra_days=(cases.days7-cases.days1).sum()))
        for mode in (['site','case'] if len(group)>1 else ['case']):
            weights=np.array([1 if mode=='site' else sum(cases.site==s) for s in group],float)
            weights/=weights.sum()
            a=sum(w*sims[s] for s,w in zip(group,weights))
            for j,col in enumerate(('post_diff','rec_diff','net_diff','simple_diff','week_ceiling')):
                mu=by[col].mean().reindex(group).to_numpy()
                lo,hi=np.quantile(a[:,j],[.025,.975])
                effects.append(dict(frame=label,weighting=mode,contrast=col,delta=weights@mu,low=lo,high=hi,below=int((mu<0).sum()),sites=len(group)))
                if len(group)>1:
                    for m,s in enumerate(group):
                        sub=weights.copy();sub[m]=0
                        omit.append(dict(frame=label,weighting=mode,contrast=col,excluded=s,delta=sub@mu/sub.sum()))
    study.save('expanded',scores);study.save('site_contrasts',effects);study.save('leave_site_out',omit)
def evidence(x):
    read=pd.read_csv(HERE/'ratings.csv',keep_default_na=False)
    assert not read.duplicated(['site','row']).any()
    assert set(read.grade).issubset(set(['W','C','T','M','N','U','-']))
    assert ((read.again==1)==(read.grade!='-')).all()
    z=x.merge(read,on=['site','row'],how='outer',validate='one_to_one',indicator=True)
    assert ((z.action7==1)==(z._merge=='both')).all() and (z._merge!='right_only').all()
    z['affirm']=z.grade.isin(['W','C']).astype(int)
    z['strict']=(z.affirm & (z.direct==1) & (z.early==1)).astype(int)
    z['work']=(z.grade=='W').astype(int)
    assert (z.strict<=z.affirm).all() and (read.early<=read.again).all()
    assert (read.later<=read.accepted).all() and (read.accepted<=read.asker).all()
    out=[];decision=[];terms=[]
    for frame,group in [*GROUPS.items(),*((k,[k]) for k in NEW+OLD+DEV)]:
        u=z[z.site.isin(group)]
        v=u[u.action7==1]
        cols=['again','direct','asker','accepted','later','same_day','before','affirm','strict','work','positive','difficulty']
        out.append(dict(frame=frame,n=len(u),actions=len(v),**{k:int(v[k].sum()) for k in cols},
            **{k:sum(v.grade==k) for k in ['W','C','T','M','N','U']},
            confirmed_by_both=int(((v.later==1)&(v.affirm==1)).sum()),
            pos_overlap=int(((v.positive==1)&(v.affirm==1)).sum()),
            strict_work=int(((v.grade=='W')&(v.strict==1)).sum())))
        for key,sel in [('one',u.action1==1),('week',u.action7==1),('selective',(u.action7==1)&(u.choose==1))]:
            pay=(u.days1 if key=='one' else u.days7*(u.choose if key=='selective' else 1))
            cost=.02*pay.sum();a=u[sel];known=int(a.strict.sum());other=len(a)-known
            decision.append(dict(frame=frame,policy=key,n=len(u),events=len(a),strict=known,affirm=int(a.affirm.sum()),days=pay.sum(),
                documented100=100*(known-cost)/len(u),all_affirm100=100*(a.affirm.sum()-cost)/len(u),
                required_extra=max(0,cost-known)/other if other else np.nan))
        if frame in GROUPS:
            for name,m in [('posted',v.posted==1),('notposted',v.posted==0),('day1',v.action1==1),('later',v.action1==0),('edit',v.edit7==1),('noedit',v.edit7==0),('selected',v.choose==1),('notselected',v.choose==0)]:
                t=v[m];terms.append(dict(frame=frame,slice=name,n=len(t),again=int(t.again.sum()),affirm=int(t.affirm.sum()),strict=int(t.strict.sum()),work=int(t.work.sum())))
    study.save('evidence',out);study.save('report_scenarios',decision);study.save('report_slices',terms)
if __name__=='__main__':
    a=inputs()
    transfer(a)
    evidence(a)
    print('Additional sites, observed event links and reported-use scenarios verified.')
