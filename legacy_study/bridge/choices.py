from pathlib import Path
import duckdb as db,json,re,pandas as pd,html,hashlib
C=Path("analysis/cache/legacy/bridge")
K=pd.read_csv(C.parent/'review/coordinator_only.csv')
K['aid']=K.coordinator_link.str.split('/').str[-1].astype(int)
D=db.connect(config={'threads':5,'memory_limit':'3GB'})
D.register('keys180',K[['aid']])
H=D.sql("""with h as (select aid,owner_user_id owner,parent_id from keys180 join 'analysis/cache/posts.parquet' on aid=post_id)
select h.*,q.owner_user_id asker,coalesce(q.accepted_answer_id=aid,false) same, v.n,v.day1 from h join 'analysis/cache/posts.parquet' q on q.post_id=h.parent_id
left join (select post_id,count(*) n,min(creation_date) day1 from 'analysis/cache/votes.parquet' where vote_type_id=1 and post_id in (select aid from keys180) group by post_id) v on v.post_id=h.aid""").df()
assert len(H)==180 and H.aid.is_unique
H.to_csv(C/'choices.csv',index=False)
print(H.groupby(['same','n'],dropna=False).size())
own=dict(zip(H.aid,H.owner))
def tidy(text):
    return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',text))).strip()
def pick(t):
    return re.search(r"\b(?:me|my|mine|we|our|us|i|i'm|i've|i'd|i'll)\b",t,re.I) and re.search(r"\b(?:work\w*|fail\w*|succeed\w*|solv\w*|correct\w*|help\w*|fix\w*|error\w*|broke\w*|break\w*|sav\w*|tried|issue\w*|problem\w*|exception\w*|success\w*|result\w*|trick|solution\w*|resolv\w*|trouble\w*|getting|got|throws?|wasted|hours?|minutes?)\b",t,re.I)
rows=[]
for f in sorted(C.glob('so_*json')):
    for r in json.loads(f.read_bytes())['items']:
        a=r['post_id'];uid=r['owner'].get('user_id',-1)
        txt=tidy(r['body']).replace('’',"'")
        rows.append((a,r['comment_id'],int(r['creation_date']<1704067200),uid,int(uid>0 and uid!=own[a]),int(bool(pick(txt))),int(r['edited']),txt))
v=pd.DataFrame(rows,columns='aid cid early uid outsider screen edited body'.split())
assert v.cid.is_unique and set(v.aid)<=set(H.aid)
v=v.sort_values('cid',key=lambda a:a.map(lambda i:hashlib.sha256((str(i)+'reports17').encode()).hexdigest()))
v['serial']=((v.screen*v.outsider).cumsum()*(v.screen*v.outsider))
v.to_csv(C/'allcomments.csv',index=False)
print(v.groupby(['early','outsider','screen']).size())
with (C/'read.txt').open('w',encoding='utf8') as f:
    for t in v[v.serial>0].itertuples():
        f.write(str(t.serial)+' '+t.body+'\n')
