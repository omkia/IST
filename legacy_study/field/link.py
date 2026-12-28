"""Parse explicit answer links, validate typed posts, parent, dates and status independently. No harvesting identities."""
from pathlib import Path
import pandas as pd,numpy as np,duckdb,os,re,json,datetime,collections,urllib.parse,hashlib
D=Path(__file__).resolve().parent
os.chdir(D.parents[1])
r=D/'results';home=Path('analysis/cache/legacy')
p=home/'field'
def read(n):return json.loads((p/(n+'.json')).read_bytes())
def links(s):
    out=set()
    for m in re.finditer(r'(?i)(?<![\w.@-])stackoverflow\.com/(?:a|questions)/[^\s|<>\]")}\x27]+',s):
        v=urllib.parse.urlsplit('https://'+m[0].rstrip('.,;:'))
        t=v.path.strip('/').split('/')
        if v.fragment.lower().startswith('comment'):continue
        if t[0].lower()=='a' and len(t)>=2 and t[1].isdigit():
            out.add((int(t[1]),0))
        elif t[0].lower()=='questions' and len(t)>1 and t[1].isdigit():
            a=v.fragment if v.fragment.isdigit() else t[-1] if len(t)>=4 and t[-1].isdigit() else ''
            if a and a!=t[1] and not v.fragment.lower().startswith('answer-'):out.add((int(a),int(t[1])))
    return out
test_domain='stackoverflow.com'
assert links('//'+test_domain+'/a/120/3')=={(120,0)}
assert links('https://'+test_domain+'/questions/7/x/62#62')=={(62,7)}
assert not links('//meta.'+test_domain+'/a/12 https://'+test_domain+'/questions/6/x#comment31_17')
issues=pd.read_csv(p/'jira_issues.csv',keep_default_na=False)
assert not issues.duplicated(['repo','key']).any()
print('jira archive prefix',len(issues))
events=[];id_rows=[]
def register(src,key,when,where,body,bug,done,seconds,closed,maint):
    dt=pd.Timestamp(when).tz_convert('UTC')
    if not 2015<=dt.year<=2023:return
    t=pd.Timestamp(closed).tz_convert('UTC') if closed else None
    d=(t-dt).total_seconds()/86400 if t else np.nan
    when=dt.isoformat()
    events.append([src,str(key),dt.year,where,when,bug,done,float(seconds or 0),d,maint])
    for aid,q in links(body):
        if aid<2**31:id_rows.append([len(events)-1,aid,q])
j=issues.set_index(['repo','key']).to_dict('index')
for t in read('jira_refs'):
    x=j[(t['repo'],t['key'])]
    if not 2015<=int(x['created'][:4])<=2023:continue
    register('jira',t['repo']+'_'+t['key'],t['ts'],t['where'],t['body'],x['kind']=='Bug',x['resolution']=='Fixed',x['seconds'],x['resolved'],False)
for resource in ['merge_requests','issues']:
    obj=read(resource)
    assert len({x['iid'] for x in obj})==len(obj)
    for x in obj:
        gl=resource=='merge_requests'
        register('mr' if gl else 'issue',x['iid'],x['created_at'],'description',(x['title'] or '')+' '+(x['description'] or ''),any(l.lower() in ('type::bug','bug') for l in x['labels']),x['state']==('merged' if gl else 'closed'),x['time_stats']['total_time_spent'],x['merged_at' if gl else 'closed_at'],'type::maintenance' in x['labels'])
for site in ['OLMIS','OKAPI','MOSIP']:
    for x in read(site+'_search'):
        for place,when,body in x['refs']:
            register('cloud',site+'_'+x['key'],when,place,body,True,x['resolution']=='Fixed',x['seconds'],x['resolved'],False)
e=pd.DataFrame(events,columns='source key year place stamp bug done seconds days maintenance'.split())
raw=pd.DataFrame(id_rows,columns=['idx','aid','q']).join(e,on='idx')
conn=duckdb.connect(config={'threads':4,'memory_limit':'3GB'})
conn.register('cand',raw)
g=conn.sql("""select c.*,a.uid,a.born,h.parent_id,h.post_type_id,
      (a.bits & (1::bigint << (c.year-2009)))>0 posted, c.q=0 or c.q=h.parent_id okparent,
      a.born < make_date(c.year-1,1,1) older
      from cand c left join 'analysis/cache/posts.parquet' h on h.post_id=c.aid
      left join 'analysis/cache/legacy/answers.parquet' a using(aid)""").df()
assert len(g)==len(raw)
g=g.sort_values(['source','key','stamp','aid','q']).drop_duplicates(['source','key','aid','place','stamp','q'])
g['valid']=((g.post_type_id==2)&g.okparent).fillna(False)
g['eligible']=(g.valid & g.older & (g.uid>0)).fillna(False)
g['known_when']=(pd.to_datetime(g.stamp,utc=True,format='mixed').dt.tz_localize(None)>=g.born).fillna(False)
g['nvalid']=g.aid.where(g.valid).groupby([g.source,g.key]).transform('nunique')
# Unique linked items with exactly one valid answer, first mention in the record.
h=g[g.valid].drop_duplicates(['source','key','aid'])
z=h[(h.nvalid==1)&h.eligible].copy()
assert z.known_when.all()
# Prior votes from the previous full year. Recalculate ownership and scores from the independent direct tables.
conn.register('z',z)
scores=conn.sql(" union all ".join(f"select z.aid,z.year,coalesce(v.pu,0) prior_votes from z left join 'analysis/cache/legacy/v{y-1}.parquet' v using(aid) where z.year={y}" for y in range(2015,2024))).df().drop_duplicates()
z=z.merge(scores,on=['aid','year'],validate='m:1')
assert not z.duplicated(['source','key']).any()
z.to_csv(p/'linked.csv',index=False)
g.to_csv(p/'matches.csv',index=False)
e.to_csv(p/'events.csv',index=False)
def ndf(x):return len(x[['source','key']].drop_duplicates())
def rows(s):
    ev=e[e.source==s];v=g[g.source==s];b=z[z.source==s]
    return [s,ndf(ev),ndf(v),ndf(v[v.valid]),ndf(v[(v.nvalid==1)&v.valid]),ndf(v[(v.nvalid==1)&v.valid&v.known_when]),len(b),b.aid.nunique(),int((b.seconds>0).sum()),b.bug.sum(),b.done.sum()]
a=pd.DataFrame([rows(s) for s in ['mr','issue','jira','cloud']],columns='source domain_or_search explicit typed_parent unique_answer not_future eligible different_answers positive_time bug done'.split())
print(a.to_string(index=False))
print(z.groupby(['source','place','posted']).agg(items=('key','size'),done=('done','sum'),bugs=('bug','sum'),seconds=('seconds','sum'),time_median=('days','median'),max_score=('prior_votes','max')))
print('gl positive',e[e.source!='jira'].groupby('source').seconds.sum())
a.to_csv(r/'flow.csv',index=False,lineterminator='\n')
z['confirmed']=False
if not (p/'integrations.csv').exists():
    print('Run integration.py and then repeat link.py for the verified aggregate.')
    raise SystemExit(0)
cm=pd.read_csv(p/'integrations.csv')
assert set(cm.key)==set(z[(z.source=='mr')&z.done].key.astype(int))
z.loc[(z.source=='mr')&(z.key.isin(cm[cm.parents==2].key.astype(str))),'confirmed']=True
z['after_resolution']=z.days<0
z['logged']=z.seconds>0
z['hours']=z.seconds/3600
cols='source place year prior_votes posted bug maintenance done confirmed after_resolution logged'.split()
out=z.groupby(cols,as_index=False).agg(items=('key','size'))
assert out['items'].sum()==len(z)
out.to_csv(r/'field_counts.csv',index=False,lineterminator='\n',float_format='%.10g')
print('negative elapsed',len(z[z.days<0]))
