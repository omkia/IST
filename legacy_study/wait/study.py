"""Historic tests and explicitly hypothetical policy simulations. No human trial."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import rankdata
from itertools import product
D=Path(__file__).resolve().parent
B=5000
SITES=['softwareengineering','codereview','sqa','devops','dba']
METHODS=['constant','posted','recent','focal','cross']
DECISIONS=['now','always','if_posted']+METHODS[1:]
PARAMS=list(product([1,7,30],[0.,.25,.5,.75,1.],[.005,.02,.05,.1,.2]))
def save(name,rows):
    (D/'results').mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(D/'results'/(name+'.csv'),index=False,float_format='%.10g',lineterminator='\n')
def prepare():
    a=pd.concat([pd.read_csv(D/'data'/(site+'.csv')).assign(site=site) for site in SITES],ignore_index=True)
    a['who']=a.site+'-'+a.owner.astype(str)
    a['core']=a.site.isin(SITES[:2])
    a['constant']=0
    a['recent']=a.recency
    a['cross']=a.posted*6+a.recency*2+a.focal
    assert (a.focal.le(a.recency//2)).all()
    assert ((a.edit7|a.comment7)==a.action7).all()
    assert ((a.action1<=a.action7)&(a.action7<=a.action30)&(a.next7<=a.comment7)).all()
    for d in (1,7,30):a['days'+str(d)]=np.minimum(d,a.minutes.to_numpy()/1440)
    train=a[a.core & (a.year<=2020) & (a.embargo==0)].copy()
    a['unseen']=~a.who.isin(train.who)
    parts={'train':train,'validation':a[a.core&(a.year==2021)],'temporal':a[a.core&(a.year>=2022)],'transfer':a[~a.core&(a.year>=2022)]}
    return a,train,parts
def fit(train,m=20):
    maps={};rows=[]
    for d in [1,7,30]:
        y='action'+str(d);t='days'+str(d)
        for method in METHODS:
            z=train.groupby(method)[[y,t]].agg(['sum','count'])
            n=z[y]['count']
            p=(z[y]['sum']+m*train[y].mean())/(n+m)
            mu=(z[t]['sum']+m*train[t].mean())/(n+m)
            maps[method,d]=p,mu,train[y].mean(),train[t].mean()
            for g in n.index:
                rows.append(dict(horizon=d,method=method,cell=g,n=n[g],events=z.loc[g,(y,'sum')],pred=p[g],days=mu[g]))
    return maps,rows
def predict(z,maps,d):
    out={}
    for method in METHODS:
        p,mu,p0,t0=maps[method,d]
        out[method]=(z[method].map(p).fillna(p0).to_numpy(),z[method].map(mu).fillna(t0).to_numpy())
    return out
def rules(x,z,q,c):
    return {'now':np.zeros(len(z),bool),'always':np.ones(len(z),bool),'if_posted':z.posted.to_numpy()==1,
        **{v:q*x[v][0]>c*x[v][1] for v in METHODS[1:]}}
def bounds(z,vals,seed):
    # Resample site-specific owners, carrying all their test cases together.
    r=np.random.default_rng(seed)
    j,ids=pd.factorize(z.who,sort=True)
    a=np.bincount(j,weights=vals);n=np.bincount(j)
    sims=[]
    for start in range(0,B,100):
        v=r.integers(len(ids),size=(100,len(ids)))
        sims.extend(a[v].sum(axis=1)/n[v].sum(axis=1))
    return np.quantile(sims,[.025,.975])
def auc(y,p):
    r=rankdata(p);n=y.sum()
    return (r[y==1].sum()-n*(n+1)/2)/(n*(len(y)-n)) if 0<n<len(y) else np.nan
def empirical(a,tr,parts,maps):
    forecast=[];profiles=[];cal=[];contr=[];sensitivity=[]
    for label,z in list(parts.items())+[(s,a[(a.site==s)&(a.year>=2022)]) for s in SITES]:
        profiles.append(dict(frame=label,n=len(z),owners=z.who.nunique(),**{v:int(z[v].sum()) for v in ['posted','focal','action1','action7','action30','edit7','comment7','next7']}))
        if not len(z):continue
        y=z.action7.to_numpy();ps=predict(z,maps,7)
        for k,(p,t) in ps.items():
            forecast.append(dict(frame=label,method=k,n=len(z),events=y.sum(),rate=y.mean(),pred=p.mean(),brier=np.mean((p-y)**2),auc=auc(y,p),mae_days=np.mean(abs(t-z.days7))))
            for g,v in z.groupby(k):
                cal.append(dict(frame=label,method=k,cell=g,n=len(v),events=v.action7.sum(),observed=v.action7.mean(),p=p[(z[k]==g).to_numpy()][0]))
        if label not in ('temporal','transfer'):continue
        for other in ['constant','posted','recent','focal']:
            loss=(ps['cross'][0]-y)**2-(ps[other][0]-y)**2
            lo,hi=bounds(z,loss,32851)
            contr.append(dict(frame=label,contrast='cross-'+other,mean=loss.mean(),low=lo,high=hi))
        for sub,mask in [('all',np.ones(len(z),bool)),('wording',z.wording==1),('no_url_only',z.clean==1),('no_focal',z.focal==0),('unseen',z.unseen),('old3',z.old3==1),('no_post',z.posted==0),('posted',z.posted==1),('2022',z.year==2022),('2023',z.year==2023)]:
            v=z[mask]
            for endpoint in ['action7','edit7','next7','comment7']:
                if not len(v):continue
                b=v[endpoint].to_numpy()
                # For alternate events recompute training means on that exact endpoint.
                def loss(method):
                    f=tr.groupby(method)[endpoint].agg(['sum','count']);m=tr[endpoint].mean()
                    pred=v[method].map((f['sum']+20*m)/(f['count']+20)).fillna(m).to_numpy()
                    return ((pred-b)**2).mean()
                sensitivity.append(dict(frame=label,subset=sub,target=endpoint,n=len(v),events=b.sum(),base=loss('constant'),posted=loss('posted'),recent=loss('recent'),cross=loss('cross')))
    for name,r in zip(['profiles','forecast','calibration','contrasts','sensitivity'],[profiles,forecast,cal,contr,sensitivity]):save(name,r)
def scenarios(parts,maps):
    grid=[];mc=[];checks=[];summary=[];share=[]
    for f,seed in [('temporal',73111),('transfer',73112)]:
        z=parts[f]
        policies={d:predict(z,maps,d) for d in [1,7,30]}
        rng=np.random.default_rng(seed)
        # 60 equally likely parameter profiles. Exactly 10,000 independent case draws per profile.
        for d,q,c in PARAMS:
            hit=z['action'+str(d)].to_numpy()
            cost=c*z['days'+str(d)].to_numpy()
            choose=rules(policies[d],z,q,c)
            anchor=(d,q,c)==(7,.5,.02)
            for k,accept in choose.items():
                utility=accept*(q*hit-cost)
                grid.append(dict(frame=f,d=d,q=q,c=c,method=k,n=len(z),wait=int(accept.sum()),actions=int(hit[accept].sum()),days=z['days'+str(d)].to_numpy()[accept].sum(),value=utility.mean(),vs_fixed=utility.mean()-max(0,(q*hit-cost).mean())))
                if anchor:
                    for alt in ('now','always','if_posted','posted','recent'):
                        if k!='cross':continue
                        diff=(accept.astype(int)-choose[alt].astype(int))*(q*hit-cost)
                        lo,hi=bounds(z,diff,4423)
                        checks.append(dict(frame=f,contrast=k+'-'+alt,mean=diff.mean(),low=lo,high=hi))
                    late=accept & (z.posted.to_numpy()==0)
                    for a,b,label in [(0,0,'no_sufficiency'),(.5,.5,'reference'),(.75,.25,'advantage_active'),(.25,.75,'advantage_inactive'),(1,1,'perfect')]:
                        value=(a*hit[accept & ~late].sum()+b*hit[late].sum()-cost[accept].sum())/len(z)
                        share.append(dict(frame=f,method=k,scenario=label,value=value))
                    share.append(dict(frame=f,method=k,scenario='only_body_edit',value=(z.edit7.to_numpy()[accept].sum()-cost[accept].sum())/len(z)))
        g=pd.DataFrame([i for i in grid if i['frame']==f])
        for k in DECISIONS:
            a=g[g.method==k]
            summary.append(dict(frame=f,method=k,better=int((a.vs_fixed>1e-10).sum()),worse=int((a.vs_fixed< -1e-10).sum()),equal=int((abs(a.vs_fixed)<=1e-10).sum()),min_advantage=a.vs_fixed.min(),max_advantage=a.vs_fixed.max(),break_even_q=float(.02*a[(a.d==7)&(a.q==.5)&(a.c==.02)].days.iloc[0]/max(1,a[(a.d==7)&(a.q==.5)&(a.c==.02)].actions.iloc[0])) if k!='now' else np.nan))
        for adherence in [1.,.9,.7]:
            draws=[]
            for d,q,c in PARAMS:
                if q==0:continue
                n=10000
                j=rng.integers(len(z),size=n)
                helpful=(rng.random(n)<q)*z['action'+str(d)].to_numpy()[j]
                follows=rng.random(n)<adherence
                net=helpful-c*z['days'+str(d)].to_numpy()[j]
                choose=rules(policies[d],z,q,c)
                vals={k:choose[k][j]*follows*net for k in choose}
                vals.update({'cross-'+k:vals['cross']-vals[k] for k in ('posted','recent')})
                for k,v in vals.items():draws.append((k,v.mean(),v.var(ddof=1)/n))
            for k in [*DECISIONS,'cross-posted','cross-recent']:
                v=[r for r in draws if r[0]==k];assert len(v)==60
                def exact(m):return g[(g.method==m)&(g.q>0)].value.mean()*adherence
                truth=exact(k) if '-' not in k else exact('cross')-exact(k.split('-')[1])
                est=np.mean([r[1] for r in v])
                se=np.sqrt(sum(r[2] for r in v))/60
                assert abs(truth-est)<6*se+1e-12
                mc.append(dict(frame=f,adherence=adherence,method=k,draws=600000,simulated=est,mcse=se,exact=truth))
    for name,r in zip(['hypothetical_grid','simulation','paired','robustness','stress'],[grid,mc,checks,summary,share]):save(name,r)
if __name__=='__main__':
    a,tr,parts=prepare()
    maps,cells=fit(tr);save('model',cells)
    empirical(a,tr,parts,maps);scenarios(parts,maps)
    print('Traces',len(a),{s:len(z) for s,z in parts.items()})
