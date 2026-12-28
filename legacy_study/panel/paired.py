"""Independent exact-arithmetic cross-check plus paired differences and block omissions."""
import csv,collections
from fractions import Fraction
from pathlib import Path
base=Path(__file__).resolve().parent
def read(s):
    with open(base/(s+'.csv'),encoding='utf8') as f:return list(csv.DictReader(f))
def write(s,rows):
    with open(base/'results'/(s+'.csv'),'w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader();w.writerows(rows)
s=read('data/scores')
i=read('data/items')
p={r['pid']:r['platform'] for r in read('data/flow')}
audit=read('data/crosscheck')
assert len(audit)==20 and all(int(r['discrepant'])==0 for r in audit)
assert len(i)==103 and len({r['answer'] for r in i if r['merged']=='1'})==43
ranks={(r['row'],r['rule']):r for r in read('results/ranks')}
context={r['row']:r['attribution'] for r in read('data/context')}
assert len(context)==43
checked=0;paired=[]
for v in i:
    if v['merged']!='1':continue
    for rule,col in [('Full','n'),('Posted','m')]:
        r=ranks[v['row'],rule]
        ok=rule=='Full' or v['posted']=='1'
        val=int(v['prior_votes'])
        better=sum(int(t[col]) for t in s if t['yr']==v['year'] and int(t['prior_votes'])>val)
        equal=sum(int(t[col]) for t in s if t['yr']==v['year'] and int(t['prior_votes'])==val)
        if ok:assert int(r['best'])==better+1 and int(r['worst'])==better+equal and equal>0
        else:assert not r['best'] and not r['worst']
        for k in (1000,10000,100000):
            prob=Fraction(min(equal,max(0,k-better)),equal) if ok else Fraction()
            assert abs(float(prob)-float(r[f'p{k}']))<1e-9
            checked+=1
            v[rule,k]=prob
    v['attribution']=context[v['row']]
    paired.append(v)
def measures(h,k):
    a=sum([v['Full',k] for v in h],Fraction())
    b=sum([v['Posted',k] for v in h],Fraction())
    lower=sum(int(v['Posted',k]==1)-int(v['Full',k]>0) for v in h)
    upper=sum(int(v['Posted',k]>0)-int(v['Full',k]==1) for v in h)
    return dict(n=len(h),projects=len({v['pid'] for v in h}),full=float(a),posted=float(b),posted_minus_full=float(b-a),
        delta_pp=float(100*(b-a)/len(h)) if h else '',lower_count=lower,upper_count=upper)
rows=[];omits=[]
for label in ['GitHub','GitLab']:
    z=[v for v in paired if p[v['pid']]==label]
    for k in (1000,10000,100000):
        for sub in ['all','maintenance','early_update','attribution']:
            h=z if sub=='all' else [v for v in z if v[sub] and float(v[sub])==1]
            rows.append(dict(platform=label,k=k,subset=sub,**measures(h,k)))
        for key in ['pid','year']:
            for u in sorted({v[key] for v in z}):
                h=[v for v in z if v[key]!=u]
                omits.append(dict(platform=label,k=k,omission=key,value=u,**measures(h,k)))
        for key in ['pid','year']:
            x=[r['delta_pp'] for r in omits if r['k']==k and r['omission']==key and r['platform']==label]
            print(label,k,key,round(min(x),2),round(max(x),2))
write('paired',rows)
write('paired_omissions',omits)
print('Verified',checked,'inclusion probabilities with fractions.')
