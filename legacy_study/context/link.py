"""Link the 2026 merged sample to the archive and redact raw identifiers. Local-only cache."""
import pandas as pd,duckdb,sys,json,collections,re,csv,datetime
from pathlib import Path
C=Path(sys.argv[1]).resolve()
b=Path(sys.argv[2]).resolve()
V=Path(sys.argv[3]).resolve()
D=Path(__file__).resolve().parent
O=D/'data';O.mkdir(exist_ok=True)
def write(t,name):t.to_csv(O/(name+'.csv'),index=False,lineterminator='\n')
items=[];cand=[];pages=[];flow=[]
for index,block in enumerate(csv.DictReader((D/'blocks.csv').open()),1):
    fn=block['start']+'..'+block['end']
    info=json.loads((C/(fn+'.json')).read_bytes())
    assert info['complete'] and len(info['items'])==info['count'],fn
    flow.append(dict(cluster=index,month=block['month'],hits=info['count']))
    pages.extend(dict(cluster=index,**r) for r in info['pages'])
    for item in info['items']:
        row=len(items)
        assert block['start']<=item['created'][:10]<=block['end']
        items.append(dict(cluster=index,row=row,**{k:item[k] for k in ['project','record','bot','maintenance','literal','early_update','title','created']}))
        if not item['literal']:continue
        for aid,q in item['candidates']:
            if 0<aid<2**31 and 0<=q<2**31:cand.append(dict(row=row,aid=aid,q=q))
u=pd.DataFrame(items);assert u.record.is_unique
links=pd.DataFrame(cand)
con=duckdb.connect(config={'threads':4,'memory_limit':'3GB'})
con.register('links',links)
def sql(q):return con.sql(q.replace('{b}',b.as_posix().replace("'","''")).replace('{C}',C.as_posix().replace("'","''"))).df()
q=sql("""select l.*, h.post_type_id=2 and (q=0 or q=parent_id) valid,f.posted,f.score,f.tags
    from links l left join '{b}/posts.parquet' h on h.post_id=l.aid
    left join '{C}/tagged.parquet' f using(aid)""")
assert len(q)==len(links)
typed=q[q.valid.fillna(False)].drop_duplicates(['row','aid'])
unique=typed[~typed.row.duplicated(keep=False)]
z=unique[unique.posted.notna()].merge(u,on='row',validate='1:1').sort_values(['created','record']).reset_index(drop=True)
prev=pd.read_csv(V/'linked_private.csv')
prior=set(pd.read_csv(D.parent/'panel/panel.csv').query("platform=='GitHub'").project.str.lower())|set(prev.project)
for i,f in enumerate(flow,1):
    s=u[u.cluster==i]
    f.update(literal=int(s.literal.sum()),explicit=int(s.row.isin(links.row).sum()),valid=int(s.row.isin(typed.row).sum()),unique=int(s.row.isin(unique.row).sum()),eligible=sum(z.cluster==i))
write(pd.DataFrame(flow),'flow')
write(pd.DataFrame(pages),'manifest')
z['prior_repo']=z.project.isin(prior)
z['prior_answer']=z.aid.isin(prev.aid)
z['repository']=pd.factorize(z.project)[0]+1
z['answer']=pd.factorize(z.aid)[0]+1
hist=sql("""select * from '{C}/tag_hist.parquet' order by term,score desc""")
freq=hist.groupby('term').n.sum().to_dict()
def tags(title):
    clean=re.sub(r'(?i)(?:https?://|www\.|(?:\w+\.)*stackoverflow\.com/)\S+',' ',title)
    candidates={k for k in re.findall('[a-z0-9]+',clean.lower()) if not k.isdigit() and len(k)>=2 and freq.get(k,0)>=1000}
    return min(candidates,key=lambda k:(-freq[k],k)) if candidates else ''
z['key']=z.title.map(tags)
z['bodyless']=~z.title.str.contains(r'stackoverflow\.com',case=False)
z['order']=range(1,len(z)+1)
z['probe']=z.key.shift(-1,fill_value=z.key.iloc[0])
keys={k:i+1 for i,k in enumerate(sorted(set(z.key)-{''}))}
for col in ('key','probe'):
    z[col+'_match']=[int(bool(k) and k in v.split('|')) for k,v in zip(z[col],z.tags)]
    z[col+'_id']=z[col].map(lambda k:keys.get(k,0))
z.to_csv(C/'linked_private.csv',index=False)
out=hist[hist.term.isin(keys)].copy()
out['tag']=out.term.map(keys)
write(out[['tag','score','n','m']].sort_values(['tag','score']),'frequencies')
cols='order cluster repository answer posted score maintenance bot early_update prior_repo prior_answer bodyless key_id key_match probe_id probe_match'.split()
write(z[cols].astype(int),'targets')
# Match matrix restricted to the separate non-Bot comparison. Keep indices only.
sub=z[z.bot==0]
matrix=[]
for order,terms in zip(sub.order,sub.tags):
    available=set(terms.split('|'))
    for tag in set(sub.key)-{''}:
        if tag in available:matrix.append([order,keys[tag]])
write(pd.DataFrame(sorted(matrix),columns=['order','tag']),'matches')
print(pd.DataFrame(flow).sum(numeric_only=True))
print('repos',z.repository.nunique(),'answers',z.answer.nunique(),'distinct title tags',len(keys),'coverage',sum(z.key_id>0))
print(z.groupby('bot').agg(n=('answer','size'),different=('answer','nunique'),hits=('key_match','sum'),maint=('maintenance','sum'),scores=('score','median')))
print('Largest repeated answer',z.groupby('answer').size().max())
