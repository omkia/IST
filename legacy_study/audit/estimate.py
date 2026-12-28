"""Replicate paired AI screening and follow-up estimates from the public grouped frequencies."""
import os,numpy as np,pandas as pd
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[2])
o=Path('legacy_study/audit/results')
def save(x,name):x.to_csv(o/(name+'.csv'),index=False,float_format='%.10g',lineterminator='\n')
labels=['valid','limited','incorrect','indeterminate','unavailable']
groups=['shared','unrestricted_only','restricted_only']
x=pd.read_csv(o/'joint_counts.csv').sort_values(['stratum','status_a','status_b','synthesis','edited','question_edited']).reset_index(drop=True)
assert x.groupby('stratum')['size'].sum().eq(60).all()
f=pd.read_csv('legacy_study/results/audit_frame.csv').set_index('stratum').loc[groups]
assert list(f.frame)==[4813,5187,5187] and list(f['sample'])==[60,60,60]
methods=['status_a','status_b','synthesis','strict']
for name in methods:assert x[name].isin(labels).all()
assert x.strict.eq(x.status_a.where(x.status_a==x.status_b,'indeterminate')).all()
rng=np.random.default_rng(2026122801)
B=20000
# A multinomial over identical signatures is equivalent to drawing 60 cases with replacement per stratum.
w=np.zeros((B+1,len(x)))
w[0]=x['size']
for g in groups:
    sel=(x.stratum==g).to_numpy()
    w[1:,sel]=rng.multinomial(60,x.loc[sel,'size'].to_numpy()/60,B)
assert np.all(w.sum(1)==180)
def interval(v):
    assert np.isfinite(v).all()
    return [v[0],*np.quantile(v[1:],[.025,.975])]
def tabulate(u,idx):
    return np.column_stack([u @ (idx==l).to_numpy(float) for l in labels])
def reliability(z):
    n=z.sum(1)
    agree=z @ (x.status_a==x.status_b).to_numpy(float)/n
    chance=(tabulate(z,x.status_a)*tabulate(z,x.status_b)).sum(1)/n**2
    assert (chance[0]<1)
    kappa=np.divide(agree-chance,1-chance,out=np.full_like(chance,np.nan),where=chance<1)
    return agree,kappa
agree,kap=reliability(w)
save(pd.DataFrame([['agreement_pct',*interval(100*agree)],['kappa',*interval(kap)]],
                  columns=['metric','point','lo','hi']),'reliability')
t=x.pivot_table(index='status_a',columns='status_b',values='size',aggfunc='sum',fill_value=0).reindex(index=labels,columns=labels,fill_value=0)
assert np.trace(t.values)==round(agree[0]*180)
chance_count=t.sum(axis=1).to_numpy()@t.sum(axis=0).to_numpy()
k0=(np.trace(t.values)*180-chance_count)/(180**2-chance_count)
assert np.isclose(k0,kap[0])
save(t.reset_index(),'confusion')
dist=[];scores=[];sensitivity=[]
for method in methods:
    for g in groups+['all']:
        h=x if g=='all' else x[x.stratum==g]
        dist.append([method,g,*h.groupby(method)['size'].sum().reindex(labels,fill_value=0)])
save(pd.DataFrame(dist,columns=['pass','stratum']+labels),'labels')
def analyze(method,outcome,flag,known):
    assert not (flag&~known).any()
    numer=[];denom=[];bounds=[]
    for group in groups:
        u=(x.stratum==group)
        size=f.loc[group,'frame']
        y=w @ (u&flag).to_numpy(float)*size/60
        z=w @ (u&known).to_numpy(float)*size/60
        numer.append(y);denom.append(z)
        bounds.append((y[0],y[0]+size-z[0]))
    p,q=[100*(numer[0]+numer[j])/(denom[0]+denom[j]) for j in (1,2)]
    scores.append([method,outcome,*interval(p),*interval(q),*interval(p-q)])
    # Shared cases cancel in the full denominator difference, including their unresolved members.
    (a,b),(c,d),(e,f1)=bounds
    sensitivity.append([method,outcome,(a+c)/100,(b+d)/100,(a+e)/100,(b+f1)/100,(c-f1)/100,(d-e)/100])
for method in methods:
    known=x[method].isin(labels[:3])
    for name,labs in [('incorrect',['incorrect']),('limited_or_incorrect',['incorrect','limited'])]:
        analyze(method,name,x[method].isin(labs),known)
for h in ['edited','question_edited']:
    analyze('follow_up',h,x[h]==1,x[h].isin([0,1]))
c=pd.DataFrame(scores,columns='pass outcome unrestricted u_low u_high restricted r_low r_high difference d_low d_high'.split())
save(c,'estimates')
save(pd.DataFrame(sensitivity,columns='pass outcome u_min u_max r_min r_max d_min d_max'.split()),'bounds')
ev=pd.read_csv(o/'evidence.csv')
assert ev['size'].sum()==180
print(pd.read_csv(o/'reliability.csv').round(3).to_string(index=False))
print(c.round(3).to_string(index=False))
print(pd.read_csv(o/'labels.csv').query("stratum=='all'").to_string(index=False))
