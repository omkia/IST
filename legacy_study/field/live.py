"""Public Jira Cloud reads. Cache only issue-level research variables privately."""
from pathlib import Path
import json,time,requests,concurrent.futures as cf,hashlib,duckdb,os,sys
D=Path(__file__).resolve().parent
cache=D.parents[1]/'analysis/cache/legacy/field'
os.chdir(cache)
sites={'MOSIP':'mosip','OLMIS':'openlmis','OKAPI':'folio-org'}
def api(site,path,params):
    for i in range(5):
        try:
            r=requests.get('https://'+sites[site]+'.atlassian.net/rest/api/2/'+path,params=params,timeout=(12,45))
            if r.status_code==429:
                time.sleep(int(r.headers.get('Retry-After','60')));continue
            if r.status_code in (403,404):return None
            if r.status_code==400:print(site,r.text[:130],flush=True)
            r.raise_for_status()
            time.sleep(.8)
            return r.json()
        except (requests.RequestException,ValueError) as e:
            print(site,str(e)[:45],flush=True);time.sleep(i+2)
    raise RuntimeError(site+' unreachable')
def check(k):
    target=Path(k+'_sample.json')
    if target.exists():return
    db=duckdb.connect()
    db.execute("set timezone='UTC'")
    frame=db.execute("""select issue_key,"Total Time Logged (hours)",resolution_name from 'itemlet.parquet'
       where project_key=? and issuetype_name='Bug' and "Total Time Logged (hours)">0
       and year(created::timestamptz) between 2015 and 2023 order by issue_key""",[k]).fetchall()
    sample=sorted(frame[1:],key=lambda v:hashlib.sha256((v[0]+'field2026').encode()).hexdigest())[:20]
    assert len(sample)==20
    keys=','.join(x[0] for x in sample)
    result=api(k,'search/jql',{'jql':f'key in ({keys})','fields':'timespent,resolution','maxResults':50})
    assert result and result.get('isLast',True)
    rec={x['key']:x['fields'] for x in result['issues']}
    out=[]
    for key,h,res in sample:
        y=rec.get(key)
        out.append([key,h,res,y.get('timespent') if y else None, (y.get('resolution') or {}).get('name') if y else None, y is not None])
    target.write_text(json.dumps(out))
    print(k,'checked',len(rec),'time matches',sum(x[3]!=None and abs(x[1]*3600-x[3])<=1 for x in out),flush=True)
def search(k):
    target=Path(k+'_search.json')
    if target.exists():return
    p={'jql':('project='+k+' AND ' if k!='OKAPI' else '')+'issuetype=Bug AND created >= "2015-01-01" AND created < "2024-01-01" AND text ~ "stackoverflow.com" ORDER BY created ASC, key ASC','fields':'summary,description,comment,timespent,resolution,resolutiondate,created','maxResults':50}
    out=[];more=0
    while True:
        res=api(k,'search/jql',p)
        for t in res['issues']:
            v=t['fields'];c=v.get('comment') or {}
            items=c.get('comments',[])
            if c.get('total',0)>len(items):
                items=[]
                while True:
                    o=api(k,'issue/'+t['key']+'/comment',{'startAt':len(items),'maxResults':100})
                    assert o and o['comments']
                    items+=o['comments']
                    if len(items)>=o['total']:break
                assert len(items)==o['total']
                more+=1
            text=(v.get('summary') or '')+' '+(v.get('description') or '')
            snippets=[('description',v['created'],text)]+[('comment',j['created'],j['body']) for j in items]
            out.append(dict(key=t['key'],seconds=v.get('timespent'),resolution=(v.get('resolution') or {}).get('name'),resolved=v.get('resolutiondate'),created=v['created'],comments=len(items),refs=[x for x in snippets if 'stackoverflow.com' in x[2].lower()]))
        print(k,'search',len(out),more,flush=True)
        if res.get('isLast',False) or not res.get('nextPageToken'):break
        p['nextPageToken']=res['nextPageToken']
    assert len({x['key'] for x in out})==len(out)
    target.write_text(json.dumps(out,ensure_ascii=False),encoding='utf8')
with cf.ThreadPoolExecutor(3) as pool:
    list(pool.map(check,sites))
    list(pool.map(search,sites))
