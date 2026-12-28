"""Recreate the frozen list from the April 2024 posts and votes Parquet files. Files in CACHE remain private."""
from pathlib import Path
import duckdb,sys,csv
base=Path(sys.argv[1]).resolve().as_posix().replace("'","''")
cache=Path(sys.argv[2])
cache.mkdir(exist_ok=True,parents=True)
dst=Path(__file__).resolve().parent/'data'
dst.mkdir(exist_ok=True)
db=duckdb.connect(config={'threads':4,'memory_limit':'4GB','preserve_insertion_order':False,'temp_directory':str(cache/'spill')})
q=db.execute
q(f"create view posts as select * from '{base}/posts.parquet'")
q(f"create view votes as select * from '{base}/votes.parquet'")
assert q("select count(*) from posts").fetchone()[0]==59705427
assert q("select count(*) from votes").fetchone()[0]==238984011
q("""create table eligible as select post_id aid,creation_date::date born, (a.owner is not null)::int posted
 from posts left join (select distinct owner_user_id as owner from posts
 where owner_user_id>0 and post_type_id in (1,2) and year(creation_date)=2023) a
 on a.owner=posts.owner_user_id
 where posts.post_type_id=2 and posts.creation_date<date '2023-01-01' and posts.owner_user_id>0""")
print('eligible, posted',q('select count(*),sum(posted) from eligible').fetchone(),flush=True)
q("""create table totals as select post_id aid, count(*)::int lifetime,
  countif(creation_date>=date '2023-01-01')::int recent,min(creation_date)::date firstvote
  from votes where creation_date < date '2024-01-01' and vote_type_id=2 group by post_id""")
q("""create table scores as select e.aid,e.posted,coalesce(t.recent,0) recent,coalesce(t.lifetime,0) lifetime,
t.firstvote<e.born as bad from eligible e left join totals t using(aid)""")
bad=q('select count(*) from scores where bad').fetchone()[0]
print('Answers with a vote before creation',bad,flush=True)
if bad:
    q("""create table invalid as select e.aid,count(*) excess from votes v join
        (select aid,born from eligible semi join (select aid from scores where bad) using(aid)) e
        on v.post_id=e.aid where v.vote_type_id=2 and v.creation_date<e.born group by 1""")
    print('Removed earlier votes',q('select sum(excess) from invalid').fetchone()[0],flush=True)
    q("update scores set lifetime=lifetime-excess from invalid where invalid.aid=scores.aid")
assert not q("select count(*) from scores where recent>lifetime").fetchone()[0]
print('sum recent, lifetime',q('select sum(recent),sum(lifetime) from scores').fetchone(),flush=True)
path=(cache/'frozen.parquet').resolve().as_posix().replace("'","''")
q(f"copy (select aid,posted,recent,lifetime from scores) to '{path}' (format parquet,compression zstd)")
with (dst/'histogram.csv').open('w',newline='',encoding='utf-8') as fp:
    w=csv.writer(fp,lineterminator='\n');w.writerow(['horizon','score','full','posted'])
    for h in ('recent','lifetime'):
        for score,n,m in q(f"select {h},count(*),sum(posted) from scores group by 1 order by 1 desc").fetchall():
            w.writerow([h,score,n,m])
print('done')
