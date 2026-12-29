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
# Follow-up after the large repeated link in two adjacent January blocks was seen.
# Compare the 15 lexical tokens on each side of its official upstream release link.
import html,collections
source='https://raw.githubusercontent.com/kpdecker/jsdiff/v8.0.0/release-notes.md'
def words(s):
    return re.findall('[a-z0-9]+',html.unescape(s).lower())
def fragments(s):
    if markup:s=re.sub(r'<[^>]+>',' ',s)
    for m in re.finditer(r'(?i)stackoverflow\.com/a/56809779(?:/1709587)?\b',s):
        left=words(s[:m.start()])
        right=words(s[m.end():])
        yield left[-15:],right[:15]
def get(path,url):
    if not path.exists():
        r=requests.get(url,timeout=35)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path.read_bytes()
markup='--visible' in sys.argv
raw=get(cache/'release.md',source)
ref=list(fragments(raw.decode('utf8')))
assert len(ref)==1 and all(len(a)==15 for a in ref[0])
roster=[]
for ids in [3,4]:
    d=list(csv.DictReader((D/'blocks.csv').open()))[ids-1]
    span=d['start']+'..'+d['end']
    old=json.loads((cache/(span+'.json')).read_bytes())
    original={x['record']:x for x in old['items'] if any(a==56809779 for a,b in x['candidates'])}
    assert old['complete']
    pagekeys=set()
    for pg in old['pages']:
        n=pg['page'];path=cache/(('visible' if markup else 'repeat')+f'_{ids}_{n}.json')
        if not path.exists():
            r,data=page(span,n)
            result={'url':r.url,'sha256':hashlib.sha256(r.content).hexdigest(),'count':data['total_count'],'page':n,'dt':dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),'items':[]}
            for t in data['items']:
                detail=list(fragments(t.get('body') or ''))
                result['items'].append([t['id'],int(bool(detail)),int(ref[0] in detail),int(any(ref[0][0]==a for a,b in detail)),int(any(ref[0][1]==b for a,b in detail))])
            path.write_text(json.dumps(result),encoding='utf8')
        z=json.loads(path.read_bytes())
        assert z['count']==old['count'] and len(z['items'])==pg['n']
        checks=[t for t in z['items'] if t[0] in original]
        assert not pagekeys.intersection(t[0] for t in z['items'])
        pagekeys.update(t[0] for t in z['items'])
        roster.append(dict(cluster=ids,page=n,items=len(z['items']),links=len(checks),bots=sum(original[t[0]]['bot'] for t in checks),
               present=sum(t[1] for t in checks),both=sum(t[2] for t in checks),before=sum(t[3] for t in checks),after=sum(t[4] for t in checks),
               fetched=z['dt'],response_sha256=z['sha256'],source_sha256=hashlib.sha256(raw).hexdigest()))
        print(ids,n,len(checks),roster[-1]['both'],flush=True)
    assert pagekeys==set(v['record'] for v in old['items'])
    assert len(original)==sum(r['links'] for r in roster if r['cluster']==ids)
(D/'data').mkdir(exist_ok=True)
with (D/'data'/('visible_check.csv' if markup else 'duplicate_check.csv')).open('w',newline='') as fp:
    w=csv.DictWriter(fp,fieldnames=roster[0],lineterminator='\n');w.writeheader();w.writerows(roster)
print('jan',sum(t['links'] for t in roster),sum(t['both'] for t in roster))
