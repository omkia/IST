"""Reacquire linked public descriptions for a local context check. Never distribute excerpts."""
from collect import fetch,ROOT,cache
import pandas as pd,json,hashlib,time,re
from link_parser import links
d=pd.read_csv(cache/'matched_private.csv')
z=d[d.merged==1]
manifest=pd.read_csv(ROOT/'data/manifest.csv')
for pid,g in z.groupby('source'):
    path=cache/f'context_{pid}.json'
    if path.exists():continue
    rows=[]
    for url in manifest.loc[manifest.pid==pid,'url']:
        gh='api.github.com' in url
        time.sleep(6.5 if gh else 1)
        r,raw=fetch(url,{})
        batch=raw['items'] if gh else raw
        for x in batch:
            k=x['number' if gh else 'iid']
            if k not in set(g.key):continue
            v=g[g.key==k].iloc[0]
            text=x['title']+' '+(x.get('body' if gh else 'description') or '')
            assert any(a==v.aid for a,q in links(text))
            flat=re.sub(r'\s+',' ',text)
            chunks=[flat[max(0,m.start()-165):m.end()+135] for m in re.finditer(r'(?i)stackoverflow\.com/(?:a|questions)/[^\s]+',flat) if str(v.aid) in m[0]]
            rows.append(dict(row=int(v.row),title=x['title'][:115],chunks=chunks,sha256=hashlib.sha256(text.encode()).hexdigest()))
    assert len(rows)==len(g)
    path.write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
    print(pid,len(g),flush=True)
