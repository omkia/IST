"""Second, standard-library calculation from the frozen probabilities and reduced test files."""
import csv,math
from pathlib import Path
from statistics import mean
D=Path(__file__).resolve().parents[1]
F=D/'feedback'
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def result(n):return rows(D/'results'/(n+'.csv'))
def check(x,y):
    assert math.isclose(float(x),float(y),abs_tol=1e-8,rel_tol=1e-8),(x,y)
model={(r['method'],int(r['cell'])):(float(r['pred']),float(r['days'])) for r in result('model') if r['horizon']=='7'}
ratings=rows(F/'ratings.csv')
labels={(r['site'],int(r['row'])):r for r in ratings}
assert len(labels)==len(ratings)
per={}
for root in (D,F):
    for s in rows(root/'sources.csv'):
        name=s['site']
        ds=per[name]=[]
        for i,r in enumerate(rows(root/'data'/(name+'.csv')),1):
            v={k:int(r[k]) for k in ['year','owner','posted','recency','focal','action1','action7','comment7','edit7','minutes']}
            if v['year']<2022:continue
            y=v['action7']
            assert y==max(v['comment7'],v['edit7']) and y>=v['action1']
            a=labels.pop((name,i),None)
            assert bool(a)==bool(y)
            if a:
                for k in 'again direct asker accepted later same_day before positive difficulty early'.split():v[k]=int(a[k])
                assert v['direct']<=v['again']==int(a['grade']!='-')
                assert v['later']+v['same_day']+v['before']<=v['accepted']<=v['asker']
                assert not v['early'] or a['grade'] in ('W','C')
            g=a['grade'] if a else '-'
            v['grade']=g
            v['affirm']=int(g in ('W','C'))
            v['strict']=int(v['affirm'] and v['direct'] and v['early'])
            v['who']=(name,v['owner'])
            cell=v['posted']*6+v['recency']*2+v['focal']
            p,d=model['cross',cell]
            v['choose']=int(p>d*.04)
            for k,t in [('cross',cell),('posted',v['posted']),('recent',v['recency'])]:
                v[k]=(y-model[k,t][0])**2
            v['post_diff']=v['cross']-v['posted']
            v['rec_diff']=v['cross']-v['recent']
            dd=v['minutes']/1440
            v['one']=min(dd,1)
            v['week']=min(dd,7)
            v['selective']=v['choose']*v['week']
            v['net_diff']=.5*(v['action1']-v['choose']*y)-.02*(v['one']-v['selective'])
            v['simple_diff']=v['recent']-v['posted']
            v['week_ceiling']=y-v['action1']-.02*(v['week']-v['one'])
            ds.append(v)
assert not labels
sites=list(per)
assert sites[:5]==['softwareengineering','codereview','sqa','devops','dba'] and len(sites)==13
groups=dict(later=sites[:2],original=sites[2:5],new=sites[5:],external=sites[2:],without_dba=sites[2:4]+sites[5:],combined=sites)
groups.update({s:[s] for s in sites})
def pool(r):return [v for site in groups[r['frame']] for v in per[site]]
def total(ds,k):return sum(r.get(k,0) for r in ds)
for r in result('expanded'):
    ds=pool(r)
    check(r['n'],len(ds));check(r['actions'],total(ds,'action7'));check(r['owners'],len(set(x['who'] for x in ds)))
    for k in ['cross','posted','recent']:check(r[k],total(ds,k)/len(ds))
for r in result('site_contrasts')+result('leave_site_out'):
    cols=[s for s in groups[r['frame']] if s!=r.get('excluded')]
    k=r['contrast']
    if r['weighting']=='case':ds=[x[k] for s in cols for x in per[s]]
    else:ds=[total(per[s],k)/len(per[s]) for s in cols]
    check(r['delta'],mean(ds))
for r in result('evidence'):
    ds=pool(r)
    for k in 'again direct asker accepted later same_day before affirm strict positive difficulty'.split():check(r[k],total(ds,k))
    for k in 'WCTMNU':check(r[k],sum(v['grade']==k for v in ds))
for r in result('report_scenarios'):
    ds=pool(r);k=r['policy']
    sub=[v for v in ds if (v['action1'] if k=='one' else v['action7']*(v['choose'] if k=='selective' else 1))]
    check(r['events'],len(sub));check(r['days'],total(ds,k))
    check(r['documented100'],(total(sub,'strict')-.02*total(ds,k))*100/len(ds))
print('Checked fixed forecasts, paired point contrasts, all feedback partitions and replay totals from',sum(map(len,per.values())),'test cases.')
