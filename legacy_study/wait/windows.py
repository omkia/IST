"""Independent event reconstruction using column joins, literal binary attributes and inclusive date masks.
Run after extract.py with SOURCE SITE [SITE ...]. Also reports a retrospective check for ongoing discussions.
"""
import re,html,sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parent
def replay(root,site):
    def generate(kind):
        fields=re.compile(br' (Id|PostTypeId|OwnerUserId|PostId|UserId|CreationDate|Text)="([^"]*)"')
        with open(root/site/(kind+'.xml'),'rb') as f:
            for buf in f:
                if b'<row ' not in buf:continue
                if kind=='PostHistory' and b'PostHistoryTypeId="5"' not in buf:continue
                k=dict(fields.findall(buf))
                if kind=='Posts':
                    if k[b'PostTypeId']!=b'2':continue
                    yield int(k[b'Id']),int(k.get(b'OwnerUserId',0)),k[b'CreationDate'].decode()
                else:
                    yield int(k[b'PostId']),int(k.get(b'UserId',0)),k[b'CreationDate'].decode(),int(k[b'Id']),int(kind=='Comments' and '?' in html.unescape(k[b'Text'].decode()))
    p=pd.DataFrame(generate('Posts'),columns=['a','u','born'])
    p=p[p.u>0].copy()
    p['born']=pd.to_datetime(p.born,format='ISO8601')
    def events(kind):
        a=pd.DataFrame(generate(kind),columns=['a','w','when','id','mark'])
        a['when']=pd.to_datetime(a.when,format='ISO8601')
        return a.merge(p,on='a')
    c=events('Comments')
    h=events('PostHistory')
    f=c[(c.w>0)&(c.w!=c.u)&(c.mark==1)&((c.when-c.born)>=pd.Timedelta(days=365))&c.when.dt.year.between(2017,2023)]
    y=f.sort_values(['when','id']).drop_duplicates('a')[['a','when']].rename(columns={'when':'prompt'}).set_index('a')
    y['year']=y.prompt.dt.year
    for df,key in [(c,'c'),(h,'e')]:
        v=df[df.u==df.w].join(y,on='a',how='inner')
        delta=(v.when-v.prompt).dt.total_seconds()
        y[key+'after']=delta.where(delta>0).groupby(v.a).min()
        y[key+'prior']=(-delta).where(delta<0).groupby(v.a).min()
    delay=y[['cafter','eafter']].min(axis=1)
    y['prior7']=y[['cprior','eprior']].min(axis=1).le(604800).astype(int)
    for d in [1,7,30]:y['action'+str(d)]=delay.le(d*86400).astype(int)
    y['comment7']=y.cafter.le(604800).astype(int)
    y['edit7']=y.eafter.le(604800).astype(int)
    # Construct indicators on each link, then check their full joint distribution by year.
    y['minutes']=np.ceil(delay.fillna(30*86400)/60).clip(upper=43200).astype(int)
    cols=['year','action1','action7','action30','comment7','edit7','minutes']
    orig=pd.read_csv(ROOT/'data'/(site+'.csv'))
    def order(x):return sorted(x[cols].itertuples(index=False,name=None))
    assert order(y)==order(orig),site
    y['both']=y.prior7*y.action7
    y['single']=y.action7*(1-y.prior7)
    o=y.groupby('year').agg(n=('action7','size'),before=('prior7','sum'),after=('action7','sum'),both=('both','sum'),after_only=('single','sum')).reset_index()
    o.to_csv(ROOT/'data'/(site+'_windows.csv'),index=False,lineterminator='\n')
    print(site,len(y),'joint outcome reconstruction passed',flush=True)
if __name__=='__main__':
    for s in sys.argv[2:]:replay(Path(sys.argv[1]),s)
