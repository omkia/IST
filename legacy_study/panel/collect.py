"""Download public PR/MR metadata for the fixed 40-project panel. Outputs are local only."""
from pathlib import Path
import hashlib,csv,requests,time,json,sys,re,datetime
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parent
cache=Path(sys.argv[1])
cache.mkdir(exist_ok=True,parents=True)
panel=list(csv.DictReader((ROOT/'panel.csv').read_text(encoding='utf-8').splitlines()))
assert len(panel)==40 and len(set(v['project'] for v in panel))==40
def fetch(url,params):
    for attempt in range(4):
        try:
            r=requests.get(url,params=params,timeout=(12,50))
            if r.status_code==429 or (r.status_code==403 and r.headers.get('x-ratelimit-remaining')=='0'):
                wait=max(5,int(r.headers.get('retry-after','0') or 0),int(r.headers.get('x-ratelimit-reset','0') or 0)-int(time.time())+3)
                if wait>135:raise ValueError('Quota reset over two minutes')
                time.sleep(wait+1)
                continue
            if r.status_code in (403,404,401,422):raise ValueError('HTTP '+str(r.status_code))
            r.raise_for_status()
            return r,r.json()
        except requests.RequestException:
            if attempt==3:raise
            time.sleep(3+attempt*3)
    raise RuntimeError('No complete page')
def iso(t):
    if not t:return None
    return datetime.datetime.fromisoformat(t.replace('Z','+00:00')).astimezone(datetime.timezone.utc).isoformat()
def work(gh):
    for i,rec in enumerate(panel,1):
        if (rec['platform']=='GitHub')!=gh:continue
        proj=rec['project']
        if proj=='facebook/react-native':
            r,info=fetch('https://api.github.com/repos/'+proj,{})
            assert info['id']==29028775
            proj=info['full_name']
            rec={**rec,'project':proj}
        dst=cache/f'P{i:02d}.json'
        if dst.exists() and json.loads(dst.read_bytes())['complete']:continue
        out={**rec,'pid':f'P{i:02d}','complete':False,'items':[],'pages':[]}
        try:
            page=1
            while True:
                if gh:
                    url='https://api.github.com/search/issues'
                    params={'q':f'repo:{proj} is:pr in:title,body "stackoverflow.com" created:2015-01-01..2023-12-31','per_page':100,'page':page,'sort':'created','order':'asc'}
                else:
                    url='https://'+rec['host']+'/api/v4/projects/'+quote(proj,safe='')+'/merge_requests'
                    params={'scope':'all','search':'stackoverflow.com','created_after':'2015-01-01T00:00:00Z','created_before':'2024-01-01T00:00:00Z','per_page':50,'page':page,'order_by':'created_at','sort':'asc'}
                if gh:time.sleep(6.3)
                r,resp=fetch(url,params)
                if gh:
                    if resp['incomplete_results']:raise ValueError('Incomplete results')
                    count=int(resp['total_count'])
                    batch=resp['items']
                    if count>1000:raise ValueError('Search truncation')
                else:
                    batch=resp
                    if not isinstance(batch,list):raise ValueError('Bad result')
                    count=int(r.headers['x-total']) if r.headers.get('x-total') else None
                if page==1:out['count']=count
                assert count==out['count']
                out['pages'].append(dict(page=page,n=len(batch),url=r.url,sha256=hashlib.sha256(r.content).hexdigest(),
                    date=r.headers.get('Date'),received_at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')))
                for x in batch:
                    if gh:
                        assert x['repository_url'].lower().endswith('/'+proj.lower())
                        assert 'pull_request' in x
                        raw=x['pull_request']
                        if 'merged_at' not in raw and x['state']=='closed':raise ValueError('No merge indicator')
                        labels=[v['name'] for v in x['labels']]
                    else:
                        assert not x.get('confidential')
                        raw=x
                        assert '/'+proj.lower()+'/' in x['web_url'].lower()
                        assert x['state']=='merged' or not x.get('merged_at')
                        labels=x.get('labels',[])
                    stamp=iso(x['created_at'])
                    text=(x.get('title') or '')+' '+(x.get('body' if gh else 'description') or '')
                    title=x.get('title') or ''
                    tokens=r'(?i)(?<![a-z])(?:bugs?|bugfix(?:es)?|fix(?:es|ed|ing)?|defects?|regressions?|crash(?:es|ed|ing)?|hotfix(?:es)?|maintenance)(?![a-z])'
                    out['items'].append(dict(key=int(x['number' if gh else 'iid']),created=stamp,merged=iso(raw.get('merged_at')),updated=iso(x.get('updated_at')),
                      state=x['state'],title_match=bool(re.search(tokens,title)),label_match=bool(re.search(tokens,' '.join(labels))),
                      seconds=(x.get('time_stats') or {}).get('total_time_spent'),literal='stackoverflow.com' in text.lower(),
                      refs=re.findall(r"(?i)(?<![\w.@-])stackoverflow\.com/(?:a|questions)/[^\s|<>\]\x22)}\x27]+",text)))
                if count is not None and len(out['items'])>=count:break
                if count is None and len(batch)<50 and not r.headers.get('x-next-page'):break
                if not batch:raise ValueError('Early end of pagination')
                page+=1
                time.sleep(1)
            assert len(out['items'])==len({x['key'] for x in out['items']})
            if count is not None:assert len(out['items'])==count
            out['complete']=True
        except Exception as e:out['error']=type(e).__name__+' '+str(e)[:95]
        dst.write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
        print(out['pid'],proj,len(out['items']),out.get('error','ok'),flush=True)
        if not gh:time.sleep(1.0)
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions.')
    with ThreadPoolExecutor(2) as ex:list(ex.map(work,[True,False]))
