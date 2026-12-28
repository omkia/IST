"""Check recorded merge states separately and collect path flags only. No patch retention."""
from collect import fetch,ROOT,cache,quote
import pandas as pd,re,json,hashlib,time,datetime
from concurrent.futures import ThreadPoolExecutor
out=ROOT/'data'
flows=pd.read_csv(out/'flow.csv')
z=pd.read_csv(cache/'matched_private.csv')
def get(route,params):
    r,rows=fetch(route,params)
    return rows,dict(sha256=hashlib.sha256(r.content).hexdigest(),utc=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
def check():
    gh=flows[flows.platform=='GitHub'].reset_index(drop=True)
    for i in range(0,len(gh),4):
        b=gh.iloc[i:i+4]
        path=cache/f'check{i}.json'
        if path.exists():continue
        time.sleep(6.5)
        q=' '.join('repo:'+p for p in b.project)+' is:pr is:merged in:title,body "stackoverflow.com" created:2015-01-01..2023-12-31'
        page=1;rows=[];meta=[]
        while True:
            d,m=get('https://api.github.com/search/issues',dict(q=q,page=page,per_page=100,sort='created',order='asc'))
            assert not d['incomplete_results'] and d['total_count']<=1000
            meta.append(m)
            rows.extend((x['repository_url'].split('/repos/')[-1].lower(),x['number']) for x in d['items'])
            if len(rows)>=d['total_count']:break
            assert d['items']
            page+=1
            time.sleep(6.5)
        assert len(set(rows))==len(rows)==d['total_count']
        res=[]
        for r in b.itertuples():
            items=json.loads((cache/(r.pid+'.json')).read_bytes())['items']
            a={x['key'] for x in items if x['merged']}
            bset={key for proj,key in rows if proj==r.project.lower()}
            res.append(dict(pid=r.pid,main_count=len(a),check_count=len(bset),discrepant=len(a^bset)))
        assert sum(x['check_count'] for x in res)==len(rows)
        print(i,res,flush=True)
        path.write_text(json.dumps(dict(summary=res,meta=meta)))
def paths():
    for v in z.merge(flows[['pid','project','host','platform']],left_on='source',right_on='pid').sort_values(['platform','row'],ascending=[False,True]).itertuples():
        gh=v.platform=='GitHub'
        if not v.merged or (gh and not v.maintenance):continue
        f=cache/f'paths{v.row}.json'
        if f.exists():continue
        try:
            if gh:
                route=f'https://api.github.com/repos/{v.project}/pulls/{v.key}/files'
            else:
                base=f'https://{v.host}/api/v4/projects/'+quote(v.project,safe='')+f'/merge_requests/{v.key}'
                item,detail=get(base,{})
                assert item['state']=='merged' and item['iid']==v.key
                assert (item.get('time_stats') or {}).get('total_time_spent')==0
                route=base+'/diffs'
            page=1;names=[];meta=[]
            while True:
                batch,m=get(route,dict(per_page=100,page=page))
                meta.append(m)
                assert isinstance(batch,list)
                names.extend(x['filename' if gh else 'new_path'].lower() for x in batch)
                if len(batch)<100:break
                page+=1
                time.sleep(1)
            assert names
            test=r'(^|[/_.-])(tests?|testing|specs?|__tests__)([/_.-]|$)|(?:test|spec)\.[^./]+$'
            code=r'\.(py|pyx|cs|rs|ts|tsx|js|jsx|dart|php|go|rb|c|cc|cpp|cxx|cu|h|hpp|m|mm|java|swift|kt|scala|sh|cmake|f|f90)$'
            nt=sum(bool(re.search(test,p)) for p in names)
            nc=sum(bool(re.search(code,p)) and not re.search(test,p) for p in names)
            res=dict(row=v.row,files=len(names),test_paths=nt,other_source_paths=nc,sha256='|'.join(t['sha256'] for t in meta),utc=meta[0]['utc'],detail_sha256='' if gh else detail['sha256'])
            print(v.pid,v.row,len(names),nt,nc,flush=True)
            f.write_text(json.dumps(res))
        except Exception as e:print(v.pid,v.row,'error',type(e).__name__,str(e)[:65],flush=True)
        time.sleep(1)
if __name__=='__main__':
    assert __debug__
    with ThreadPoolExecutor(2) as ex:list(ex.map(lambda f:f(),[check,paths]))
    out1=[];out2=[]
    for f in sorted(cache.glob('check*.json')):
        d=json.loads(f.read_bytes())
        out1+=d['summary']
        out2.extend(dict(block=f.stem,page=i,**v) for i,v in enumerate(d['meta'],1))
    pd.DataFrame(out1).sort_values('pid').to_csv(out/'crosscheck.csv',index=False)
    pd.DataFrame(out2).to_csv(out/'crosscheck_manifest.csv',index=False)
    pd.DataFrame([json.loads(f.read_bytes()) for f in cache.glob('paths*.json')]).sort_values('row').to_csv(out/'paths.csv',index=False)
