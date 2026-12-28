"""Post hoc checks on migration and sensitivity of external contrasts to a single thread."""
from pathlib import Path
import os,xml.etree.ElementTree as ET, duckdb,pandas as pd,csv
os.chdir(Path(__file__).resolve().parents[1])
d=Path('analysis/cache/legacy/sites')
o=Path('legacy_study/results')
db=duckdb.connect(config={'threads':3,'memory_limit':'3GB'})
q=db.execute
ext=pd.read_csv(o/'external.csv')
common=pd.read_csv(o/'common.csv')
rows=[]
for site in ['softwareengineering','codereview']:
    src=d/site
    dest=src/'threads.csv'
    if not dest.exists():
        with dest.with_suffix('.tmp').open('w',newline='') as h:
            w=csv.writer(h);w.writerow(['id','thread_id'])
            it=ET.iterparse(src/'Posts.xml',events=('start','end'))
            _,r=next(it)
            for ev,el in it:
                if ev=='end' and el.tag=='row':
                    if el.get('PostTypeId') in ('1','2'):
                        w.writerow([el.get('Id'),el.get('ParentId') or el.get('Id')])
                    r.clear()
        dest.with_suffix('.tmp').rename(dest)
    q(f"""create or replace table hist as select distinct PostId pid from '{src}/PostHistory.csv'
       where PostHistoryTypeId in (17,35,36);
       create or replace table thread as from '{src}/threads.csv';
       create or replace table tagged as select distinct t.thread_id from thread t join hist h on t.id=h.pid;
       create or replace table posts as select id,thread_id,PostTypeId k,OwnerUserId u,year(dt) birth
       from '{src}/Posts.csv' join thread using(id);
       create or replace table votes as select PostId aid,year(dt) y from '{src}/Votes.csv' where VoteTypeId=2;""")
    n=q('select count(*) from tagged').fetchone()[0]
    for clean in (0,1):
        q("create or replace table kept as from posts "+("anti join tagged using(thread_id)" if clean else ""))
        for y in (2017,2023):
            q(f"""create or replace table adata as with p as (select distinct u from kept where birth={y-1} and u>0),
                   s as (select aid,count(*) v from votes where y={y} group by aid)
                   select thread_id,k.u,coalesce(k.u>0,false) known,{y}-birth age,
                   known and p.u is null gap,coalesce(s.v,0) v
                   from kept k left join p on k.u=p.u left join s on k.id=s.aid where k.k=2 and birth<={y}""")
            up,sg,own,rec=q("""select sum(v),sum(if(age>=2 and gap,v,0)),count(distinct u) filter(where age>=2 and gap),
                   count(distinct u) filter(where age>=2 and gap and v>0) from adata""").fetchone()
            total,silent=q('select sum(v),sum(if(gap,v,0)) from adata where known and age between 2 and 5').fetchone()
            low,high,nt=q(f"""with c as (select thread_id,sum(v) w,sum(if(gap,v,0)) g from adata
              where known and age between 2 and 5 group by thread_id having w>0)
              select min(({silent}-g)/({total}-w)),max(({silent}-g)/({total}-w)),count(*) from c""").fetchone()
            if not clean:
                ref=ext[(ext.site==site)&(ext.y==y)].iloc[0]
                assert (up,sg,own,rec)==tuple(ref[['upvotes','silent_up','owners','recognized']])
                assert abs(100*silent/total-common[common.site==site]['base' if y==2017 else 'last'].item())<1.e-7
            rows.append(dict(site=site,excluded_marked=clean,flagged_threads=n,y=y,total=up,silent=sg,gap_pct=100*sg/up,
                eligible=own,recognized=rec,rec_pct=100*rec/own,fixed_votes=total,fixed_gap=silent,fixed_pct=100*silent/total,
                fixed_threads=nt,leave_one_min=100*low,leave_one_max=100*high))
a=pd.DataFrame(rows);a.to_csv(o/'migration.csv',index=False,float_format='%.10g',lineterminator='\n')
print(a.round(3).to_string(index=False))
