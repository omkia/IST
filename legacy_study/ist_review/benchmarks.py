"""Two answer-level comparison rules. Exact finite-frame expectation and an independent order-statistic check."""
from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import hypergeom
D=Path(__file__).resolve().parent
r=D/'results'
x=pd.read_csv(r/'scores.csv')
ref=pd.read_csv(D.parent/'evidence/results/ties.csv').set_index(['site','year'])
def uniform_slots(n,m,k):
    N=int(n.sum())
    h=np.cumsum(n)
    # E[min(X,k)] where X counts retained answers in the first h.
    # size-biasing the distribution of X removes a success and one draw.
    mean=h*(m/N)
    z=mean*hypergeom.cdf(k-2,N-1,h-1,m-1)+k*hypergeom.sf(k-1,N,h,m)
    assert np.isfinite(z).all() and abs(z[-1]-k)<1e-6
    slots=np.diff(np.r_[0,z])
    assert slots.min()>-1e-5 and (slots<=n+1e-5).all()
    return slots
def check_kth(n,m,k,rates):
    # With uniform retention, let t be the absolute rank of the kth retained item.
    # Given t, the other k-1 selected positions form a uniform subset of the first t-1.
    N=int(n.sum())
    mu=k*(N+1)/(m+1)
    sd=np.sqrt(float(k)*(m+1-k)*(N+1)*(N-m)/((m+1.)**2*(m+2.)))
    hi=min(N-m+k,int(mu+20*sd+150))
    t=np.arange(k,hi+1,dtype=float)
    assert hypergeom.cdf(k-1,N,hi,m)<1e-12
    logp=np.r_[0,np.cumsum(np.log(t[:-1]/(t[:-1]-k+1))+np.log((N-m+k-t[:-1])/(N-t[:-1])))]
    prob=np.exp(logp-logp.max())
    prob/=prob.sum()
    assert abs(prob@t-mu)<1e-6
    per_rank=np.repeat(rates[:np.searchsorted(n.cumsum(),hi)+1],n[:np.searchsorted(n.cumsum(),hi)+1].clip(max=hi))[:hi]
    expected=per_rank[k-1:]+((k-1)/(t-1))*np.cumsum(per_rank)[k-2:hi-1]
    return prob@expected
rows=[]
for (site,y),g in x.groupby(['site','yr']):
    g=g.sort_values('prior_votes',ascending=False)
    assert g.prior_votes.is_unique and g.prior_votes.min()==0
    n,m=g.n.to_numpy(int),g.m.to_numpy(int)
    N,M=int(n.sum()),int(m.sum())
    assert (m<=n).all() and (n>0).all()
    for setting,k in [('fixed',1000),('relative',(N+500)//1000)]:
        assert k>1 and k<M
        all_take=np.diff(np.r_[0,np.minimum(k,n.cumsum())])
        recent=np.diff(np.r_[0,np.minimum(k,m.cumsum())])
        random=uniform_slots(n,M,k)
        for outcome in ('votes','positive'):
            rate=g['u_'+outcome].values/n
            prate=g['p_'+outcome].values/m.clip(min=1)
            U,R,S,P=all_take@rate,random@rate,recent@rate,recent@prate
            diff=abs(check_kth(n,M,k,rate)-R)
            assert diff<1e-4,(site,y,R,diff)
            if setting=='fixed' and outcome=='votes':
                target=ref.loc[(site,y)]
                assert abs(target.unrestricted-U)<.001 and abs(target.restricted-P)<.001
            rows.append([site,y,setting,outcome,k,N,M,U,R,S,P,U-P,U-R,R-P,U-S,S-P,diff])
z=pd.DataFrame(rows,columns='site year budget outcome k n m U R S P U_P U_R R_P U_S S_P check_error'.split())
assert len(z)==92
z.to_csv(r/'comparisons.csv',index=False,lineterminator='\n',float_format='%.12g')
summary=[]
for keys,g in z.groupby(['budget','outcome','site']):
    vals=g[['U','R','S','P']].sum()
    delta=g[['U_P','R_P','S_P']]
    summary.append([*keys,g.k.min(),g.k.max(),*vals.values,100*(1-vals.P/vals.U),100*(1-vals.P/vals.R),100*(1-vals.P/vals.S),*(delta>1e-6).sum(),*(delta.abs()<=1e-6).sum()])
out=pd.DataFrame(summary,columns='budget outcome site min_k max_k U R S P pct_U pct_R pct_S U_over_P R_over_P S_over_P eq_U eq_R eq_S'.split())
# A descriptive allocation on a common scale. Positive answer counts can be near saturation.
isvote=out.outcome=='votes'
assert (out.loc[isvote,'U']>out.loc[isvote,'P']).all()
out.loc[isvote,'score_share_pct']=100*(out.U-out.S)/(out.U-out.P)
assert np.allclose(out.U-out.P,(out.U-out.S)+(out.S-out.P))
out.to_csv(r/'comparison_summary.csv',index=False,lineterminator='\n',float_format='%.12g')
print(out.round(2).to_string(index=False))
print('max error',z.check_error.max())
