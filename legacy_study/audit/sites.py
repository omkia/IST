"""Carry the two ranking rules into both additional archives, with edits as a separate outcome."""
import duckdb,pandas as pd,os,numpy as np
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[2])
o=Path('legacy_study/audit/results')
q=duckdb.connect(config={'threads':3}).execute
rows=[]
for site in ('softwareengineering','codereview'):
    p=Path('analysis/cache/legacy/sites')/site
    q(f"""create or replace table a as select id,OwnerUserId u,year(dt) y,PostTypeId kind
       from '{p}/Posts.csv' where OwnerUserId>0 and PostTypeId in(1,2);
       create or replace table v as select PostId id,year(dt) y,count(*) n from '{p}/Votes.csv'
       where VoteTypeId=2 group by 1,2;
       create or replace table e as select a.id,year(h.dt) y,1 edit,
       max(if(h.UserId>0 and h.UserId<>a.u,1,0)) other_editor from '{p}/PostHistory.csv' h join a on h.PostId=a.id
       where PostHistoryTypeId between 4 and 9 and a.kind=2 group by 1,2""")
    for y in range(2017,2024):
        q(f"""create or replace table stock as select a.id,b.u is not null posted,coalesce(l.n,0) prior_votes,
             coalesce(c.n,0) upvotes,coalesce(e.edit,0) edited,coalesce(e.other_editor,0) other_editor
             from a left join (select distinct u from a where y={y-1}) b using(u)
             left join v l on l.id=a.id and l.y={y-1} left join v c on c.id=a.id and c.y={y}
             left join e on e.id=a.id and e.y={y} where a.kind=2 and a.y<{y-1}""")
        assert q('select count(*)=count(distinct id) from stock').fetchone()[0]
        for rule in ['all','posted']:
            cond='true' if rule=='all' else 'posted'
            t=q(f"""select prior_votes,count(*) n,sum(upvotes) upvotes,sum(edited) edited,
              sum(other_editor) other_editor from stock where {cond} group by 1 order by 1 desc""").df()
            for k in (100,1000):
                r=t[t.n.cumsum()-t.n<k].copy()
                frac=((k-r.n.cumsum()+r.n)/r.n).clip(upper=1)
                metrics=['upvotes','edited','other_editor']
                z=[(r[m]*frac).sum() for m in metrics]
                assert np.isclose(sum(frac*r.n),k) and z[2]<=z[1]+1e-8
                alt=q(f"""with g as (select *,rank() over(order by prior_votes desc) r,count(*) over(partition by prior_votes) ties
                    from stock where {cond}), h as (select *,least(1.,({k}+1-r)/ties) w from g where r<={k})
                    select sum(w*upvotes),sum(w*edited),sum(w*other_editor) from h""").fetchone()
                assert np.allclose(z,alt,atol=1.e-7,rtol=0)
                rows.append([site,y,k,rule,t.n.sum(),r.prior_votes.iloc[-1],frac.iloc[-1],*z])
x=pd.DataFrame(rows,columns='site year budget rule eligible cutoff tie_fraction upvotes edited other_editor'.split())
x.to_csv(o/'site_lists.csv',index=False,float_format='%.10g',lineterminator='\n')
a=x[x.rule=='all'].merge(x[x.rule=='posted'],on=['site','year','budget'],suffixes=('_all','_posted'))
summary=[]
for (site,k),group in a.groupby(['site','budget']):
    for field in metrics:
        u,h=(group[field+'_'+col] for col in ['all','posted'])
        summary.append([site,k,field,sum(u),sum(h),sum(u-h),100*(1-sum(h)/sum(u)),sum(u>h+1e-7),sum(u<h-1e-7)])
s=pd.DataFrame(summary,columns='site budget target all_owners recent_post difference loss_pct all_higher posted_higher'.split())
s.to_csv(o/'site_summary.csv',index=False,float_format='%.10g',lineterminator='\n')
print(s.round(2).to_string(index=False))
