"""Offline time-separated replay. Requires only the Python standard library."""
import csv,collections
from fractions import Fraction as F
from pathlib import Path
D=Path(__file__).resolve().parent
R=D/'results'
R.mkdir(exist_ok=True)
def read(k):return list(csv.DictReader((D/k).read_text(encoding='utf8').splitlines()))
def save(k,rows):
    with (R/(k+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader()
        for row in rows:w.writerow({c:(format(float(x),'.12g') if isinstance(x,(F,float)) else x) for c,x in row.items()})
days=read('dates.csv')
fl=read('data/flow.csv')
man=read('data/manifest.csv')
assert len(days)==len(fl)==40 and [v['date'] for v in fl]==[v['date'] for v in days]
assert len(set(t['date'] for t in fl))==40
for t in fl:
    assert sum(int(x['n']) for x in man if x['date']==t['date'])==int(t['hits'])
    a=[int(t[k]) for k in ('hits','literal','explicit','valid','unique','eligible')]
    assert a==sorted(a,reverse=True)
hist=read('data/histogram.csv')
old=read('data/panel_items.csv')
for t in old:t.update(month=t['year'],repository=t['pid'],recent=t['prior_votes'])
oldscore=read('data/panel_scores.csv')
intervals={}
for h in ['recent','lifetime']+sorted(set(x['yr'] for x in oldscore)):
    table=[(int(t['score']),int(t['full']),int(t['posted'])) for t in hist if t['horizon']==h] if h in ('recent','lifetime') else [(int(t['prior_votes']),int(t['n']),int(t['m'])) for t in oldscore if t['yr']==h]
    assert len(set(t[0] for t in table))==len(table)
    for i,rule in enumerate(('Full','Posted'),1):
        above=0
        for line in sorted(table,reverse=True):
            assert 0<=line[2]<=line[1]
            intervals[h,rule,line[0]]=(above,line[i])
            above+=line[i]
        if h in ('recent','lifetime'):assert above==(33948150 if i==1 else 12828055)
x=read('data/requests.csv')
assert len(x)==sum(int(t['eligible']) for t in fl)
assert all(int(t['lifetime'])>=int(t['recent'])>=0 for t in x)
for key in set(t['answer'] for t in x):
    assert len({(t['posted'],t['recent'],t['lifetime']) for t in x if t['answer']==key})==1
def prob(v,h,k,rule):
    if rule=='Posted' and int(v['posted'])==0:return F()
    above,n=intervals[h if h!='annual' else v['year'],rule,int(v[h if h!='annual' else 'recent'])]
    assert n>0
    return F(min(n,max(0,k-above)),n)
def subrows(t):
    seen=set()
    yield 'all',t
    yield 'distinct',[u for u in t if u['answer'] not in seen and not seen.add(u['answer'])]
    for name,key,value in [('other_repositories','old','0'),('exclude_bots','bot','0'),('early_update','early_update','1'),('maintenance','maintenance','1')]:
        yield name,[v for v in t if v[key]==value]
    for y in ('2024','2025'):yield y,[v for v in t if v['month'][:4]==y]
def summarize(t,h,k):
    n=len(t)
    a=[prob(v,h,k,'Full') for v in t]
    b=[prob(v,h,k,'Posted') for v in t]
    r=collections.defaultdict(list)
    for v,l,m in zip(t,a,b):r[v['repository']].append((l,m))
    def avg(a):return sum(a,F())/len(a) if a else ''
    def macro(i):return avg([avg([p[i] for p in vs]) for vs in r.values()])
    return dict(n=n,projects=len(r),answers=len(set(v['answer'] for v in t)),
        gap=sum(int(v['posted'])==0 for v in t),full=sum(a,F()),posted=sum(b,F()),
        full_share=avg(a),posted_share=avg(b),macro_full=macro(0),macro_posted=macro(1),
        delta=sum(b,F())-sum(a,F()),min_delta=sum(p==1 for p in b)-sum(p>0 for p in a),
        max_delta=sum(p>0 for p in b)-sum(p==1 for p in a),
        promoted=sum(max(m-l,0) for l,m in zip(a,b)),excluded_weight=sum(l for l,m in zip(a,b) if l>m),
        projects_full=sum(any(p[0] for p in vs) for vs in r.values()),
        projects_posted=sum(any(p[1] for p in vs) for vs in r.values()))
results=[];omits=[]
for h in ('recent','lifetime'):
    for k in (1000,10000,100000):
        for label,sample in subrows(x):
            results.append(dict(horizon=h,k=k,subset=label,**summarize(sample,h,k)))
        for key in ('repository','month'):
            for group in sorted(set(t[key] for t in x)):
                sample=[t for t in x if t[key]!=group]
                result=summarize(sample,h,k)
                omits.append(dict(horizon=h,k=k,omitted=key,unit=group,n=result['n'],delta=result['delta'],delta_pp=100*result['delta']/result['n']))
save('temporal',results);save('omissions',omits)
panel=[]
for platform in ('GitHub','GitLab'):
    group=[v for v in old if (int(v['pid'][1:])<=20)==(platform=='GitHub')]
    for k in (1000,10000,100000):
        for label,t in [('eligible',group),('merged',[v for v in group if v['merged']=='1']),('other',[v for v in group if v['merged']=='0'])]:
            panel.append(dict(platform=platform,k=k,subset=label,**summarize(t,'annual',k)))
save('merge_conditioning',panel)
for t in results:
    if t['subset']=='all':print(t['horizon'],t['k'],t['n'],t['projects'],t['answers'],float(t['full']),float(t['posted']),t['min_delta'],t['max_delta'])
