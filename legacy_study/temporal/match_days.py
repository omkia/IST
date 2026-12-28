"""Link day-sampled merged requests to the frozen archive. Use a private cache, never release raw API records."""
import pandas as pd,duckdb,sys,json
from pathlib import Path
base=Path(sys.argv[1]).resolve().as_posix().replace("'","''")
cache=Path(sys.argv[2])
D=Path(__file__).resolve().parent
dst=D/'data'
dst.mkdir(exist_ok=True)
original=set(pd.read_csv(sys.argv[3]).query("platform=='GitHub'").project.str.lower())
assert len(original)==20
items=[];cand=[];pages=[];flow=[]
for day in (D/'dates.csv').read_text().splitlines()[1:]:
    info=json.loads((cache/(day+'.json')).read_bytes())
    assert info['complete'] and len(info['items'])==info['count'],day
    flow.append(dict(date=day,hits=info['count']))
    pages.extend(dict(date=day,**r) for r in info['pages'])
    for item in info['items']:
        row=len(items)
        items.append(dict(date=day,row=row,old=int(item['project'] in original),**{k:item[k] for k in ['project','record','bot','maintenance','literal','early_update']}))
        if not item['literal']:continue
        for aid,q in item['candidates']:
            if 0<aid<2**31 and 0<=q<2**31:cand.append(dict(row=row,aid=aid,q=q))
u=pd.DataFrame(items)
assert u.record.is_unique
links=pd.DataFrame(cand)
con=duckdb.connect(config={'threads':4,'memory_limit':'3GB'})
con.register('links',links)
archive=(cache/'frozen.parquet').resolve().as_posix().replace("'","''")
q=con.sql(f"""select l.*, h.post_type_id=2 and (q=0 or q=parent_id) valid,
          f.posted,f.recent,f.lifetime
          from links l left join '{base}/posts.parquet' h on h.post_id=l.aid
          left join '{archive}' f using(aid)""").df()
assert len(q)==len(links)
typed=q[q.valid.fillna(False)].drop_duplicates(['row','aid'])
unique=typed[~typed.row.duplicated(keep=False)]
z=unique[unique.posted.notna()].merge(u,on='row',validate='1:1').sort_values('row')
z['answer']=pd.factorize(z.aid)[0]+1
z['repository']=pd.factorize(z.project)[0]+1
z.to_csv(cache/'linked_private.csv',index=False)
for d in flow:
    sub=u[u.date.eq(d['date'])]
    d.update(literal=int(sub.literal.sum()),explicit=int(sub.row.isin(links.row).sum()),valid=int(sub.row.isin(typed.row).sum()),unique=int(sub.row.isin(unique.row).sum()),eligible=int(sub.row.isin(z.row).sum()))
pd.DataFrame(flow).to_csv(dst/'flow.csv',index=False,lineterminator='\n')
pd.DataFrame(pages).to_csv(dst/'manifest.csv',index=False,lineterminator='\n')
out=z[['date','repository','answer','old','posted','recent','lifetime','maintenance','bot','early_update']].copy()
out['month']=out.date.str[:7]
out['day']=out.date.map({v['date']:i for i,v in enumerate(flow,1)})
out=out.drop(columns='date')
for c in out.columns:
    if c!='month':out[c]=out[c].astype(int)
out.sort_values(['month','repository','answer']).to_csv(dst/'requests.csv',index=False,lineterminator='\n')
print(pd.DataFrame(flow).sum(numeric_only=True))
print('repos',out.repository.nunique(),'answers',out.answer.nunique(),'new repos',out[out.old==0].repository.nunique())
print(out[['maintenance','bot','early_update','posted']].sum())
