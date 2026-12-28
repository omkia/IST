"""Independent check by constructing feasible common orders and scoring their prefixes."""
from pathlib import Path
import csv,os
os.chdir(Path(__file__).resolve().parents[2])
D=Path('legacy_study/evidence/results')
def read(name):return list(csv.DictReader((D/(name+'.csv')).open(encoding='utf8')))
blocks=read('tie_inputs')
out=[]
for d in read('ties'):
    pool=[r for r in blocks if (r['site'],r['year'])==(d['site'],d['year'])]
    def items(rule):
        t=[r for r in pool if r['rule']==rule]
        fixed=next(r for r in t if r['count']=='0')
        return [int(fixed[a]) for a in ('cutoff','fixed_count','fixed_votes')],[(int(r['posted']),int(r['votes'])) for r in t for _ in range(int(r['count']))]
    (a,n,x),A=items('all')
    (b,m,y),B=items('posted')
    k,l=1000-n,1000-m
    extrema=[]
    for high in [False,True]:
        if a!=b:
            first=sorted(A,key=lambda v:v[1],reverse=high)
            second=sorted(B,key=lambda v:v[1],reverse=not high)
        else:
            assert sorted([i for i in A if i[0]])==sorted(B)
            # Transfer a place from a common item to a gap item whenever this improves the chosen extreme.
            g=sorted([i for i in A if not i[0]],key=lambda v:v[1],reverse=high)
            p=sorted(B,key=lambda v:v[1],reverse=not high)
            gains=[(gap[1]-post[1])*(1 if high else -1) for gap,post in zip(g[:k],p[l-k:l])]
            t=sum(v>0 for v in gains)
            common=k-t
            # Include the least influential common items in the initial prefix, then the exclusive recent posters.
            first=g[:t]+p[len(p)-common:]+p[:len(p)-common]+g[t:]
            second=[i for i in first if i[0]]
            assert sorted(first)==sorted(A) and sorted(second)==sorted(B)
        extrema.append(x+sum(v for _,v in first[:k])-y-sum(v for _,v in second[:l]))
    assert extrema==[int(d['min_bound']),int(d['max_bound'])]
    out.append([d['site'],d['year'],*extrema])
assert sum(lo>0 for site,y,lo,hi in out)==18
with (D/'verified_bounds.csv').open('w',newline='',encoding='utf8') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(['site','year','attained_min','attained_max']);w.writerows(out)
print(len(out)*2,'extrema attained with explicit tie orders')
