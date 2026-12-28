"""Exact descriptive decompositions. Inputs are the five aggregate CSVs from build.py."""
from pathlib import Path
import pandas as pd,numpy as np
o=Path(__file__).parent/'results'
def get(n):return pd.read_csv(o/f'{n}.csv')
def save(x,n):x.to_csv(o/f'{n}.csv',index=False,float_format='%.10g',lineterminator='\n')
l=get('ledger');v=get('vintages');u=get('authors');p=get('portfolio');c=get('concentration')
assert (l.upvotes==l.old_up+l.previous_year+l.current_year).all()
assert (l.old_up==l.silent_up+l.active_up+l.unknown_up).all()
assert ((l.continued2_up<=l.silent2_up)&(l.silent2_up<=l.silent_up)&(l.continued_up<=l.silent_up)).all()
assert (l.silent_up==c.silent_upvotes).all()
s=l[['y']].copy()
for col,num,den in [('gap',l.silent_up,l.upvotes),('bound',l.silent_up+l.unknown_up,l.upvotes),
                    ('no_return',l.continued_up,l.upvotes),('two',l.silent2_up,l.upvotes),
                    ('two_no_return',l.continued2_up,l.upvotes),('gap_down',l.silent_down,l.downvotes),
                    ('old',l.old_up,l.upvotes),('in_old',l.silent_up,l.old_up),
                    ('in_recognized_old',l.recognized_silent,l.recognized_old),
                    ('top_one',c.top_upvotes,c.silent_upvotes)]:
    s[col]=100*num/den
def total(tbl):return tbl.groupby('y').sum(numeric_only=True).reset_index(drop=True)
ps=total(p)
for k in ['owners','recognized','recognized_no_return','returning']:
    s[k]=ps[k]
s['rec_pct']=100*s.recognized/s.owners
s['rec_share']=100*s.recognized/total(u[u.recognized]).owners
s['return_pct']=100*s.returning/s.owners
s['rec_without_return_pct']=100*s.recognized_no_return/s.owners
assert (ps.recognized==c.recognized_silent).all() and (ps.upvotes==l.silent_up).all()
assert (ps.recognized_no_return==total(u[u.silent&u.recognized&~u.returning]).owners).all()
assert (ps.continued_up==l.continued_up).all()
p['rec_pct']=p.recognized*100/p.owners
p['return_pct']=100*p.returning/p.owners
p['credit_pct']=100*p.upvotes/p.groupby('y').upvotes.transform('sum')
save(p,'portfolios_expanded')
a=v[v.age.between(2,5)].pivot(index=['y','age'],columns='state',values=['answers','upvotes'])
a.columns=['_'.join(k) for k in a.columns]
a=a.reset_index()
a['known']=a.upvotes_active+a.upvotes_silent
a['all']=a.known+a.upvotes_unknown
a['w']=a['all']/a.groupby('y')['all'].transform('sum')
a['wk']=a.known/a.groupby('y').known.transform('sum')
a['r']=a.upvotes_silent/a['all']
a['rk']=a.upvotes_silent/a.known
a['alpha']=a.answers_silent/(a.answers_active+a.answers_silent)
a['gs']=a.upvotes_silent/a.answers_silent
a['ga']=a.upvotes_active/a.answers_active
a['rho']=a.gs/a.ga
def f(x,r):return x*r/(1-x+x*r)
assert np.allclose(f(a.alpha,a.rho),a.rk)
save(a,'age_rates')
s['restricted_total']=total(a)['all']
s['restricted_silent']=total(a).upvotes_silent
s['restricted']=100*s.restricted_silent/s.restricted_total
s['identified']=100*s.restricted_silent/total(a).known
s['fixed2014']=100*(a.r.to_numpy().reshape(-1,4)@a[a.y==2014].w.to_numpy())
save(s,'annual')
def split(x0,x1,y0,y1):
    return (x1-x0)*(y1+y0)/2,(y1-y0)*(x0+x1)/2
parts=[];rows=[]
for y0,y1 in [(2014,2023)]+[(yr,yr+1) for yr in range(2014,2023)]:
    b,e=[a[a.y==y].set_index('age') for y in [y0,y1]]
    t,z=[s[s.y==y].iloc[0] for y in (y0,y1)]
    old,inside=split(t.old,z.old,t.in_old/100,z.in_old/100)
    mix,within=split(b.w,e.w,b.r,e.r)
    mixk,wk=split(b.wk,e.wk,b.rk,e.rk)
    stock=(f(e.alpha,b.rho)-b.rk+e.rk-f(b.alpha,e.rho))/2
    rate=(f(b.alpha,e.rho)-b.rk+e.rk-f(e.alpha,b.rho))/2
    mw=(b.wk+e.wk)/2
    assert np.allclose(wk,(stock+rate)*mw)
    assert np.isclose(old+inside,z.gap-t.gap)
    assert np.isclose((mix+within).sum()*100,z.restricted-t.restricted)
    assert np.isclose((mixk+mw*(stock+rate)).sum()*100,z.identified-t.identified)
    parts.append(pd.DataFrame(dict(start=y0,end=y1,age=b.index,mix=100*mix,within=100*within,
      mix_known=100*mixk,stock=100*stock,rate=100*rate,weighted_stock=100*stock*mw,weighted_rate=100*rate*mw)))
    rows.append([y0,y1,z.gap-t.gap,old,inside,z.restricted-t.restricted,100*mix.sum(),100*within.sum(),
        z.identified-t.identified,100*mixk.sum(),100*(stock*mw).sum(),100*(rate*mw).sum()])
de=pd.DataFrame(rows,columns='start end total old_mix within_old restricted age_mix within_age identified mix_known stock_known intensity_known'.split())
save(de,'decomposition');save(pd.concat(parts),'decomposition_age')
print(s.iloc[[0,7,8,9]].round(3).T.to_string())
print(de.iloc[[0,-1]].round(4).to_string(index=False))
print(a[a.y.isin([2014,2023])].round(4).to_string(index=False))
print(s[['y','gap','restricted','fixed2014','rec_pct','rec_share','return_pct','top_one']].round(3).to_string(index=False))
print('Sum',l.sum().to_dict())
