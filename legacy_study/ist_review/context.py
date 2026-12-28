"""Inspect surviving pre-cutoff comments. Never export authors, post IDs, scores or comment bodies."""
from pathlib import Path
import duckdb,csv,os,json,subprocess,re,hashlib,time,datetime
from bs4 import BeautifulSoup
D=Path(__file__).resolve().parent
os.chdir(D.parents[1])
p=Path('analysis/cache/legacy/review')
out=Path('analysis/cache/legacy/ten')
out.mkdir(exist_ok=True,parents=True)
cases={r['case'] for r in csv.DictReader((p/'private_decisions.csv').open(encoding='utf-8-sig')) if r['synthesis']=='indeterminate'}
assert len(cases)==10
key={r[k]:(r['case'],k) for r in json.loads((p/'linked.json').read_bytes()) if r['case'] in cases for k in ('q','a')}
assert len(key)==20
def fetch(page):
    url='https://api.stackexchange.com/2.3/posts/'+';'.join(map(str,sorted(key)))+'/comments?site=stackoverflow&sort=creation&order=asc&todate=1704067199&pagesize=100&filter=withbody&page='+str(page)
    data=json.loads(subprocess.check_output(['curl','-fsSL','--max-time','35','--retry','1',url]))
    assert 'items' in data and data.get('quota_remaining',30)>=5
    time.sleep(data.get('backoff',1)+1)
    return data
owners=duckdb.sql(f"select post_id,owner_user_id from 'analysis/cache/posts.parquet' where post_id in ({','.join(map(str,key))})").fetchall()
op={key[i][0]:int(uid) for i,uid in owners if key[i][1]=='q' and uid and uid>0}
path=out/'attribution.json'
if not path.exists():
    rows=[];seen=set()
    for page in range(1,21):
        data=fetch(page)
        for o in data['items']:
            assert o['creation_date']<1704067200 and o['comment_id'] not in seen
            seen.add(o['comment_id'])
            case,kind=key[o['post_id']]
            v=BeautifulSoup(o['body'],'html.parser').get_text(' ',strip=True)
            v=re.sub(r'https?://\S+|@\S+','[omitted]',v)
            match=(o.get("owner",{}).get("user_id")==op[case]) if case in op and "user_id" in o.get("owner",{}) else None
            rows.append([case,kind,datetime.datetime.fromtimestamp(o['creation_date'],datetime.timezone.utc).date().isoformat(),v,match])
        if not data['has_more']:break
    else:raise ValueError('incomplete')
    path.write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
rows=json.loads(path.read_bytes())
(D/'results').mkdir(exist_ok=True)
with (D/'results/comment_counts.csv').open('w',encoding='utf8',newline='') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(['case','question','answer','matched_question_owner','unknown_author'])
    for c in sorted(cases):w.writerow([c]+[sum(t[0]==c and t[1]==k for t in rows) for k in ['q','a']]+[sum(t[0]==c and t[4] is z for t in rows) for z in [True,None]])
print(len(rows),hashlib.sha256(path.read_bytes()).hexdigest())
