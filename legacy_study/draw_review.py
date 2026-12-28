"""Local-only sample for prospective dual technical review. No ratings are inferred."""
from pathlib import Path
import os,duckdb,numpy as np,pandas as pd
os.chdir(Path(__file__).resolve().parents[1])
d=Path('analysis/cache/legacy')
o=Path('legacy_study/results')
db=duckdb.connect(str(d/'check/direct.db'),read_only=True,config={'threads':4,'memory_limit':'4GB'})
x=db.execute("""with h as (select id,u,count(*) as score from av where year(vd)=2022 and dt<'2022-01-01' and u>0
                and k=2 group by id,u having count(*)>=30),
                posters as (select distinct u from p where year(dt)=2022 and kind in (1,2) and u>0)
             select id,score,posters.u is not null posted from h left join posters using(u) order by id""").df()
assert x.id.is_unique
rng=[np.random.default_rng(s) for s in np.random.SeedSequence(20261228).spawn(4)]
x['tie']=rng[0].random(len(x))
x=x.sort_values(['score','tie','id'],ascending=[False,True,True])
a=x.head(10000);b=x[x.posted].head(10000)
assert len(a)==len(b)==10000 and a.score.min()==47 and b.score.min()==30
a=set(a.id);b=set(b.id)
rows=[];summary=[]
for label,ids in [('shared',a&b),('unrestricted_only',a-b),('restricted_only',b-a)]:
    sample=rng[0].choice(sorted(ids),60,replace=False)
    rows.extend((label,f'https://stackoverflow.com/a/{j}') for j in sample)
    summary.append([label,len(ids),len(sample),0])
assert len(set(v for _,v in rows))==180
key=pd.DataFrame(rows,columns=['stratum','coordinator_link']).iloc[rng[1].permutation(180)].reset_index(drop=True)
key.insert(0,'case',[f'R{i:03}' for i in range(1,181)])
dest=d/'review';j=1
while dest.exists():
    j+=1;dest=d/f'review_{j}'
dest.mkdir()
key.to_csv(dest/'coordinator_only.csv',index=False)
for i in [1,2]:
    rating=key[['case']].iloc[rng[i+1].permutation(180)].copy()
    for col in ['status','version','evidence','minutes','rationale']:rating[col]=''
    rating.to_csv(dest/f'rater_{i}.csv',index=False)
    assert set(rating.case)==set(key.case) and len(rating)==180
frame=pd.DataFrame(summary,columns=['stratum','frame','sample','ratings_at_draw'])
frame.to_csv(o/'audit_frame.csv',index=False,lineterminator='\n')
print(dest,frame.to_string(index=False),sep='\n')
