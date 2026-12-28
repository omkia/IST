"""Public title and description search. Cache a reduced item record privately, no account fields."""
from pathlib import Path
import requests,json,time,sys,hashlib,datetime
D=Path(__file__).resolve().parent
cache=D.parents[1]/'analysis/cache/legacy/field'
cache.mkdir(parents=True,exist_ok=True)
for resource in ['merge_requests','issues']:
    target=cache/(resource+'.json')
    if target.exists():
        print('cached',resource,len(json.loads(target.read_bytes())));continue
    out=[]
    base='https://gitlab.com/api/v4/projects/278964/'+resource
    page=1
    while True:
        params={'scope':'all','search':'stackoverflow.com','created_after':'2015-01-01T00:00:00Z','created_before':'2024-01-01T00:00:00Z','per_page':50,'page':page,'order_by':'created_at','sort':'asc'}
        for i in range(6):
            try:
                r=requests.get(base,params=params,timeout=(15,60))
                if r.status_code==429:
                    time.sleep(int(r.headers.get('Retry-After','60')));continue
                r.raise_for_status()
                result=r.json()
                assert isinstance(result,list)
                break
            except Exception as e:
                print(str(e)[:135],flush=True);time.sleep(i+2)
        else:raise RuntimeError('No complete page')
        if page==1:total=int(r.headers['x-total'])
        assert total==int(r.headers['x-total'])
        for x in result:
            assert x['project_id']==278964 and not x.get('confidential')
            out.append({k:x.get(k) for k in ['iid','title','description','created_at','updated_at','labels','state','closed_at','merged_at','time_stats','merge_commit_sha']})
        print(resource,page,len(out),total,flush=True)
        if not r.headers.get('x-next-page'):break
        assert int(r.headers['x-next-page'])==page+1
        page+=1
        time.sleep(2)
    assert len(out)==len({o['iid'] for o in out})==total
    target.write_text(json.dumps(out,ensure_ascii=False),encoding='utf8')
    print(hashlib.sha256(target.read_bytes()).hexdigest(),flush=True)
    time.sleep(1)
