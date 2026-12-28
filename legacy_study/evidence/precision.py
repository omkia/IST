"""Reduce Monte Carlo error in case-resampling intervals. Keep original results and validate each margin."""
import numpy as np,pandas as pd,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[2])
D=Path('legacy_study/evidence/results')
A=Path('legacy_study/audit/results')
x=pd.read_csv(D/'combined.csv')
prev=pd.read_csv(A/'joint_counts.csv')
keys=[k for k in prev.columns if k!='size']
assert prev.groupby(keys)['size'].sum().equals(x.groupby(keys)['size'].sum())
assert sum(x.caveat*x['size'])==5
assert x.loc[x.caveat==1,'synthesis'].eq('valid').all()
assert x.groupby('stratum')['size'].sum().eq(60).all()
M=1000000
R=np.random.default_rng(2026122812)
groups=['shared','unrestricted_only','restricted_only']
weights=np.array([4813,5187,5187])
methods=['status_a','status_b','synthesis','strict','broader','with_caveats','edited']
def matrix(t):
    flags=[];known=[]
    for name in methods:
        v=t['synthesis'] if name in ['broader','with_caveats'] else t[name]
        ok=~v.isin(['indeterminate','unavailable'])
        hit=v.eq(1) if name=='edited' else v.eq('incorrect')
        if name in ['broader','with_caveats']:hit |= v.eq('limited')
        if name=='with_caveats':hit |= t.caveat.eq(1)
        assert not (hit&~ok).any()
        flags.append(hit);known.append(ok)
    return np.array(flags+known).astype(np.int32).T
def measure(counts):
    a,b,c=counts
    def pct(z):
        f,n=np.split(z,2,axis=1)
        assert (n>0).all()
        return 100.*f/n
    return pct(a+b),pct(a+c)
sets=[x[x.stratum==g] for g in groups]
U,V=measure([w*t['size'].values[None,:]@matrix(t) for w,t in zip(weights,sets)])
diff=np.empty((M,len(methods)))
for j in range(0,M,10000):
    z=[w*(R.multinomial(60,t['size'].values/60,10000)@matrix(t)) for w,t in zip(weights,sets)]
    p,q=measure(z)
    diff[j:j+10000]=p-q
comp=pd.read_csv(A/'estimates.csv')
old=comp.iloc[[0,2,4,6,5,8]].difference.to_numpy()
assert np.allclose((U-V)[0,[0,1,2,3,4,6]],old)
assert np.allclose((U-V)[0,5],pd.read_csv(D/'sensitivity.csv').difference.iloc[-1])
t=pd.DataFrame(np.column_stack([U[0],V[0],U[0]-V[0],np.quantile(diff,[.025,.975],axis=0).T]),columns='unrestricted restricted difference low high'.split())
t.insert(0,'rule',methods)
t['interval_method']='paired bootstrap 1000000'
exact=pd.read_csv(A/'exact_edits.csv').iloc[0]
t.loc[6,['low','high']]=[exact.low,exact.high]
t.loc[6,'interval_method']='discrete convolution'
t.to_csv(D/'precise.csv',index=False,float_format='%.10g',lineterminator='\n')
print(t.round(3).to_string(index=False))
