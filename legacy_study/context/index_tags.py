"""Build the tag index privately from April 2024 metadata, keeping no author identities."""
import sys,duckdb,time
from pathlib import Path
C=Path(sys.argv[1]).resolve()
b=Path(sys.argv[2]).resolve()
v=Path(sys.argv[3]).resolve()
C.mkdir(exist_ok=True,parents=True)
db=duckdb.connect(config={'threads':4,'memory_limit':'2700MB','temp_directory':str(C/'spill'),'preserve_insertion_order':False})
def sql(s):
    return db.execute(s.replace('{C}',C.as_posix()).replace('{b}',b.as_posix()).replace('{v}',v.as_posix()))
if not (C/'tagged.parquet').exists():
    sql("""COPY (
      WITH A AS (select post_id aid,parent_id from '{b}/posts.parquet' where post_type_id=2),
        Q AS (select post_id qid,lower(trim(tags,'|')) as tags from '{b}/posts.parquet' where post_type_id=1)
      select f.aid, f.recent score, f.posted, Q.tags
      from '{v}/frozen.parquet' f join A using(aid) left join Q on Q.qid=A.parent_id
      ) to '{C}/tagged.parquet' (format parquet,compression zstd)""")
check=sql("""select count(*),sum(posted),count(tags),max(length(tags)) from '{C}/tagged.parquet'""").fetchone()
print(check,flush=True)
assert check[:2]==(33948150,12828055)
if not (C/'tag_hist.parquet').exists():
    sql("""COPY (
      WITH z AS (select score,posted,unnest(list_distinct(string_split(tags,'|'))) term from '{C}/tagged.parquet')
      select term,score,count(*) as n,sum(posted)::bigint m from z
       where regexp_full_match(term,'[a-z0-9]{2,}') and regexp_matches(term,'[a-z]')
       group by 1,2
      ) to '{C}/tag_hist.parquet' (format parquet,compression zstd)""")
print(sql("""select count(*),count(distinct term),sum(n) from '{C}/tag_hist.parquet'""").fetchone())
