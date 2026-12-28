"""Aggregate frequencies of prior scores with zero and positive follow-up. No case links."""
import os,duckdb,pandas as pd
from pathlib import Path
D=Path(__file__).resolve().parent
os.chdir(D.parents[1])
p=Path('analysis/cache/legacy')
q=duckdb.connect(config={'threads':4,'memory_limit':'4GB'}).execute
t=[]
for site in ['stackoverflow','codereview','softwareengineering']:
    if site!='stackoverflow':
        f=p/'sites'/site
        q(f"""create or replace temp table a as select id,OwnerUserId u,year(dt) y,PostTypeId kind
            from '{f}/Posts.csv' where OwnerUserId>0 and PostTypeId in (1,2);
            create or replace temp table v as select PostId id,year(dt) y,count(*) n from '{f}/Votes.csv'
            where VoteTypeId=2 group by 1,2""")
    for y in range(2015 if site=='stackoverflow' else 2017,2024):
        if site=='stackoverflow':
            sql=f"""select (bits & {1<<(y-2009)})<>0 posted,coalesce(l.pu,0) score0,coalesce(b.pu,0) outcome
                from '{p}/answers.parquet' a left join '{p}/v{y-1}.parquet' l using(aid)
                left join '{p}/v{y}.parquet' b using(aid) where a.uid>0 and a.vintage<{y-1}"""
        else:
            sql=f"""select recent.u is not null posted,coalesce(l.n,0) score0,coalesce(b.n,0) outcome
                from a left join (select distinct u from a where y={y-1}) recent using(u)
                left join v l on l.id=a.id and l.y={y-1} left join v b on b.id=a.id and b.y={y}
                where a.kind=2 and a.y<{y-1}"""
        z=q(f"""with x as ({sql}) select '{site}' site,{y} yr,score0 as prior_votes,
            count(*) n,countif(posted) m,sum(outcome)::bigint u_votes,
            sum(if(posted,outcome,0))::bigint p_votes,
            countif(outcome>0) u_positive,countif(posted and outcome>0) p_positive
            from x group by score0 order by score0 desc""").df()
        print(site,y,z.n.sum(),z.m.sum(),flush=True)
        t.append(z)
(D/'results').mkdir(exist_ok=True)
pd.concat(t).to_csv(D/'results/scores.csv',index=False,lineterminator='\n')
