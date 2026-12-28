"""Deterministic envelopes for arbitrary resolution. Common-priority Monte Carlo for uniform resolution."""
import numpy as np,pandas as pd,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[2])
d=Path('legacy_study/evidence/results')
x=pd.read_csv(d/'tie_inputs.csv')
ref=pd.concat([pd.read_csv('legacy_study/results/lists.csv').rename(columns={'y':'year','policy':'rule','votes':'upvotes'}).assign(site='stackoverflow'),pd.read_csv('legacy_study/audit/results/site_lists.csv')])
ref=ref[ref.budget==1000].set_index(['site','year','rule'])
rng=np.random.default_rng(2026122807)
B=10000
rows=[]
for (site,y),group in x.groupby(['site','year']):
    def pool(rule):
        g=group[group.rule==rule]
        fixed=g[g['count']==0].iloc[0]
        t=g[g['count']>0]
        c=int(fixed.cutoff)
        k=1000-int(fixed.fixed_count)
        z=int(fixed.fixed_votes)
        p=np.repeat(t.posted.to_numpy(),t['count']).astype(bool)
        v=np.repeat(t.votes.to_numpy(),t['count'])
        n=len(v)
        assert k>0 and k<=n
        a=z+v.mean()*k
        r=ref.loc[(site,y,rule)]
        assert r.cutoff==c and abs(a-r.upvotes)<1e-3
        v1=np.sort(v)
        return c,k,z,p,v,a,z+v1[:k].sum(),z+v1[-k:].sum()
    c,k,z,p,v,a,lo,hi=pool('all')
    e,l,w,_,u,b,pl,ph=pool('posted')
    if c==e:assert np.array_equal(u,v[p])
    assert c>=e
    # For equal cutoffs, s of the k unrestricted places go to recent posters.
    # Those same s cases must be included among the l restricted places.
    minimum,maximum=lo-ph,hi-pl
    if c==e:
        assert k<=l
        gap=np.sort(v[~p])
        recent=np.sort(u)
        def totals(a):return np.r_[0,np.cumsum(a)]
        s=np.arange(max(0,k-len(gap)),min(k,len(recent))+1)
        minimum=z-w+min(totals(gap)[k-s]-totals(recent[::-1])[l-s])
        maximum=z-w+max(totals(gap[::-1])[k-s]-totals(recent)[l-s])
    assert lo-ph<=minimum<=maximum<=hi-pl
    def draw(noise,remain,total,votes):
        ix=np.argpartition(noise,remain-1,axis=1)[:,:remain]
        return total+votes[ix].sum(axis=1)
    diffs=[]
    for j in range(0,B,100):
        noise=rng.random((100,len(v)))
        second=noise[:,p] if c==e else rng.random((100,len(u)))
        diffs.extend(draw(noise,k,z,v)-draw(second,l,w,u))
    low,median,high=np.quantile(diffs,[.025,.5,.975])
    diffs=np.array(diffs)
    assert (diffs>=minimum).all() and (diffs<=maximum).all()
    assert abs(diffs.mean()-(a-b))<1e-6+6*diffs.std()/np.sqrt(B)
    rows.append([site,y,k,len(v),l,len(u),a,b,a-b,minimum,maximum,low,median,high,sum(diffs>0),sum(diffs==0),sum(diffs<0)])
out=pd.DataFrame(rows,columns='site year take_all tie_all take_posted tie_posted unrestricted restricted expected min_bound max_bound q025 median q975 wins ties losses'.split())
assert len(out)==23 and (out.expected>0).all()
print(out[['site','year','expected','min_bound','q025','wins','ties','losses']].round(2).to_string(index=False))
out.to_csv(d/'ties.csv',index=False,float_format='%.10g',lineterminator='\n')
