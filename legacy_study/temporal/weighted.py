"""Independent verification and exploratory design-weighted contrasts on the day sample."""
import calendar, math, collections, csv
from pathlib import Path
D=Path(__file__).resolve().parent
def read(k):return list(csv.DictReader((D/k).read_text().splitlines()))
h=read("data/histogram.csv")
x=read("data/requests.csv")
f=read("data/flow.csv")
summary=read("results/temporal.csv")
def inclusion(item,score,k,rule):
    if rule=='posted' and item['posted']=='0':return 0.
    eligible=[t for t in h if t['horizon']==score and int(t['score'])>=int(item[score])]
    last=sum(int(t[rule]) for t in eligible)
    tied=next(int(t[rule]) for t in eligible if t['score']==item[score])
    return max(0.,min(1.,1.-(last-k)/tied))
assert len(f)==40
for day,t in enumerate(f,1):
    rows=[v for v in x if int(v['day'])==day]
    assert len(rows)==int(t['eligible']) and all(v['month']==t['date'][:7] for v in rows)
def geometry(values):
    month=collections.defaultdict(list)
    for day,t in enumerate(f,1):
        month[t['date'][:7]].append((int(t['eligible']),sum(values[i] for i,v in enumerate(x) if int(v['day'])==day)))
    assert len(month)==20 and all(len(g)==2 for g in month.values())
    N={k:calendar.monthrange(*map(int,k.split('-')))[1] for k in month}
    denom=sum(N[k]/2*sum(n for n,v in month[k]) for k in month)
    ratio=sum(N[k]/2*sum(v for n,v in month[k]) for k in month)/denom
    var=0
    for k,j in N.items():
        a,b=[v-ratio*n for n,v in month[k]]
        var+=j*j*(1-2/j)*(a-b)**2/4
    return 100*ratio,100*math.sqrt(var)/denom
table=[]
for k in (1000,10000,100000):
    v={}
    for score in ['recent','lifetime']:
        t=next(b for b in summary if b['subset']=='all' and b['horizon']==score and int(b['k'])==k)
        for rule in ['full','posted']:
            v[score,rule]=[inclusion(r,score,k,rule) for r in x]
            assert abs(sum(v[score,rule])-float(t[rule]))<1e-8
    for name,l,r in [('2023 Posted minus Full',('recent','posted'),('recent','full')),
                       ('Cumulative Posted minus Full',('lifetime','posted'),('lifetime','full')),
                       ('Cumulative minus 2023 Full',('lifetime','full'),('recent','full')),
                       ('Cumulative minus 2023 Posted',('lifetime','posted'),('recent','posted'))]:
        vals=[a-b for a,b in zip(v[l],v[r])]
        pt,se=geometry(vals)
        table.append([k,name,*[format(a,'.10g') for a in (100*sum(vals)/len(vals),pt,se)]])
with (D/'results/weighted.csv').open('w',newline='') as file:
    w=csv.writer(file,lineterminator='\n');w.writerow(['places','contrast','unweighted_pp','weighted_pp','linearized_se_pp']);w.writerows(table)
print('Independent probabilities and survey-weighted contrasts checked.')
