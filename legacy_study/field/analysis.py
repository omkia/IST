"""Recompute field findings from aggregated inputs. All dates in UTC and effort in hours."""
from pathlib import Path
import numpy as np,pandas as pd
D=Path(__file__).resolve().parent
r=D/'results'
u=pd.read_csv(r/'project_totals.csv')
cases=[]
for name,v in [('all',u),('uses_fixed',u[u.all_fixed>0]),('fixed_and_50',u[(u.all_fixed>0)&(u.timed>=50)]),('check_sites',u[u.project.isin(['MOSIP','OKAPI','OLMIS'])])]:
    t=v.drop(columns='project').sum()
    assert t.clean<=t.fixed<=t.timed<=t.bugs
    jack=100*(t.fixed-v.fixed)/(t.hours-v.hours)
    cases.append([name,len(v),len(v[v.timed>0]),int(t.bugs),int(t.timed),t.hours,int(t.fixed),int(t.unresolved),int(t.over80),int(t.clean),int(t.dated),100*t.fixed/t.hours,100*t.clean/t.hours,100*t.dated/t.hours,100*t.done/t.hours,100*t.fixed80/t.hours80,jack.min(),jack.max()])
eff=pd.DataFrame(cases,columns='set projects reporting bugs timed hours fixed unresolved over80 clean dated rate rate_clean rate_dated rate_done rate_80 omit_min omit_max'.split())
eff.to_csv(r/'effort.csv',index=False,lineterminator='\n',float_format='%.12g')
print(eff.round(3).to_string(index=False))
scores=pd.read_csv(D.parent/'ist_review/results/scores.csv')
scores=scores[scores.site=='stackoverflow'].sort_values(['yr','prior_votes'],ascending=[True,False])
a=pd.read_csv(r/'field_counts.csv')
flow=pd.read_csv(r/'flow.csv').set_index('source')
g=a.merge(scores,left_on=['year','prior_votes'],right_on=['yr','prior_votes'],validate='m:1')
assert len(g)==len(a) and not (g.posted & (g.m==0)).any()
assert (g.confirmed==(g.done & (g.source=='mr'))).all()
g['completed']=g['items']*g.done
g['logged_items']=g['items']*g.logged
g['defects']=g['items']*g.bug
g['bug_done']=g['completed']*g.bug
g['verified']=g['items']*g.confirmed
g['lag_negative']=g['items']*g.after_resolution
g['labeled']=g['items']*(g.bug|g.maintenance)
g['labeled_done']=g.labeled*g.done
summary=g.groupby(['source','posted'])[['items','completed','logged_items','defects','bug_done','verified','lag_negative','labeled','labeled_done']].sum()
assert (summary.groupby('source').sum()['items']==flow.sort_index().eligible).all()
summary.to_csv(r/'linked_results.csv',lineterminator='\n')
print(summary)
out=[]
for capacity in [1000,10000,100000]:
    for label,den in [('all','n'),('posted','m')]:
        above=scores.groupby('yr')[den].cumsum()-scores[den]
        scores['allocation']=np.clip((capacity-above)/scores[den].clip(lower=1),0,1)
        assert np.allclose((scores.allocation*scores[den]).groupby(scores.yr).sum(),capacity)
        a=g.merge(scores[['yr','prior_votes','allocation']],on=['yr','prior_votes'],validate='m:1')
        a['take']=a.allocation*(True if den=='n' else a.posted)
        for src,h in a.groupby('source'):
            out.append([capacity,label,src]+[h['take']@h[k] for k in ['items','completed','defects','bug_done','labeled_done']])
o=pd.DataFrame(out,columns='budget rule source covered completed bugs bug_done labeled_done'.split())
o.to_csv(r/'trace_coverage.csv',index=False,lineterminator='\n',float_format='%.12g')
print(o.round(4).to_string(index=False))
