"""Reconstruct selected public post versions in a private cache, via Stack Exchange API 2.3."""
from pathlib import Path
import os,json,csv,datetime as dt,hashlib,time,sys,requests,duckdb
base=Path(__file__).resolve().parents[2]
os.chdir(base)
review=Path('analysis/cache/legacy/review')
cache=review/'history';cache.mkdir(parents=True,exist_ok=True)
cut=int(dt.datetime(2024,1,1,tzinfo=dt.timezone.utc).timestamp())
api='https://api.stackexchange.com/2.3/'
session=requests.Session()
session.headers.update({'User-Agent':'Software-archive-audit/1.0 (academic history verification)'})
def cases():
    ids={int(r['coordinator_link'].split('/')[-1]):r['case'] for r in csv.DictReader((review/'coordinator_only.csv').open())}
    assert len(ids)==180
    q=duckdb.sql(f"""select a.post_id,a.parent_id,epoch(a.creation_date)::bigint,epoch(q.creation_date)::bigint
      from 'analysis/cache/posts.parquet' a join 'analysis/cache/posts.parquet' q on q.post_id=a.parent_id
      where a.post_type_id=2 and q.post_type_id=1 and a.post_id in ({','.join(map(str,ids))}) order by 1""").fetchall()
    assert len(q)==180
    return [{'case':ids[i],'a':i,'q':j,'adate':t,'qdate':u} for i,j,t,u in q]
def fetch(group,page):
    for trial in range(5):
        try:
            time.sleep(1.2+trial*2)
            r=session.get(api+'posts/'+';'.join(map(str,group))+'/revisions',
                params=dict(site='stackoverflow',pagesize=100,page=page,filter='withbody'),timeout=(15,35))
            if r.status_code in (400,403,429):raise ValueError(r.text[:200])
            r.raise_for_status()
            raw=r.json()
            if raw.get('backoff'):time.sleep(raw['backoff']+1)
            assert 'items' in raw and 'has_more' in raw
            if raw.get('quota_remaining',30)<5:raise ValueError('Quota almost exhausted')
            for z in raw['items']:
                assert z['post_id'] in group
                z.pop('user',None);z.pop('comment',None)
            return raw
        except requests.RequestException:
            if trial==4:raise
def main():
    rows=cases()
    (review/'linked.json').write_text(json.dumps(rows,sort_keys=True),encoding='utf8')
    ids=sorted({a[k] for a in rows for k in ['a','q']})
    for j in range(0,len(ids),30):
        group=ids[j:j+30];i=1
        while True:
            path=cache/f'batch{j//30:02d}-{i:02d}.json'
            if not path.exists():
                if '--fetch' not in sys.argv:raise RuntimeError('Missing revision page. Enable --fetch for network access.')
                z=fetch(group,i);z['ids']=group;z['collected']=dt.datetime.now(dt.timezone.utc).isoformat()
                path.write_text(json.dumps(z,ensure_ascii=False),encoding='utf8')
            z=json.loads(path.read_bytes());assert z['ids']==group
            print(path.name,len(z['items']),z['quota_remaining'],flush=True)
            if not z['has_more']:break
            i+=1
            if i>30:raise RuntimeError('pagination check')
    print('done',len(ids))
if __name__=='__main__':main()
