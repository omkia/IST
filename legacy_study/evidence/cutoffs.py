"""Reconstruct prior-score blocks, retaining aggregate frequencies only."""
import os,duckdb,pandas as pd
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[2])
D=Path('analysis/cache/legacy')
q=duckdb.connect(config={'threads':4,'memory_limit':'3GB'}).execute
data=[]
for site in ('stackoverflow','codereview','softwareengineering'):
    if site=='stackoverflow':
        ref=pd.read_csv('legacy_study/results/lists.csv').rename(columns={'y':'year','policy':'rule'})
    else:
        ref=pd.read_csv('legacy_study/audit/results/site_lists.csv').query('site==@site')
        p=D/'sites'/site
        q(f"""create or replace temp table a as select id,OwnerUserId u,year(dt) y,PostTypeId kind
            from '{p}/Posts.csv' where OwnerUserId>0 and PostTypeId in (1,2);
            create or replace temp table v as select PostId id,year(dt) y,count(*) n from '{p}/Votes.csv'
            where VoteTypeId=2 group by 1,2""")
    for y,h in ref[ref.budget==1000].groupby('year'):
        low=int(h.cutoff.min())
        if site=='stackoverflow':
            assert low>0
            sql=f"""select a.aid, (bits & {1<<(int(y)-2009)})<>0 posted,l.pu prior_score,coalesce(v.pu,0) votes
                from '{D}/v{y-1}.parquet' l join '{D}/answers.parquet' a using(aid)
                left join '{D}/v{y}.parquet' v using(aid)
                where a.uid>0 and a.vintage<{y-1} and l.pu>={low}"""
        else:
            sql=f"""select a.id aid,p.u is not null posted,coalesce(l.n,0) prior_score,coalesce(t.n,0) votes
                from a left join (select distinct u from a where y={y-1}) p using(u)
                left join v l on l.id=a.id and l.y={y-1} left join v t on t.id=a.id and t.y={y}
                where a.kind=2 and a.y<{y-1} and coalesce(l.n,0)>={low}"""
        g=q(f"""with x as ({sql}) select '{site}' site,{y} as yr,posted,prior_score,votes,count(*) n
            from x group by all order by posted,prior_score desc,votes""").df()
        for r in h.itertuples():
            take=g if r.rule=='all' else g[g.posted]
            fixed=take[take.prior_score>r.cutoff]
            tie=take[take.prior_score==r.cutoff]
            data.append([site,y,r.rule,int(r.cutoff),int(fixed.n.sum()),int((fixed.votes*fixed.n).sum()),-1,-1,0])
            for t in tie.itertuples():
                data.append([site,y,r.rule,int(r.cutoff),0,0,int(t.posted),int(t.votes),int(t.n)])
out=pd.DataFrame(data,columns='site year rule cutoff fixed_count fixed_votes posted votes count'.split())
out.to_csv('legacy_study/evidence/results/tie_inputs.csv',index=False,lineterminator='\n')
