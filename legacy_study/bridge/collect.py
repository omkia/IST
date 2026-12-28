"""Optional online field extension. Run in project root with the private source key. No credentials."""
import requests,time,json,csv,datetime,concurrent.futures as cf
from pathlib import Path
C=Path("analysis/cache/legacy/bridge")
C.mkdir(exist_ok=True,parents=True)
def get(url,params):
    for i in range(4):
        try:
            r=requests.get(url,params=params,timeout=(8,42))
            if r.status_code==429:
                time.sleep(int(r.headers.get("Retry-After","60")));continue
            if r.status_code in {400,403,404}:
                print(url[:55],r.status_code,r.text[:130],flush=True);return
            r.raise_for_status()
            x=r.json()
            time.sleep(max(.85,x.get('backoff',0)))
            return x
        except (ValueError,requests.RequestException) as e:
            print(url[:42],str(e)[:75],flush=True);time.sleep(i+2)
    raise RuntimeError(url[:45])
def cached(f,url,params):
    d=C/(f+'.json')
    if not d.exists():
        t=get(url,params)
        if t is None:return
        d.write_text(json.dumps(t,ensure_ascii=False),encoding='utf8')
    return json.loads(d.read_bytes())
def comments():
    ids=[t["coordinator_link"].split('/')[-1] for t in csv.DictReader((C.parent/'review/coordinator_only.csv').open())]
    assert len(set(ids))==180
    for i in range(0,180,60):
        uri='https://api.stackexchange.com/2.3/answers/'+';'.join(ids[i:i+60])+'/comments'
        n=1
        while True:
            x=cached(f'so_{i}_{n}',uri,dict(site='stackoverflow',filter='withbody',pagesize=100,page=n,sort='creation',order='asc',todate=1767225599))
            if x is None:return
            print('comments',i,n,len(x['items']),x['quota_remaining'],flush=True)
            if not x['has_more']:break
            n+=1
def jira(site):
    host='https://'+site+'.atlassian.net/rest/api/2/'
    p=dict(jql='created >= "2015-01-01" AND created < "2026-01-01" AND timespent > 0 AND text ~ "stackoverflow.com" ORDER BY created ASC, key ASC',fields='summary,description,comment,timespent,resolution,resolutiondate,created,issuetype,status,worklog',maxResults=50)
    n=1;rows=[]
    while True:
        t=cached(f'{site}_{n}',host+'search/jql',p)
        if t is None:return
        print(site,n,len(t['issues']),t.get('isLast'),flush=True)
        rows+=t['issues']
        if t.get('isLast') or not t.get('nextPageToken'):break
        n+=1;p['nextPageToken']=t['nextPageToken']
    assert len({x['key'] for x in rows})==len(rows)
    for x in rows:
        for field,items in [('worklog','worklogs'),('comment','comments')]:
            z=x['fields'].get(field) or {}
            if not z or len(z.get(items,[]))<z.get('total',0):
                buf=[]
                while True:
                    a=cached(f"{site}_{x['key']}_{field}_{len(buf)}",host+'issue/'+x['key']+'/'+field,dict(startAt=len(buf),maxResults=100))
                    if not a:break
                    buf+=a[items]
                    if len(buf)>=a['total']:break
                    assert a[items]
                if a:x['fields'][field]={items:buf,'total':len(buf)}
    (C/(site+'.json')).write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
    print(site,len(rows),'ready',flush=True)
if __name__=='__main__':
    with cf.ThreadPoolExecutor(4) as pool:
        a=pool.submit(comments)
        list(pool.map(jira,['mosip','openlmis','folio-org']))
        a.result()
