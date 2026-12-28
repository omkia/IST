"""Regenerate score groups from date-only local extractions of the two April 2024 site dumps.
Call with directory containing codereview/ and softwareengineering/ as the first argument.
Input columns are listed in README.md. Only aggregate counts are released.
"""
from pathlib import Path
import sys, csv, hashlib, re
from xml.etree import ElementTree as ET
import duckdb
sitebase=Path(sys.argv[1]).resolve()
dest=Path(__file__).resolve().parent/'data'
dest.mkdir(exist_ok=True)
db=duckdb.connect(config={'threads':3,'memory_limit':'3GB'})
q=db.execute
def fp(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def operations(path):
    # Parse candidate rows as XML. An exact identity check below detects any
    # missed account -1 edits due to physical line layout or byte filtering.
    ids=[]
    for line in path.open('rb'):
        if b' UserId="-1"' not in line[:1000]:continue
        row=ET.fromstring(line)
        if int(row.get('PostHistoryTypeId')) not in (5,8):continue
        year=int(row.get('CreationDate')[:4])
        if not 2017<=year<=2023:continue
        text=(row.get('Comment') or '').strip().lower()
        kind=1 if re.fullmatch(r'replaced https?://\S+ with https?://\S+',text) else 2 if text=='commonmark migration' else 0
        ids.append((int(row.get('Id')),int(row.get('PostId')),year,kind))
    return ids
roster=[]
with (dest/'body_counts.csv').open('w',newline='',encoding='utf-8') as stream:
    writer=csv.writer(stream,lineterminator='\n')
    for s in ('codereview','softwareengineering'):
        for name in ['Posts','Votes','PostHistory']:
            path=sitebase/s/(name+'.csv')
            roster.append([s,name,path.stat().st_size,fp(path)])
            q('create or replace temp table '+name+' as select * from read_csv_auto(?)',[str(path)])
        path=sitebase/s/'PostHistory.xml'
        records=operations(path)
        roster.append([s,'PostHistory.xml',path.stat().st_size,fp(path)])
        q('create or replace temp table ops(id bigint primary key, pid bigint, y int, kind int)')
        for k in range(0,len(records),5000):
            q('insert into ops values '+','.join(str(r) for r in records[k:k+5000]))
        assert q("""select count(*) from
             (select id,postid,year(dt) yy from PostHistory where UserId=-1 and PostHistoryTypeId in (5,8)
             and year(dt) between 2017 and 2023) h full join ops o on h.id=o.id and h.postid=o.pid and h.yy=o.y
             where h.id is null or o.id is null""").fetchone()[0]==0
        print(s,len(records),'Community history rows checked')
        q("""create or replace temp table owned as
        select Id as aid,OwnerUserId as uid,year(dt) as vintage from Posts where PostTypeId=2 and OwnerUserId>0;
        create or replace temp table recent as
        select distinct OwnerUserId as uid,year(dt)+1 as yr from Posts where PostTypeId in (1,2) and OwnerUserId>0;
        create or replace temp table up as
        select PostId as aid,year(dt) as yr,count(*) n from Votes where VoteTypeId=2 group by 1,2;
        create or replace temp table edits as
        select aid,year(dt) yr,1 as anyedit,
               max((UserId>0 and UserId<>uid)::int) as byother,
               max((PostHistoryTypeId in (5,8))::int) as body,
               max((PostHistoryTypeId in (5,8) and UserId=uid)::int) as selfbody,
               max((PostHistoryTypeId in (5,8) and UserId>0 and UserId<>uid)::int) as otherbody,
               max((PostHistoryTypeId in (5,8) and UserId=-1)::int) as community,
               max((PostHistoryTypeId in (5,8) and (UserId is null or UserId=0 or UserId< -1))::int) as missing,
               max((PostHistoryTypeId in (5,8) and coalesce(o.kind,0)=0)::int) as residual,
               max((o.kind=1)::int) as linkop,max((o.kind=2)::int) as markupop,
               max((PostHistoryTypeId=5 and UserId=uid)::int) as selfedit,
               max((PostHistoryTypeId=5 and UserId>0 and UserId<>uid)::int) as otheredit
        from PostHistory h join owned a on h.PostId=a.aid left join ops o on o.id=h.Id
        where PostHistoryTypeId between 4 and 9 group by 1,2""")
        table=q("""with inventory as (
            select a.aid,y.yr,coalesce(l.n,0) as score, (r.uid is not null)::int as posted,
                  coalesce(u.n,0) as later,coalesce(anyedit,0) as anyedit,coalesce(byother,0) as byother,
                  coalesce(body,0) as body,coalesce(selfbody,0) as selfbody,coalesce(otherbody,0) as otherbody,
                  coalesce(community,0) as community,coalesce(missing,0) as missing,coalesce(residual,0) as residual, coalesce(linkop,0) as linkop, coalesce(markupop,0) as markupop, coalesce(selfedit,0) as selfedit,coalesce(otheredit,0) as otheredit
            from owned a cross join range(2017,2024) y(yr)
            left join recent r on r.uid=a.uid and r.yr=y.yr
            left join up l on l.aid=a.aid and l.yr=y.yr-1
            left join up u on u.aid=a.aid and u.yr=y.yr
            left join edits e on e.aid=a.aid and e.yr=y.yr
            where a.vintage<y.yr-1)
            select ? as site,yr,score,posted,count(*) as n,sum(later) as later,
                sum(anyedit) as anyedit,sum(byother) as byother,sum(body) as body,
                sum(selfbody) as selfbody,sum(otherbody) as otherbody,
                sum(selfbody*otherbody) as both,
                sum(body*(1-selfbody)*(1-otherbody)) as unknown_only,
                sum(greatest(selfbody,otherbody)) as known,
                sum(community*(1-selfbody)*(1-otherbody)*(1-missing)) as community_only,
                sum(missing*(1-selfbody)*(1-otherbody)) as missing_without_known,
                sum(residual) as residual,sum(linkop*(1-residual)*(1-markupop)) as link_only,
                sum(markupop*(1-residual)*(1-linkop)) as markup_only,sum(linkop*markupop*(1-residual)) as both_ops,
                sum(selfedit) as selfedit,sum(otheredit) as otheredit
            from inventory group by yr,score,posted order by yr,score desc,posted""",[s])
        if s=='codereview':writer.writerow([c[0] for c in table.description])
        cells=table.fetchall()
        writer.writerows(cells)
        print(s,len(cells),'grouped rows')
with (dest/'source_hashes.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['site','extract','bytes','sha256'])
    w.writerows(roster)
