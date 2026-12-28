"""Verify worklogs. Run at project root with cached, publicly readable responses."""
from pathlib import Path
import pandas as pd,duckdb,re,json,urllib.parse
from datetime import datetime,timezone
C=Path("analysis/cache/legacy/bridge")
O=Path(__file__).parent/'data'
O.mkdir(exist_ok=True)
def date(s):return datetime.fromisoformat(s).astimezone(timezone.utc)
def links(s):
    for m in re.finditer(r'(?i)(?<![\w.@-])stackoverflow\.com/(?:a|questions)/[^\s|<>\]")}\x27]+',s):
        v=urllib.parse.urlsplit('https://'+m[0].rstrip('.,;:'))
        t=v.path.strip('/').split('/')
        if v.fragment.lower().startswith('comment'):continue
        if t[0].lower()=='a' and len(t)>=2 and t[1].isdigit():
            yield int(t[1]),0
        elif t[0].lower()=='questions' and len(t)>1 and t[1].isdigit():
            a=v.fragment if v.fragment.isdigit() else t[-1] if len(t)>=4 and t[-1].isdigit() else ''
            yield (int(a) if a and a!=t[1] else 0),int(t[1])
rows=[];refs=[]
for site in ('mosip','openlmis','folio-org'):
    src=json.loads((C/(site+'.json')).read_bytes())
    for i,rec in enumerate(src):
        t=rec['fields']
        w=t['worklog']['worklogs']
        assert len(w)==t['worklog']['total']==len(set(r['id'] for r in w))
        sec=sum(r['timeSpentSeconds'] for r in w)
        assert sec==t['timespent']>0 and all(r['timeSpentSeconds']>0 for r in w)
        assert all(r['author']['accountType']=='atlassian' for r in w)
        assert len(t['comment']['comments'])==t['comment']['total']
        body=[('d',date(t['created']),(t['summary'] or '')+' '+(t['description'] or ''),None)]
        body.extend([('c',date(r['created']),r['body'],r['author'].get('accountId')) for r in t['comment']['comments']])
        body=sorted([u for u in body if 'stackoverflow.com' in u[2].lower()],key=lambda u:u[1])
        part,stamp,_,person=body[0]
        updated=next((date(r['updated']) for r in t['comment']['comments'] if date(r['created'])==stamp),None)
        assert 2015<=stamp.year<=2025
        after=[r for r in w if date(r['started'])>=stamp]
        both=[r for r in after if person and r['author'].get('accountId')==person]
        resolved=date(t['resolutiondate']) if t.get('resolutiondate') else None
        def total(a):return sum(r['timeSpentSeconds'] for r in a)
        resolution=(t['resolution'] or {}).get('name')
        rows.append(dict(idx=len(rows),host=site,bug=int(t['issuetype']['name']=='Bug'),done=int(t['status']['statusCategory']['key']=='done'),
             positive=int(resolution in ('Fixed','Done')),fixed=int(resolution=='Fixed'),unresolved=int(resolution is None),
             sec=sec,logs=len(w),desc=int(part=='d'),untouched=int(stamp==updated),after=total(after),same_person=total(both),
             edit_after=total([r for r in after if updated and date(r['started'])>=updated and (not resolved or updated<=resolved)]),
             after_logs=len(after),late=int(resolved is not None and stamp>resolved),year=stamp.year,
             direct_count=0,question_count=0,eligible=0,thread=0))
        for part2,ts,body2,_ in body:
            for a,q in links(body2):
                refs.append((len(rows)-1,a,q,ts))
D=duckdb.connect(config={'threads':5,'memory_limit':'3GB'})
r=pd.DataFrame(refs,columns='idx aid q ts'.split()).drop_duplicates()
D.register('cites',r)
P="'analysis/cache/posts.parquet'"
a=D.sql(f"""select idx,aid,q,ts,p.parent_id, p.post_type_id typ, p.creation_date born
    from cites left join {P} p on p.post_id=if(aid>0,aid,q)""").df()
assert len(a)==len(r)
a=a[(((a.aid>0)&(a.typ==2)&((a.q==0)|(a.q==a.parent_id)))|((a.aid==0)&(a.typ==1)))&(a.ts.dt.tz_convert(None)>=a.born)]
Q=set()
for k,x in a.groupby('idx'):
    d=rows[k]
    direct=set(x.aid)-{0};parents=set(x.q.where(x.aid==0,x.parent_id))
    d.update(direct_count=len(direct),question_count=len(parents))
    Q.update(parents)
D.register('parents',pd.DataFrame({'qid':list(Q)}))
ev=D.sql(f"""select parent_id as qid, post_id as aid from {P} p join parents on p.parent_id=parents.qid where post_type_id=2""").df()
D.register('ev',ev)
M=D.sql("""select ev.*,uid,born,bits from ev join 'analysis/cache/legacy/answers.parquet' using(aid) where uid>0""").df()
D.register('targets',M[['aid']])
up=D.sql("""select post_id aid,year(creation_date) yr,count(*) n from 'analysis/cache/votes.parquet'
join targets on aid=post_id where vote_type_id=2 and year(creation_date) between 2014 and 2023 group by 1,2""").df().set_index(['aid','yr']).n.to_dict()
ranks=[]
for k,x in a.groupby('idx'):
    d=rows[k]
    for mode in ('direct','thread'):
        z=x[x.aid>0] if mode=='direct' else x
        if z.empty or d['direct_count' if mode=='direct' else 'question_count']!=1:continue
        ts=z.ts.min();y=min(ts.year,2024)
        ids=set(z.aid) if mode=='direct' else set(z.q.where(z.aid==0,z.parent_id))
        elig=M[(M.born<pd.Timestamp(y-1,1,1))&M['aid' if mode=='direct' else 'qid'].isin(ids)]
        if len(elig):
            d['eligible' if mode=='direct' else 'thread']=1
            for b in elig.itertuples():
                ranks.append([k,mode,y,up.get((b.aid,y-1),0),int(bool(b.bits&(1<<(y-2009))))])
        if mode=='direct' and len(elig):assert ts==x.ts.min() and ts.year==d['year'],(k,ts,x.ts.min(),d['year'])
g=pd.DataFrame(rows)
h=pd.DataFrame(ranks,columns='idx mode year prior_votes posted'.split())
g.to_csv(C/'tickets.csv',index=False)
h.to_csv(C/'candidates.csv',index=False)

assert len(g)==40 and len(g[g.eligible==1])==5
g['tickets']=1
g['has_later']=(g.after>0).astype(int)
g['from_citer']=(g.same_person>0).astype(int)
g['both_done']=g.done*g.positive
g['any_direct']=(g.direct_count>0).astype(int)
g['one_parent']=(g.question_count==1).astype(int)
g['clean']=(g.untouched==1)&(g.late==0)
g['corrected']=g.after*g.clean
g['citer_clean']=g.same_person*g.clean
g['then_clean']=g.clean*g.has_later
g['later_positive']=(g.has_later*g.both_done)
cols='tickets bug done positive fixed both_done unresolved sec logs desc untouched after after_logs has_later late any_direct one_parent eligible thread clean corrected edit_after then_clean later_positive'.split()
out=[]
for k,frame in [('all',g),('bugs',g[g.bug==1]),('direct',g[g.eligible==1]),('bugs_direct',g[(g.eligible*g.bug)==1]),('thread',g[g.thread==1]),('without_largest',g.drop(g.sec.idxmax()))]:
    line={'sample':k,**frame[cols].sum().astype(int).to_dict()}
    if k=='all':
        line.update(frame[['same_person','from_citer','citer_clean']].sum().astype(int).to_dict())
    out.append(line)
    print(k,line['tickets'],line['sec']/3600,line['after']/3600,line['corrected']/3600,line['has_later'])
pd.DataFrame(out).to_csv(O/'labor.csv',index=False,lineterminator='\n',float_format='%.0f')
tab=[]
for (idx,mode,year),v in h.groupby(['idx','mode','year']):
    u=v[v.posted==1]
    mx=v.prior_votes.max()
    pm=u.prior_votes.max() if len(u) else -1
    tab.append([mode,year,mx,(v.prior_votes==mx).sum(),pm,(u.prior_votes==pm).sum(),g.loc[idx,'bug']])
pd.DataFrame(tab,columns='mode year best ties best_posted ties_posted bug'.split()).groupby(['mode','year','best','ties','best_posted','ties_posted','bug']).size().reset_index(name='n').to_csv(O/'ranks.csv',index=False,lineterminator='\n')
