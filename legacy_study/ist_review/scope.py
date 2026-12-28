"""Include three nonresponsive cases as additional referral flags. Preserve the frozen primary decisions."""
from pathlib import Path
import pandas as pd,numpy as np
D=Path(__file__).resolve().parent
r=D/'results'
g=['shared','unrestricted_only','restricted_only']
a=pd.read_csv(r/'scope_counts.csv').pivot_table(index='stratum',columns='finding',values='size',aggfunc='sum',fill_value=0).loc[g]
b=pd.read_csv(D.parent/'evidence/results/source_counts.csv').pivot_table(index='stratum',columns='synthesis',values='n',aggfunc='sum',fill_value=0).loc[g]
assert a.sum(axis=1).eq(b.indeterminate).all() and b.sum(axis=1).eq(60).all()
assert a.different.sum()==3 and a.environment.sum()==5 and a.boundary.sum()==2
gen=np.random.default_rng(2026122817)
scale=np.array([4813,5187,5187])
flags=(b.limited+b.incorrect+a.different).values
known=(60-b.indeterminate+a.different).values
def pct(x,y,j):
    return 100*(scale[0]*x[0]+scale[j]*x[j])/(scale[0]*y[0]+scale[j]*y[j])
p,q=[pct(flags,known,i) for i in [1,2]]
d=[]
for j in range(100):
    v=np.stack([gen.multinomial(60,np.array([i,k-i,60-k])/60,10000) for i,k in zip(flags,known)])
    F=v[:,:,0];K=F+v[:,:,1]
    d.extend(pct(F,K,1)-pct(F,K,2))
low,high=np.quantile(d,[.025,.975])
print('added flags',list(flags),'denominators',list(known),p,q,p-q,low,high)
pd.DataFrame([[p,q,p-q,low,high]],columns='unrestricted restricted difference low high'.split()).to_csv(r/'scope_sensitivity.csv',index=False,lineterminator='\n',float_format='%.10g')
