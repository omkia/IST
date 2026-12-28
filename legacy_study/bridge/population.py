"""Requires the same local April 2024 archive and private case key as draw_review.py."""
from pathlib import Path
import numpy as np,pandas as pd,duckdb,re
from reading import worked,difficulty,narrow
C=Path("analysis/cache/legacy/bridge")
O=Path(__file__).parent/'data'
O.mkdir(exist_ok=True)
D=duckdb.connect(config={'threads':5,'memory_limit':'3GB'})
T=D.sql("""select aid,pu as score,(bits & (1::bigint <<14))>0 posted from 'analysis/cache/legacy/v2022.parquet'
join 'analysis/cache/legacy/answers.parquet' using(aid) where born<'2022-01-01' and uid>0 and pu>=30 order by aid""").df()
T['tie']=np.random.default_rng(np.random.SeedSequence(20261228).spawn(4)[0]).random(len(T))
T=T.sort_values(['score','tie','aid'],ascending=[False,True,True])
a=set(T.head(10000).aid)
b=set(T[T.posted].head(10000).aid)
assert len(a&b)==4813
F=pd.DataFrame([(i,g) for ids,g in [(a&b,'shared'),(a-b,'unrestricted_only'),(b-a,'restricted_only')] for i in sorted(ids)],columns=['aid','stratum'])
D.register('inventory',F)
x=D.sql("""with h as (select aid,stratum,owner_user_id owner,parent_id from inventory join 'analysis/cache/posts.parquet' on aid=post_id)
select h.*,q.owner_user_id asker,coalesce(q.accepted_answer_id=aid,false) same,
 v.n,v.day1,coalesce(v.pos,0) pos,coalesce(v.neg,0) neg from h join 'analysis/cache/posts.parquet' q on q.post_id=h.parent_id
left join (select post_id,countif(vote_type_id=1) n,min(creation_date) filter(vote_type_id=1) day1,
 countif(vote_type_id=2 and year(creation_date)=2023) pos,countif(vote_type_id=3 and year(creation_date)=2023) neg
 from 'analysis/cache/votes.parquet' where vote_type_id in (1,2,3) and post_id in (select aid from inventory) group by post_id) v on v.post_id=h.aid""").df()
assert len(x)==15187 and x.aid.is_unique
x['dated']=x.same&(x.n==1)&(x.day1<'2024-01-01')
x['known']=(x.asker>0).fillna(False)
x['selfmade']=(x.owner==x.asker).fillna(False)
x['chosen']=x.dated&x.known&~x.selfmade
x['earlier']=x.chosen&(x.day1<'2023-01-01')
x['any_up']=x.pos>0
x['any_down']=x.neg>0
x['both']=x.any_up&x.any_down
x['count']=1
x['dated_self']=x.selfmade&x.dated
x['dated_unknown']=~x.known&x.dated
x.to_csv(C/'frame.csv',index=False)
K=pd.read_csv(C.parent/'review/private_decisions.csv')
K['aid']=K.coordinator_link.str.split('/').str[-1].astype(int)
K=K[['aid','synthesis','stratum']]
H=x.merge(K,on=['aid','stratum'],validate='1:1')
assert len(H)==180
ch=pd.read_csv(C/'choices.csv')
assert set(ch.aid)==set(H.aid) and (ch.set_index('aid').same==H.set_index('aid').same.reindex(ch.aid)).all()
assert H.chosen.sum()==96
def save(df,n):
    df.to_csv(O/(n+'.csv'),index=False,lineterminator='\n')
cols="count same dated dated_self dated_unknown chosen earlier pos neg any_up any_down both".split()
r=[]
for k,y in [('inventory',x),('sample',H)]:
    z=y.groupby('stratum')[cols].sum().astype(int).reset_index()
    z.insert(0,'set',k);r.append(z)
    print(z.to_string(index=False))
save(pd.concat(r),'inventory')
v=pd.read_csv(C/'allcomments.csv')
v["candidate"]=(v.serial>0)&v.body.str.contains(narrow,case=False,regex=True,na=False)
assert not ((v.serial.isin(worked|difficulty))&~v.candidate).any()
v['benefit']=v.serial.isin(worked)
v['problem']=v.serial.isin(difficulty)
v['mixed']=v.benefit&v.problem
v['all_comments']=1
v['reports']=v.benefit|v.problem
v['unclear']=v.candidate&~v.reports
vs='all_comments outsider screen_out candidate benefit problem mixed unclear reports'.split()
v['screen_out']=v.outsider*v.screen
save(v.groupby('early')[vs].sum().reset_index(),'funnel')
r=[]
for date,rows in [('through_2023',v[v.early==1]),('2024_25',v[v.early==0]),('through_2025',v),('unedited',v[v.edited==0])]:
    c=rows.groupby('aid')[vs].max()
    y=H.merge(c,on='aid',how='left')
    for col in vs:y[col]=y[col].fillna(0).astype(int)
    y['contradictory']=y.benefit*y.problem
    y['either']=((y.chosen==1)|(y.reports==1)).astype(int)
    y['flag']=y.synthesis.map(lambda k:'other' if k in ['valid','limited'] else k)
    z=y.groupby(['stratum','flag'])[cols+vs+['contradictory','either']].sum().astype(int).reset_index()
    z.insert(0,'period',date)
    r.append(z)
    print(date,z.groupby('flag')[['count','chosen','any_up','any_down','outsider','benefit','problem','contradictory','reports','either']].sum().to_string())
save(pd.concat(r),'community')
print(pd.read_csv(O/'funnel.csv').to_string(index=False))
