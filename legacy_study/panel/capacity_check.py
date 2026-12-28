"""Check the reported endpoints using only exact fractions and archived rank intervals."""
import csv
from pathlib import Path
from fractions import Fraction as F
D=Path(__file__).resolve().parent
def read(k):return list(csv.DictReader((D/(k+'.csv')).read_text().splitlines()))
items=read('data/items')
ranks=read('results/ranks')
flow={x['pid']:x['platform'] for x in read('data/flow')}
for lab in ('GitHub','GitLab'):
    group=[(int(x['best']),int(x['worst']),1 if x['rule']=='Posted' else -1) for x in ranks if x['best'] and flow[x['pid']]==lab]
    blocks=[(int(x['first']),int(x['last']),x['larger']) for x in read('results/direction') if x['platform']==lab]
    assert blocks[0][0]==1000 and blocks[-1][1]==100000
    assert all(x[1]+1==y[0] and x[2]!=y[2] for x,y in zip(blocks,blocks[1:]))
    for lo,hi,larger in blocks:
        # Between any two consecutive slope changes the difference is affine.
        points={lo,hi}|{point for a,b,_ in group for point in (a-1,b) if lo<=point<=hi}
        for k in points:
            diff=sum(sign*F(max(0,min(k,b)-a+1),b-a+1) for a,b,sign in group)
            assert larger==('Posted' if diff>0 else 'Full' if diff<0 else 'equal')
    if lab=='GitHub':
        assert blocks[-1]==(6933,100000,'Full')
        assert all(w!='Full' for l,h,w in blocks if l<5528)
    else:assert blocks[-1]==(64526,100000,'Full')
s=read('data/scores')
summary=read('results/capacity')
for r in summary:
    if r['subset']!='all':continue
    expectation=F()
    for item in items:
        if flow[item['pid']]!=r['platform'] or item['merged']!='1':continue
        g=[v for v in s if v['yr']==item['year']]
        k=round(F(sum(int(v['n']) for v in g),1000)) if r['budget']=='0.1%' else int(r['budget'])
        cell=next(v for v in g if v['prior_votes']==item['prior_votes'])
        higher=sum(int(v['m']) for v in g if int(v['prior_votes'])>int(item['prior_votes']))
        expectation+=F(max(0,min(k-higher,int(cell['m']))),int(cell['n']))
    assert abs(float(expectation)-float(r['matched']))<1e-8
print('Independently checked every direction interval and both platforms at four matched budgets.')
