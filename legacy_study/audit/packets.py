"""Build differently ordered, masked text packets. Raw material and all keys stay private."""
from revisions import review,cache,cut,dt,csv,json,hashlib
import re,html
from bs4 import BeautifulSoup
from collections import defaultdict,Counter
from pathlib import Path
out=Path('legacy_study/audit/results')
out.mkdir(exist_ok=True,parents=True)
def plain(body):
    tree=BeautifulSoup(body,'html.parser')
    for el in tree.find_all('img'):el.replace_with('[image omitted]')
    for el in tree.find_all('br'):el.replace_with('\n')
    for el in tree.find_all('a'):
        link=el.get('href','')
        site=re.search(r'(stackoverflow|stackexchange|superuser|serverfault)\.',link,re.I)
        if site:el.replace_with('[site link]')
        elif re.search(r'(docs\.|developer\.|learn\.|man[17]\.|\.org/(docs?|manual|reference)/)',link) and link.startswith('https://') and '?' not in link:
            el.replace_with(el.get_text()+' ('+link+')')
    for tab in tree.find_all('table'):
        tab.replace_with('\n'+'\n'.join(' | '.join(c.get_text(' ',strip=True) or '–' for c in r.find_all(['td','th'])) for r in tab.find_all('tr'))+'\n')
    for el in tree.find_all(['p','pre','blockquote','li','h1','h2','h3','tr']):el.insert_before('\n');el.insert_after('\n')
    for node in list(tree.find_all(string=True)):
        if not node.find_parent(['code','pre']):
            node.replace_with(re.sub(r'(?<![\w$])@[\w.-]{2,}(?=[, :!])','[mention]',str(node)))
    s=tree.get_text().replace('\r','')
    s=re.sub(r'(?i)https?://\S*(?:stackoverflow|stackexchange|superuser|serverfault)\.\S*','[site link]',s)
    s=re.sub(r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}','[contact]',s)
    return re.sub(r'\n{3,}','\n\n',s).strip()
def packetize():
    rows=json.loads((review/'linked.json').read_bytes())
    nums=sorted({a[k] for a in rows for k in ['a','q']})
    rev=defaultdict(list);pages=[]
    for j in range(0,len(nums),30):
        k=0
        while True:
            k+=1
            path=cache/f'batch{j//30:02d}-{k:02d}.json'
            if not path.exists():raise RuntimeError('Missing revision page '+path.name)
            data=json.loads(path.read_bytes());assert data['ids']==nums[j:j+30]
            for z in data['items']:
                assert z['post_id'] in data['ids']
                if z['creation_date']<cut and z.get('revision_number',0)>0:rev[z['post_id']].append(z)
            pages.append((path.name,data['collected'],len(data['items']),hashlib.sha256(path.read_bytes()).hexdigest()))
            if not data['has_more']:break
    def write(file,fields,table):
        with file.open('w',encoding='utf8',newline='') as h:
            w=csv.writer(h,lineterminator='\n');w.writerow(fields.split());w.writerows(table)
    write(review/'pages.csv','file fetched count sha256',pages)
    def version(i,t,role):
        items=sorted(rev[i],key=lambda z:z['revision_number'])
        if not items:return None,'missing'
        if [z['revision_number'] for z in items]!=list(range(1,1+len(items))):return None,'numbering'
        if any(z['post_type']!=role for z in items):return None,'type'
        if abs(items[0]['creation_date']-t)>1:return None,'clock'
        if any(z['creation_date']<a['creation_date'] for a,z in zip(items,items[1:])):return None,'order'
        current={};meta={}
        for z in items:
            for field in ('title','body','tags'):
                if field in z:
                    current[field]=z[field]
                    meta[field]=(z['revision_guid'],z['revision_number'],z['creation_date'],z.get('content_license',''))
        if not current.get('body') or role=='question' and not current.get('title'):return None,'incomplete'
        return (current,meta),'ok'
    packets={};log=[];vers={}
    for row in rows:
        a,ar=version(row['a'],row['adate'],'answer');q,qr=version(row['q'],row['qdate'],'question')
        ident=row['case']
        if not a or not q:
            text='Historical material unavailable.';print(ident,ar,qr)
        else:
            title=html.unescape(q[0]['title'])
            tags=' '.join(q[0].get('tags',[]))
            text=title+' ['+tags+']\nQuestion\n'+plain(q[0]['body'])+'\nAnswer\n'+plain(a[0]['body'])
            vers[ident]={'answer':a[1],'question':q[1]}
        packets[ident]=f'=== {ident} ===\n'+text+'\n'
        log.append((ident,ar,qr,len(text),hashlib.sha256(text.encode()).hexdigest()))
    write(review/'material.csv','case answer question length sha256',log)
    (review/'versions.json').write_text(json.dumps(vers,indent=2))
    for n in (1,2):
        folder=review/f'pass{n}';folder.mkdir(exist_ok=True)
        order=[z['case'] for z in csv.DictReader((review/f'rater_{n}.csv').open())]
        assert len(order)==len(set(order))==len(packets)==180
        for i in range(0,180,10):
            (folder/f'packet{i//10+1:02}.txt').write_text('\n'.join(packets[r] for r in order[i:i+10]),encoding='utf8')
    (review/'masked.json').write_text(json.dumps(packets,ensure_ascii=False),encoding='utf8')
    print(len(pages),len(nums),len(vers),sum(len(s) for s in packets.values()),max(map(len,packets.values())))
    print('issues',Counter((z[1],z[2]) for z in log))
    write(out/'material.csv','cases available unique_posts api_pages pre_cut_numbered_revisions all_returned_events',
          [[len(rows),len(vers),len(nums),len(pages),sum(map(len,rev.values())),sum(x[2] for x in pages)]])
if __name__=='__main__':packetize()
