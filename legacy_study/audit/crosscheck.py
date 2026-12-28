"""Independent arithmetic using expanded frequencies and explicit random draws, no private keys."""
from pathlib import Path
import csv,os,numpy as np
from collections import Counter
os.chdir(Path(__file__).resolve().parents[2])
o=Path('legacy_study/audit/results')
def read(t):
    with (o/(t+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
rows=[v for v in read('joint_counts') for _ in range(int(v['size']))]
groups=['shared','unrestricted_only','restricted_only']
rows.sort(key=lambda t:groups.index(t['stratum']))
assert len(rows)==180 and all(sum(v['stratum']==s for v in rows)==60 for s in groups)
marg=[Counter(z[k] for z in rows) for k in ('status_a','status_b')]
agree=sum(t['status_a']==t['status_b'] for t in rows)/180
chance=sum(marg[0][key]*marg[1][key] for key in marg[0])/32400
kappa=(agree-chance)/(1-chance)
rates=read('reliability')
assert abs(agree*100-float(rates[0]['point']))<1e-7 and abs(kappa-float(rates[1]['point']))<1e-7
rng=np.random.default_rng(116819)
draw=rng.integers(0,60,size=(20000,3,60))+np.arange(0,180,60)[None,:,None]
draw[0]=np.arange(180).reshape(3,60)
scales=np.array([4813,5187,5187])
checks=[]
for z in read('estimates'):
    key=z['pass'];outcome=z['outcome']
    vals=[r[key] if key!='follow_up' else r[outcome] for r in rows]
    valid=np.array([a not in ('indeterminate','unavailable') for a in vals])
    flag=np.array([v in ('incorrect','1') or (v=='limited' and outcome=='limited_or_incorrect') for v in vals])
    base=valid[draw].sum(2)*scales;event=flag[draw].sum(2)*scales
    p,q=[100*event[:,[0,j]].sum(1)/base[:,[0,j]].sum(1) for j in (1,2)]
    dif=p-q
    point=max(abs(v[0]-float(z[k])) for v,k in [(p,'unrestricted'),(q,'restricted'),(dif,'difference')])
    err=max(abs(np.quantile(dif[1:],a)-float(z[k])) for a,k in [(.025,'d_low'),(.975,'d_high')])
    assert point<1e-6
    checks.append([key,outcome,round(point,7),round(err,4)])
with (o/'crosscheck.csv').open('w',encoding='utf8',newline='') as h:
    writer=csv.writer(h,lineterminator='\n');writer.writerow(['pass','target','max_point_discrepancy_pp','alt_bootstrap_max_endpoint_difference_pp'])
    writer.writerows(checks)
print('Agreement and kappa reproduced. Paired point and alternate 19,999-resample endpoint differences in pp',max(v[2] for v in checks),max(v[3] for v in checks))
# With no unresolved cases in the edit outcomes, the shared stratum cancels.
# Calculate the full discrete distribution of the empirical bootstrap under independent draws.
from math import comb
def pmf(n):
    p=n/60
    return np.array([comb(60,k)*p**k*(1-p)**(60-k) for k in range(61)])
with (o/'exact_edits.csv').open('w',encoding='utf8',newline='') as h:
    w=csv.writer(h,lineterminator='\n');w.writerow(['target','shared','unrestricted_only','restricted_only','low','high'])
    for k in ('edited','question_edited'):
        s,x,y=[sum(int(r[k]) for r in rows if r['stratum']==g) for g in groups]
        cdf=np.convolve(pmf(x),pmf(y)[::-1]).cumsum()
        assert abs(cdf[-1]-1)<1e-10
        w.writerow([k,s,x,y,*[round((np.searchsorted(cdf,level)-60)*5187/6000,5) for level in (.025,.975)]])
