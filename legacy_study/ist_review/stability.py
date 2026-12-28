"""Post hoc influence analysis for vote coverage. Each deletion drops the same calendar year for both budgets."""
from pathlib import Path
import pandas as pd,numpy as np
r=Path(__file__).resolve().parent/'results'
x=pd.read_csv(r/'comparisons.csv').query("outcome=='votes'")
rows=[]
for (site,b),g in x.groupby(['site','budget']):
    for base in 'URS':
        p=g.P.to_numpy()
        v=g[base].to_numpy()
        pooled=100*(1-p.sum()/v.sum())
        common=100*(1-g.loc[g.year>=2017,'P'].sum()/g.loc[g.year>=2017,base].sum())
        annual=100*(1-p/v)
        omit=100*(1-(p.sum()-p)/(v.sum()-v))
        assert len(omit)==(9 if site=='stackoverflow' else 7)
        for i,y in enumerate(g.year):rows.append([site,b,base,y,pooled,common,annual.mean(),annual[i],omit[i]])
q=pd.DataFrame(rows,columns='site budget benchmark year pooled common equal_year annual omit'.split())
assert len(q)==138 and q[q.benchmark=='U'].omit.min()>0
q.to_csv(r/'influence.csv',index=False,lineterminator='\n',float_format='%.12g')
print(q.groupby(['site','budget','benchmark']).agg(pooled=('pooled','first'),common=('common','first'),mean=('equal_year','first'),low=('omit','min'),high=('omit','max')).round(3))
print(q[q.pooled*q.omit<0])
