"""Independent annual implementation for Code Review and Software Engineering. No user links between sites."""
from pathlib import Path
import duckdb,csv,os,sys,xml.etree.ElementTree as ET,numpy as np,pandas as pd
os.chdir(Path(__file__).resolve().parents[1])
d=Path('analysis/cache/legacy/sites')
o=Path('legacy_study/results')
db=duckdb.connect(config={'threads':4,'memory_limit':'3GB'})
q=db.execute
def parse(src):
    for stem,attr,tab in [('Posts','Id PostTypeId OwnerUserId','posts'),('Votes','Id VoteTypeId PostId','votes'),
            ('Comments','Id UserId PostId','comments'),('PostHistory','Id PostHistoryTypeId UserId PostId','edits')]:
        print(src.name,stem,flush=True)
        dst=src/(stem+'.csv')
        if not dst.exists():
            temp=src/(stem+'.tmp')
            names=attr.split()
            with temp.open('w',encoding='utf8',newline='') as h:
                w=csv.writer(h,lineterminator='\n');w.writerow(names+['dt'])
                it=ET.iterparse(src/(stem+'.xml'),events=('start','end'))
                _,root=next(it)
                for event,e in it:
                    if event=='end' and e.tag=='row':
                        w.writerow([e.get(n) for n in names]+[e.attrib['CreationDate'][:10]])
                        root.clear()
            temp.rename(dst)
        q(f"""create or replace table {tab} as select * from read_csv('{dst.as_posix()}',header=true)""")
        n,uniq,mn,mx=q(f"select count(*),count(distinct Id),min(dt),max(dt) from {tab}").fetchone()
        assert n==uniq and str(mx)>='2024-01-01'
        audits.append(dict(site=src.name,table=tab,n=n,unique_ids=uniq,first=mn,last=mx))
def site_data(site):
    parse(d/site)
    q("""create or replace table ans as select id,OwnerUserId u,year(dt) vintage,dt from posts where PostTypeId=2""")
    q("""create or replace table edits_by_year as select postid id,UserId u,year(dt) y from edits
      where PostHistoryTypeId between 4 and 9""")
    q("""create or replace table activity as select u,y,bool_or(p) posted,true anyact from
       (select OwnerUserId u,year(dt) y,true p from posts where PostTypeId in(1,2)
       union all select UserId,year(dt),false from comments union all select u,y,false from edits_by_year)
       where u>0 group by u,y""")
    q("""create or replace table tally as select a.id,year(v.dt) y,countif(v.dt>=a.dt) up,countif(v.dt<a.dt) bad
      from votes v join ans a on a.id=v.PostId where VoteTypeId=2 group by 1,2""")
    impossible=q('select sum(bad) from tally').fetchone()[0]
    print(site,'pre-creation votes excluded',impossible,flush=True)
    for y in range(2014,2024):
        q(f"""create or replace temp table obs as
          with revisions as (select e.id,true changed,bool_or(e.u>0 and e.u<>a.u) other_user
              from edits_by_year e join ans a using(id) where e.y={y} group by e.id)
          select a.id,a.u,{y}-vintage age,coalesce(up,0) pu,
          coalesce(a.u>0,false) known,known and not coalesce(p.posted,false) gap,
          known and p.anyact is null extended, coalesce(r.posted,false) returned,
          coalesce(changed,false) edited,coalesce(other_user,false) other_editor
          from ans a left join activity p on p.u=a.u and p.y={y-1}
          left join activity r on r.u=a.u and r.y={y}
          left join tally t on t.id=a.id and t.y={y}
          left join revisions on revisions.id=a.id where vintage<={y}""")
        z=q(f"""select '{site}' site,{y} y,sum(pu) upvotes,sum(if(age>=2,pu,0)) old_up,
          sum(if(age>=2 and not known,pu,0)) unknown_up,sum(if(age>=2 and gap,pu,0)) silent_up,
          sum(if(age>=2 and extended,pu,0)) extended_up,sum(if(age>=2 and gap and not returned,pu,0)) continued_up,
          countif(age>=2 and pu>0) recognized_old,countif(age>=2 and pu>0 and gap) recognized_silent,
          countif(age>=2 and pu>0 and gap and edited) edited,countif(age>=2 and pu>0 and gap and other_editor) other_editor,
          count(distinct u) filter(where age>=2 and gap) owners,
          count(distinct u) filter(where age>=2 and gap and pu>0) recognized,
          count(distinct u) filter(where age>=2 and gap and not returned and pu>0) recognized_no_return,
          count(distinct u) filter(where age>=2 and extended) extended_owners,
          count(distinct u) filter(where age>=2 and extended and pu>0) extended_recognized,
          (select coalesce(sum(bad),0) from tally where y={y}) pre_creation_removed
          from obs""").df()
        assert z.upvotes[0]==q(f'select sum(up) from tally where y={y}').fetchone()[0]
        assert z.extended_up[0]<=z.silent_up[0]
        assert z.other_editor[0]<=z.edited[0]<=z.recognized_silent[0]
        # Independent event-level anti-join for the two principal margins.
        g=q(f"""with kept as (select Id,OwnerUserId from posts where PostTypeId=2 and dt<'{y-1}-01-01' and OwnerUserId>0
                and OwnerUserId not in (select OwnerUserId from posts where OwnerUserId>0 and PostTypeId in (1,2)
                     and year(dt)={y-1}))
                select count(*),count(distinct OwnerUserId) from votes v join kept k on k.id=v.postid
                where VoteTypeId=2 and year(dt)={y}""").fetchone()
        assert g==(z.silent_up[0],z.recognized[0])
        annual.append(z)
        age.append(q(f"""select '{site}' site,{y} y,age,countif(gap) answers_silent,countif(known and not gap) answers_active,
          countif(not known) answers_unknown,sum(if(gap,pu,0)) upvotes_silent,
          sum(if(known and not gap,pu,0)) upvotes_active,sum(if(not known,pu,0)) upvotes_unknown
          from obs where age between 2 and 5 group by age order by age""").df())
def save(df,name):df.to_csv(o/(name+'.csv'),index=False,float_format='%.11g',lineterminator='\n')
def compare():
    v=pd.concat(annual,ignore_index=True)
    v['gap']=100*v.silent_up/v.upvotes;v['rec_pct']=100*v.recognized/v.owners
    v['extended']=100*v.extended_up/v.upvotes;v['no_return']=100*v.continued_up/v.upvotes
    v['other_pct']=100*v.other_editor/v.recognized_silent
    v['extended_rec_pct']=100*v.extended_recognized/v.extended_owners
    save(pd.DataFrame(audits),'external_audit');save(v,'external')
    print(v[v.y.isin([2017,2023])].round(3).to_string(index=False))
    h=pd.concat(age,ignore_index=True);save(h,'external_ages')
    so=pd.read_csv(o/'age_rates.csv').assign(site='stackoverflow')
    h=pd.concat([h,so[h.columns]],ignore_index=True)
    h['u']=h.upvotes_silent+h.upvotes_active
    h['w']=h.u/h.groupby(['y','site']).u.transform('sum')
    h['alpha']=h.answers_silent/(h.answers_silent+h.answers_active)
    h['rho']=(h.upvotes_silent/h.answers_silent)/(h.upvotes_active/h.answers_active)
    h['s']=h.upvotes_silent/h.u
    def share(a,b):return a.alpha*b.rho/(1-a.alpha+a.alpha*b.rho)
    parts=[]
    for site in h.site.unique():
        b,e=[h[(h.site==site)&(h.y==y)].sort_values('age').reset_index(drop=True) for y in [2017,2023]]
        assert len(b)==len(e)==4 and b.s.notna().all() and e.s.notna().all()
        w=(b.w+e.w)/2
        stock=(share(e,b)-b.s+e.s-share(b,e))/2
        rate=(share(b,e)-b.s+e.s-share(e,b))/2
        mix=((e.w-b.w)*(b.s+e.s)/2).sum()
        change=(e.w*e.s-b.w*b.s).sum()
        assert np.isclose(change,mix+sum(w*(stock+rate)))
        parts.append(dict(site=site,base=100*sum(b.w*b.s),last=100*sum(e.w*e.s),change=100*change,
            mix=100*mix,stock=100*sum(w*stock),rate=100*sum(w*rate)))
    print(pd.DataFrame(parts).round(4).to_string(index=False));save(pd.DataFrame(parts),'common')
if __name__=='__main__':
    annual=[];age=[];audits=[]
    for site in ['softwareengineering','codereview']:site_data(site)
    compare()
