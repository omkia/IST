"""Independent check from the alternate date-based vote and post database. Match every eligible citation."""
import duckdb,pandas as pd,os,numpy as np,json
from pathlib import Path
D=Path(__file__).resolve().parent
os.chdir(D.parents[1])
p=Path('analysis/cache/legacy/field')
z=pd.read_csv(p/'linked.csv')
db=duckdb.connect(str(p.parent/'check/direct.db'),read_only=True,config={'threads':4,'memory_limit':'3GB'})
a=z[['aid','year']].drop_duplicates()
db.register('cites',a)
k=db.execute("""with q as (select aid,c.year yr,u from cites c join p on p.id=c.aid where kind=2 and u>0 and year(dt)<c.year-1),
v0 as (select q.aid,q.yr,count(*) score from q join v on v.id=q.aid and year(v.vd)=q.yr-1 where v.k=2 group by 1,2),
post as (select distinct aid,yr from q join p on q.u=p.u and year(p.dt)=q.yr-1 and kind in (1,2))
select q.aid,q.yr as year,coalesce(v0.score,0) score,post.yr is not null active from q left join v0 using(aid,yr) left join post using(aid,yr)""").df()
assert len(k)==len(a)
j=z.merge(k,on=['aid','year'],validate='m:1')
assert len(j)==len(z) and (j.active==j.posted).all() and (j.score==j.prior_votes).all()
cm=pd.read_csv(p/'integrations.csv')
delay=(pd.to_datetime(cm.merged,utc=True,format='mixed')-pd.to_datetime(cm.committed,utc=True,format='mixed')).dt.total_seconds()
assert cm.parents.eq(2).all() and delay.between(0,30).all()
items=pd.read_csv(p/'jira_issues.csv')
assert not items.duplicated(['repo','key']).any()
print('Validated',len(j),'items in',len(k),'distinct answer-years and',len(cm),'two-parent commits')
print('Jira archive',len(items),'rows in',items.repo.nunique(),'sources')
z['delayed']=z.days<0
z['confirmed']=z.source.eq('mr')&z.done
report={'archive_rows':len(items),'archive_repositories':items.repo.nunique(),'double_checked_answer_years':len(k),'checked_items':len(j),'commits':len(cm),'within_30s':int(delay.between(0,30).sum())}
pd.DataFrame([report]).to_csv(D/'results/verification.csv',index=False,lineterminator='\n')
