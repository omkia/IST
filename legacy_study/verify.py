"""Independent implementation from the two input CSVs. No bit masks and no intermediate files from build.py."""
from pathlib import Path
import duckdb, os, numpy as np, pandas as pd, time
os.chdir(Path(__file__).resolve().parents[1])
t=time.time()
def log(*a):print(round(time.time()-t),*a,flush=True)
d=Path('analysis/cache/legacy/check')
d.mkdir(exist_ok=True,parents=True)
o=Path('legacy_study/results')
db=duckdb.connect(str(d/'direct.db'),config={'threads':5,'memory_limit':'5GB','temp_directory':str(d/'spill')})
q=db.execute
for name,source,cols,n in [('p','posts',"cast(post_id as int) id,post_type_id::int kind,owner_user_id::bigint u,cast(left(creation_date,10) as date) dt",59705427),
                          ('v','votes',"post_id::int id,vote_type_id::int k,cast(left(creation_date,10) as date) vd",238984011)]:
    log('Reading',source)
    q(f"""create or replace table {name} as select {cols} from read_csv('results/nnn/{source}.csv',header=true,all_varchar=true,strict_mode=true)""")
    assert q(f'select count(*) from {name}').fetchone()[0]==n
q("""create or replace table av as select id,k,vd,u,dt from v join p using(id)
    where kind=2 and k in(2,3) and vd>='2014-01-01'""")
checks=q("""select (select max(dt) from p) latest_post,(select max(vd) from v) latest_vote,
        countif(vd<dt) impossible,(select count(*)-count(distinct id) from p where kind=2) duplicate_answers,
        countif(vd=dt) same_day,count(*) joined from av""").df()
assert not checks.impossible.sum() and not checks.duplicate_answers.sum()
checks.to_csv(o/'dates.csv',index=False)
log(checks)
a=pd.read_csv(o/'ledger.csv').set_index('y')
aa=pd.read_csv(o/'authors.csv')
vv=pd.read_csv(o/'vintages.csv')
out=[];quarter=[]
for y in range(2014,2025):
    q(f"""create or replace temp table recent as select u,
        bool_or(year(dt)={y-1}) seen,bool_or(year(dt)={y-2}) earlier,bool_or(year(dt)={y}) returned
        from p where dt>='{y-2}-01-01' and dt<'{y+1}-01-01' and kind in (1,2) and u>0 group by u""")
    q(f"""create or replace temp table anyvote as select id,u,k,month(vd) m, {y}-year(dt) age,
          coalesce(u>0,false) known,coalesce(u>0,false) and not coalesce(seen,false) gap,
          coalesce(earlier,false) earlier,coalesce(returned,false) returned
          from av left join recent using(u) where vd>='{y}-01-01' and vd<'{y+1}-01-01'""")
    quarter.append(q(f"""select {y} y,count(*) upvotes,countif(age>=2) old_up,countif(age>=2 and gap) silent_up,
        countif(age>=2 and not known) unknown_up,countif(age>=2 and gap and not earlier) two_up,
        countif(age between 2 and 5) restricted,countif(age between 2 and 5 and gap) restricted_gap
        from anyvote where k=2 and m<=3""").fetchone())
    if y==2024:break
    z=q("""select countif(k=2),countif(k=3),countif(k=2 and age=0),countif(k=2 and age=1),
      countif(k=2 and age>=2),countif(k=2 and age>=2 and not known),
      countif(k=2 and age>=2 and known and not gap),countif(k=2 and age>=2 and gap),countif(k=3 and age>=2 and gap),
      countif(k=2 and age>=2 and gap and not earlier),countif(k=2 and age>=2 and gap and not returned),
      countif(k=2 and age>=2 and gap and not earlier and not returned),
      count(distinct id) filter(where k=2 and age>=2),count(distinct id) filter(where k=2 and age>=2 and gap)
      from anyvote""").fetchone()
    diff=np.max(abs(a.loc[y].values-np.array(z)))
    byage=q("""select age,case when not known then 'unknown' when gap then 'silent' else 'active' end as state,
       countif(k=2) upvotes,countif(k=3) downvotes,count(distinct id) filter(where k=2) recognized
       from anyvote group by 1,2 order by 1,2""").df()
    cols=['upvotes','downvotes','recognized']
    g=vv[vv.y==y].merge(byage,how='outer',on=['age','state'],validate='one_to_one').fillna(0)
    err=max((g[c+'_x']-g[c+'_y']).abs().max() for c in cols)
    people=q(f"""with h as (select u,count(*) n from p where kind=2 and u>0 and dt<'{y-1}-01-01' group by u),
       w as (select u,countif(k=2) v,countif(k=3) dn,count(distinct id) filter(where k=2) r
       from anyvote where known and age>=2 group by u)
       select not coalesce(seen,false) silent,coalesce(returned,false) as back,coalesce(v,0)>0 as rec,
       count(*),sum(n),sum(coalesce(v,0)),sum(coalesce(dn,0)),sum(coalesce(r,0))
       from h left join w using(u) left join recent using(u) group by 1,2,3 order by 1,2,3""").fetchall()
    auc=aa[aa.y==y].drop(columns='y')
    err2=abs(auc.astype('int64').values-np.array(people,dtype='int64')).max()
    log(y,diff,err,err2)
    assert diff==err==err2==0
    out.append([y,len(z),len(g)*3,len(people)*5,int(max(diff,err,err2))])
pd.DataFrame(out,columns='year ledger_checks vintage_checks owner_checks max_abs_error'.split()).to_csv(o/'verification.csv',index=False)
x=pd.DataFrame(quarter,columns='year upvotes old_up silent_up unknown_up two_up restricted restricted_gap'.split())
for num,den in [('silent_up','upvotes'),('two_up','upvotes'),('restricted_gap','restricted')]:
    x[num+'_pct']=x[num]*100/x[den]
x.to_csv(o/'jan_mar.csv',index=False,float_format='%.8f')
db.close()
log(x.round(3).to_string(index=False))
