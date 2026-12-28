"""Exploratory search for logged labor on GitLab issues and on issues referenced for automatic closure."""
from collect import fetch,ROOT,cache,quote
import pandas as pd,json,hashlib,time,datetime
out=ROOT/'data'
flows=pd.read_csv(out/'flow.csv')
z=pd.read_csv(cache/'matched_private.csv')
allrows=[]
def capture(url,params):
    r,items=fetch(url,params)
    assert isinstance(items,list)
    return r,items
def check(pid,row,url,params):
    file=cache/f'issue_{pid}_{row}.json'
    if file.exists():return json.loads(file.read_bytes())
    positive=absent=zero=0
    hashes=[]
    seen=set()
    page=1
    try:
        while True:
            time.sleep(.8)
            r,batch=capture(url,dict(**params,page=page,per_page=50))
            hashes.append(hashlib.sha256(r.content).hexdigest())
            for x in batch:
                assert not x.get('confidential')
                assert x['id'] not in seen
                seen.add(x['id'])
                secs=(x.get('time_stats') or {}).get('total_time_spent')
                if secs is None:absent+=1
                elif secs>0:positive+=1
                else:
                    assert secs==0
                    zero+=1
            if len(batch)<50 and not r.headers.get('x-next-page'):break
            page+=1
        status='ok'
    except Exception as e:
        status=type(e).__name__
        print(pid,row,str(e)[:70])
    result=dict(pid=pid,row=row,status=status,issues=len(seen),absent=absent,zero=zero,positive=positive,sha256='|'.join(hashes),utc=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
    if status=='ok':file.write_text(json.dumps(result))
    return result
for r in flows[flows.platform=='GitLab'].itertuples():
    base='https://'+r.host+'/api/v4/projects/'+quote(r.project,safe='')
    for v in z[(z.source==r.pid)&(z.merged==1)].itertuples():
        allrows.append(check(r.pid,v.row,base+f'/merge_requests/{v.key}/closes_issues',{}))
    params=dict(scope='all',search='stackoverflow.com',created_after='2015-01-01T00:00:00Z',created_before='2024-01-01T00:00:00Z',order_by='created_at',sort='asc')
    allrows.append(check(r.pid,0,base+'/issues',params))
    print(r.pid,allrows[-1]['status'],allrows[-1]['issues'],allrows[-1]['positive'],flush=True)
d=pd.DataFrame(allrows)
d.to_csv(out/'issue_time.csv',index=False)
print(d.groupby([d.row>0,d.status]).sum(numeric_only=True))
