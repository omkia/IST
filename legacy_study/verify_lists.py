"""Verify list cutoffs and predicted coverage independently against verify.py's original CSV event tables."""
from pathlib import Path
import os,duckdb,numpy as np,pandas as pd
os.chdir(Path(__file__).resolve().parents[1])
d=Path('analysis/cache/legacy/check')
o=Path('legacy_study/results')
db=duckdb.connect(str(d/'direct.db'),read_only=True,config={'threads':4,'memory_limit':'4GB','temp_directory':str(d/'spill')})
q=db.execute
scores=pd.read_csv(o/'lists.csv')
out=[]
for y in range(2015,2024):
    # All published cutoffs exceed zero. Reconstruct only positive prior observations and check above/tied counts.
    q(f"""create or replace temp table z as with vote_counts as
        (select id,u,countif(year(vd)={y-1}) history,countif(year(vd)={y}) target from av
         where vd>='{y-1}-01-01' and vd<'{y+1}-01-01' and k=2 and dt<'{y-1}-01-01' and u>0
         group by id,u having history>0),
        recent as (select distinct u from p where dt>='{y-1}-01-01' and dt<'{y}-01-01' and kind in (1,2) and u>0)
        select history,target,recent.u is not null posted from vote_counts left join recent using(u)""")
    for x in scores[scores.y==y].itertuples():
        assert x.cutoff>0
        test=q(f"""with r as (select history,target,posted,rank() over(order by history desc) first_rank,
               count(*) over(partition by history) peers from z where {'posted' if x.policy=='posted' else 'true'}),
               w as (select *,least(1.,({x.budget}+1-first_rank)/peers) weight from r where first_rank<={x.budget})
               select min(history),sum(weight),sum(weight*target),sum(weight*(target>0)::int),
               sum(weight*(not posted)::int),sum(weight*history) from w""").fetchone()
        ref=np.array([x.cutoff,x.budget,x.votes,x.positive,x.gap_slots,x.prior])
        assert np.allclose(test,ref,rtol=0,atol=.0002),(test,ref)
        out.append([y,x.policy,x.budget,int(test[0]),round(test[2],4),round(test[3],4),'pass'])
    print(y,'verified',flush=True)
pd.DataFrame(out,columns='y policy budget cutoff upvotes positive status'.split()).to_csv(o/'list_check.csv',index=False,lineterminator='\n')
