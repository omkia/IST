"""Reconstruct calendar-year vote ledgers using prior posting years only. Python 3, DuckDB."""
from pathlib import Path
import time,os,sys,duckdb
base=Path(__file__).resolve().parents[1]
os.chdir(base)
d=Path('analysis/cache/legacy')
o=base/'legacy_study/results'
for p in (d,o):p.mkdir(parents=True,exist_ok=True)
db=duckdb.connect(config={'threads':4,'memory_limit':'4GB','preserve_insertion_order':False,'temp_directory':str(d/'spill')})
q=db.execute
start=time.time()
def log(*a):print(round(time.time()-start),*a,flush=True)
q("create view posts as select * from 'analysis/cache/posts.parquet'")
q("create view votes as select * from 'analysis/cache/votes.parquet'")
def copy(query,path):
    q(f"copy ({query}) to '{path.as_posix()}' (format parquet,compression zstd)")
def build():
    log('mapping authors')
    q("""create table active as select owner_user_id uid,bit_or(1<<(year(creation_date)::int-2008)) as bits
        from posts where post_type_id in(1,2) and owner_user_id>0 group by 1""")
    copy("""select post_id aid,coalesce(uid,0) uid,creation_date::date born,year(creation_date)::int vintage,coalesce(bits,0) bits
        from posts left join active on owner_user_id=uid where post_type_id=2""",d/'answers.parquet')
    q('drop table active')
    assert q(f"select count(*),countif(uid>0 and (bits & (1<<(vintage-2008)))=0) from '{d}/answers.parquet'").fetchone()==(35603624,0)
    log('calendar vote counts')
    # Split the largest table into two-year batches so no materialized user-by-day cross product is needed.
    for y in range(2014,2024,2):
        for yr in [y,y+1]:
            copy(f"""select post_id aid,countif(vote_type_id=2)::int pu,countif(vote_type_id=3)::int pd,
              min(creation_date)::date first_day
              from votes where creation_date>='{yr}-01-01' and creation_date<'{yr+1}-01-01'
              and vote_type_id in(2,3) group by post_id""",d/f'v{yr}.parquet')
            log('counted',yr)
def annual(y):
    bit=1<<(y-2008)
    q(f"""create or replace temp table obs as select a.*,
        (a.uid>0 and (bits & {bit//2})=0) silent,(a.uid>0 and (bits & {bit*3//4})=0) two,
        (bits & {bit})<>0 returns_y,coalesce(v.pu,0) pu,coalesce(v.pd,0) pd,first_day
        from '{d}/answers.parquet' a left join '{d}/v{y}.parquet' v using(aid) where vintage<={y}""")
    bad=q("select count(*) from obs where first_day<born").fetchone()[0]
    if bad:
        q(f"""create temp table fixed as select aid,countif(vote_type_id=2)::int u,countif(vote_type_id=3)::int dn
           from votes join (select aid,born from obs where first_day<born) b on post_id=aid
           where creation_date>=born and creation_date>='{y}-01-01' and creation_date<'{y+1}-01-01' and vote_type_id in(2,3)
           group by aid""")
        q("""update obs set pu=0,pd=0 where first_day<born;
             update obs set pu=u,pd=dn from fixed f where obs.aid=f.aid; drop table fixed""")
    q(f"""create or replace temp table stats as select {y} y,{y}-vintage as age,
        case when uid=0 then 'unknown' when silent then 'silent' else 'active' end as state,
        count(*) answers,sum(pu) upvotes,sum(pd) downvotes,countif(pu>0) recognized,
        sum(if(two,pu,0)) two_year,sum(if(silent and not returns_y,pu,0)) continued,
        sum(if(two and not returns_y,pu,0)) continued_two
        from obs group by 1,2,3""")
    copy('select * from stats order by age,state',d/f'stats{y}.parquet')
    copy(f"""select uid,silent,two,returns_y,count(*)::int legacy,sum(pu)::int upvotes,sum(pd)::int downvotes,
         countif(pu>0)::int recognized from obs where vintage<{y-1} and uid>0 group by 1,2,3,4""",d/f'owners{y}.parquet')
    q('drop table obs')
    log('built',y,'answers with negative date corrected',bad)
def output():
    def write(sql,name):
        q(f"copy ({sql}) to '{(o/(name+'.csv')).as_posix()}' (header,delimiter ',')")
    q(f"create or replace view v as from '{d}/stats*.parquet'")
    write("""select * from v order by y,age,state""",'vintages')
    write("""select y,sum(upvotes) upvotes,sum(downvotes) downvotes,
        sum(if(age=0,upvotes,0)) current_year,sum(if(age=1,upvotes,0)) previous_year,
        sum(if(age>=2,upvotes,0)) old_up,sum(if(age>=2 and state='unknown',upvotes,0)) unknown_up,
        sum(if(age>=2 and state='active',upvotes,0)) active_up,
        sum(if(age>=2 and state='silent',upvotes,0)) silent_up,
        sum(if(age>=2 and state='silent',downvotes,0)) silent_down,
        sum(if(age>=2,two_year,0)) silent2_up,sum(if(age>=2,continued,0)) continued_up,
        sum(if(age>=2,continued_two,0)) continued2_up,
        sum(if(age>=2,recognized,0)) recognized_old,sum(if(age>=2 and state='silent',recognized,0)) recognized_silent
        from v group by y order by y""",'ledger')
    rows=[];dist=[];tops=[]
    for y in range(2014,2024):
        path=d/f'owners{y}.parquet'
        rows+=q(f"""select {y},silent,returns_y,upvotes>0,count(*),sum(legacy),sum(upvotes),sum(downvotes),sum(recognized)
        from '{path}' group by 2,3,4 order by 2,3,4""").fetchall()
        dist+=q(f"""select {y},case when legacy=1 then 1 when legacy<10 then 2 when legacy<100 then 3 else 4 end,
           count(*),countif(upvotes>0),countif(returns_y),countif(upvotes>0 and not returns_y),sum(legacy),sum(upvotes),
           sum(if(not returns_y,upvotes,0)) from '{path}' where silent group by 2 order by 2""").fetchall()
        tops+=q(f"""with r as (select *,row_number() over(order by upvotes desc,uid) i,count(*) over() n from '{path}'
              where silent and upvotes>0)
              select {y},max(n),ceil(max(n)/100)::int,sum(if(i<=ceil(n/100),upvotes,0)),sum(upvotes),median(legacy),median(upvotes)
              from r""").fetchall()
    import csv
    for name,data,header in [('authors',rows,'y,silent,returning,recognized,owners,answers,upvotes,downvotes,recognized_answers'),
        ('portfolio',dist,'y,bin,owners,recognized,returning,recognized_no_return,answers,upvotes,continued_up'),
        ('concentration',tops,'y,recognized_silent,top_n,top_upvotes,silent_upvotes,median_answers,median_upvotes')]:
        with (o/(name+'.csv')).open('w',encoding='utf8',newline='') as h:
            w=csv.writer(h,lineterminator='\n');w.writerow(header.split(','));w.writerows(data)
    log('completed')
if __name__=='__main__':
    if '--reuse' not in sys.argv:build()
    if '--summaries' not in sys.argv:
        for y in range(2014,2024):annual(y)
    output()
