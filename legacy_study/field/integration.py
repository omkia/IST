"""Independent confirmation of the existence of the recorded merge SHA, without saving code or author details."""
import json,requests,time,pandas as pd,concurrent.futures as cf
from pathlib import Path
D=Path(__file__).resolve().parent
cache=D.parents[1]/'analysis/cache/legacy/field'
z=pd.read_csv(cache/'linked.csv')
x=json.loads((cache/'merge_requests.json').read_bytes())
ids=set(z.loc[(z.source=='mr')&z.done,'key'].astype(int))
a=[t for t in x if t['iid'] in ids]
assert len(ids)==len(a) and all(t['merge_commit_sha'] for t in a)
def confirm(t):
    sha=t['merge_commit_sha']
    p=cache/(str(t['iid'])+'.commit.json')
    if p.exists():return json.loads(p.read_bytes())
    for i in range(4):
        try:
            r=requests.get('https://gitlab.com/api/v4/projects/278964/repository/commits/'+sha,params={'stats':'false'},timeout=(12,28))
            if r.status_code==429:
                time.sleep(int(r.headers.get('Retry-After','60')));continue
            r.raise_for_status()
            z=r.json()
            assert z['id']==sha
            out=dict(key=t['iid'],parents=len(z['parent_ids']),committed=z['committed_date'],merged=t['merged_at'])
            p.write_text(json.dumps(out))
            time.sleep(1)
            print('match',t['iid'],flush=True)
            return out
        except requests.RequestException:time.sleep(2+i)
    return dict(key=t['iid'],parents=-1,committed='',merged=t['merged_at'])
with cf.ThreadPoolExecutor(3) as pool:a=list(pool.map(confirm,a))
df=pd.DataFrame(a)
df.to_csv(cache/'integrations.csv',index=False)
print(df.parents.value_counts())
