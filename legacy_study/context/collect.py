"""Public merged-PR search. Local, unredacted linkage files never belong in the repository."""
import csv,requests,json,re,datetime as dt,hashlib,time,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'temporal'))
from link_parser import links
D=Path(__file__).resolve().parent
cache=Path(sys.argv[1])
cache.mkdir(parents=True,exist_ok=True)
tokens=r'(?i)(?<![a-z])(?:bugs?|bugfix(?:es)?|fix(?:es|ed|ing)?|defects?|regressions?|crash(?:es|ed|ing)?|hotfix(?:es)?|maintenance)(?![a-z])'
def page(d,n):
    params=dict(q=f'is:pr is:merged in:title,body "stackoverflow.com" created:{d}',sort='created',order='asc',per_page=100,page=n)
    for attempt in range(5):
        if attempt:time.sleep(attempt*3)
        time.sleep(6.5)
        try:
            r=requests.get("https://api.github.com/search/issues",params=params,timeout=(12,45))
            if r.status_code==429 or (r.status_code==403 and r.headers.get('x-ratelimit-remaining')=='0'):
                w=max(20,int(r.headers.get('Retry-After','0')),int(r.headers.get('x-ratelimit-reset','0'))-int(time.time())+5)
                if w>180:raise ValueError('Quota reset beyond 180 seconds')
                time.sleep(w)
                continue
            if r.status_code in (403,404,422):raise ValueError('HTTP '+str(r.status_code))
            r.raise_for_status()
            raw=r.json()
            if raw.get('incomplete_results'):continue
            return r,raw
        except requests.RequestException:
            if attempt==4:raise
    raise ValueError('Search incomplete')
def process(d):
    path=cache/(d+'.json')
    if path.exists() and json.loads(path.read_bytes())['complete']:return
    out=dict(date=d,complete=False,pages=[],items=[])
    try:
        n=1
        while True:
            r,v=page(d,n)
            if n==1:out['count']=v['total_count']
            assert v['total_count']==out['count']<=1000
            out['pages'].append(dict(page=n,url=r.url,n=len(v['items']),dt=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),sha256=hashlib.sha256(r.content).hexdigest()))
            for x in v['items']:
                stamp=x['created_at']
                assert d[:10]<=stamp[:10]<=d[-10:] and x['pull_request'].get('merged_at')
                merged=x['pull_request']['merged_at']
                last=x['updated_at']
                title=x.get('title') or ''
                text=title+' '+(x.get('body') or '')
                names=' '.join(k['name'] for k in x['labels'])
                creator=x.get('user') or {}
                out['items'].append(dict(created=stamp,title=title,record=x['id'],project=x['repository_url'].split('/repos/')[-1].lower(),
                    literal=int('stackoverflow.com' in text.lower()),bot=int(creator.get('type')=='Bot'),
                    early_update=int(dt.datetime.fromisoformat(last)<=dt.datetime.fromisoformat(merged)+dt.timedelta(days=1)),
                    maintenance=int(bool(re.search(tokens,title) or re.search(tokens,names))),
                    candidates=sorted(links(text))))
            if len(out['items'])>=out['count']:break
            assert v['items']
            n+=1
        assert out['count']==len(out['items'])==len({v['record'] for v in out['items']})
        out['complete']=True
    except Exception as e:out['error']=type(e).__name__+' '+str(e)[:70]
    path.write_text(json.dumps(out),encoding='utf8')
    print(d,out.get('error','ok'),len(out['items']),flush=True)
if not __debug__:raise SystemExit('Enable assertions')
for row in csv.DictReader((D/'blocks.csv').open()):process(row['start']+'..'+row['end'])
