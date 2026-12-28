"""Independent reconstruction from the group counts and prior cutoff table."""
from pathlib import Path
import math,csv
from collections import defaultdict
root=Path(__file__).resolve().parent
def read(p):
    with (root/p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def close(a,b):
    if not math.isclose(float(a),float(b),rel_tol=1e-8,abs_tol=1e-6):raise AssertionError((a,b))
if not __debug__:raise SystemExit('Run with assertions enabled.')
g=read('data/body_counts.csv')
raw=read('data/site_lists.csv')
totals=read('results/edit_years.csv')
index=defaultdict(list)
for r in g:index[r['site'],r['yr']].append(r)
ref={(x['site'],x['year'],x['budget'],x['outcome']):x for x in totals}
num=0
for v in raw:
    keys=(v['site'],v['year'],v['budget'])
    group=index[keys[:2]]
    k=int(v['budget'])
    arm=v['rule']
    if arm=='posted':group=[r for r in group if r['posted']=='1']
    cut=int(v['cutoff'])
    total=sum(int(r['n']) for r in group)
    assert total==int(v['eligible'])
    higher=sum(int(r['n']) for r in group if int(r['score'])>cut)
    tied=sum(int(r['n']) for r in group if int(r['score'])==cut)
    w=(k-higher)/tied
    close(w,v['tie_fraction'])
    for a in ('body','link_only','markup_only','both_ops','residual','selfbody','otherbody','known','unknown_only','both'):
        s=sum(int(r[a])*(1 if int(r['score'])>cut else w if int(r['score'])==cut else 0) for r in group)
        close(s,ref[keys+(a,)]['full' if arm=='all' else 'posted'])
        num+=1
print(num,'annual counts matched using the archived cutoff and an independent weighting pass.')
for row in read('results/tie_sensitivity.csv'):
    n,e,p=map(int,(row[k] for k in ('negative','equal','positive')))
    assert n+e+p==50000 and float(row['min_bound'])<=float(row['posted_minus_full'])<=float(row['max_bound'])
    if row['site']=='codereview' and row['budget']=='1000' and row['outcome']=='residual':
        assert (n,e,p)==(49842,78,80)
        assert [int(row[k]) for k in ('min_bound','max_bound','q025','q975')]==[-53,91,-21,-4]
# Compare ranks to cumulative end-of-score counts, rather than counting better items separately for every request.
scores=[x for x in read('data/scores.csv') if x['site']=='stackoverflow']
ends={}
for yr in {x['yr'] for x in scores}:
    for arm,col in [('all','n'),('posted','m')]:
        n=0
        for r in sorted((x for x in scores if x['yr']==yr),key=lambda x:-int(x['prior_votes'])):
            size=int(float(r[col]))
            ends[yr,arm,r['prior_votes']]=(n+1,n+size)
            n+=size
for row in read('results/merge_rank_groups.csv'):
    if row['eligible']=='True':
        assert (int(row['best']),int(row['worst']))==ends[row['year'],row['rule'],row['prior_votes']]
    else:assert row['posted']=='False' and row['rule']=='posted'
m=read('results/merge_diagnostics.csv')
assert [int(r['first_possible']) for r in m]==[29460,14572]*3
assert [int(r['filtered']) for r in m]==[0,6]*3
print('Tie sensitivities and merge ranks verified.')
