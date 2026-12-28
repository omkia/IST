"""Tie sensitivity for revision counts. Common random priority for both rules in a year."""
from diagnostics import read,emit,check,dst
import numpy as np
from collections import defaultdict
groups=defaultdict(list)
for row in read('body_counts'):
    groups[(row['site'],int(row['yr']))].append({k:int(v) for k,v in row.items() if k!='site'})
rng=np.random.default_rng(413903)
B=50000
results=[]
def extremes(t,number):
    n=len(t)
    return max(0,number-(n-sum(t))),min(sum(t),number)
def split(rows,k,measure,posted):
    fixed=0
    for s in sorted({r['score'] for r in rows},reverse=True):
        group=[r for r in rows if r['score']==s and (not posted or r['posted'])]
        count=sum(r['n'] for r in group)
        if count<k:
            fixed+=sum(r[measure] for r in group)
            k-=count
        else:
            samples=[];flags=[]
            for r in group:
                samples.extend([1]*r[measure]+[0]*(r['n']-r[measure]))
                flags.extend([bool(r['posted'])]*r['n'])
            return s,k,fixed,np.array(samples,dtype=np.int64),np.array(flags,dtype=bool)
    raise ValueError('Insufficient eligible records')
def compute(site,yr,k,measure):
    rows=groups[site,yr]
    top,take,base,x,keep=split(rows,k,measure,False)
    cut,rest,start,y,_=split(rows,k,measure,True)
    assert top>=cut
    expected=start+rest*y.mean()-base-take*x.mean()
    # Negative and positive endpoints count Posted minus Full.
    if top>cut:
        a,b=extremes(x,take)
        c,d=extremes(y,rest)
        lo,hi=start-base+c-b,start-base+d-a
        dx=rng.hypergeometric(x.sum(),len(x)-x.sum(),take,size=B)
        dy=rng.hypergeometric(y.sum(),len(y)-y.sum(),rest,size=B)
        v=start-base+dy-dx
    else:
        assert np.array_equal(x[keep],y) and take<=rest
        g=x[~keep]
        lo,hi=k,-k
        for shared in range(max(0,take-len(g)),min(take,len(y))+1):
            a,b=extremes(g,take-shared)
            c,d=extremes(y,rest-shared)
            lo=min(lo,start-base+c-b)
            hi=max(hi,start-base+d-a)
        # Given the number of shared cases, the exclusive items in each
        # group are independent uniform subsets of the indicated sizes.
        shared=rng.hypergeometric(len(y),len(g),take,size=B)
        def draws(z,nums):
            if len(z)==0:return np.zeros(B,dtype=np.int64)
            return rng.hypergeometric(z.sum(),len(z)-z.sum(),nums)
        v=start-base+draws(y,rest-shared)-draws(g,take-shared)
    assert min(v)>=lo and max(v)<=hi and abs(v.mean()-expected)<6*v.std()/np.sqrt(B)+1e-8
    return expected,int(lo),int(hi),v
import csv
with (dst/'edit_pooled.csv').open(encoding='utf-8') as f:
    summary={(v['site'],int(v['budget']),v['outcome']):v for v in csv.DictReader(f)}
for site in ('codereview','softwareengineering'):
    for k in (100,1000):
        for a in ('body','residual','known','selfbody','otherbody'):
            years=[compute(site,y,k,a) for y in range(2017,2024)]
            expected,lo,hi,v=[sum(z) for z in zip(*years)]
            check(expected,summary[site,k,a]['posted_minus_full'])
            v=np.asarray(v)
            results.append(dict(site=site,budget=k,outcome=a,posted_minus_full=expected,min_bound=lo,max_bound=hi,
                q025=int(np.quantile(v,.025,method='inverted_cdf')),q975=int(np.quantile(v,.975,method='inverted_cdf')),
                negative=int((v<0).sum()),equal=int((v==0).sum()),positive=int((v>0).sum()),
                exclude_2017_2020=sum(row[0] for year,row in enumerate(years,2017) if year not in (2017,2020))))
emit('tie_sensitivity',results)
