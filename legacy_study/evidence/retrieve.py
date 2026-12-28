"""Recheck the public documents. Saves local evidence only, never takes URLs from posts."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime, timezone
from hashlib import sha256
from bs4 import BeautifulSoup
import csv, subprocess, json, re, sys, tempfile
D=Path(__file__).resolve().parent
cache=D.parents[1]/'analysis/cache/legacy/evidence/sources'
cache.mkdir(parents=True,exist_ok=True)
def digest(b):return sha256(b).hexdigest()
def norm(t):return ' '.join(t.split())
def fetch(url):
    key=digest(url.split('#')[0].encode())
    record=cache/(key+'.json')
    if record.exists():return json.loads(record.read_text(encoding='utf8'))
    path=cache/(key+'.response')
    p=subprocess.run(['curl','-fsSL','--proto','=https','--proto-redir','=https','--max-time','24','--connect-timeout','8','--retry','1','-o',str(path),'-w','%{url_effective}',url.split('#')[0]],capture_output=True,encoding='utf8',errors='replace')
    if p.returncode:return dict(error=p.stderr[:100])
    data=path.read_bytes()
    if data.startswith(b'%PDF'):
        txt=subprocess.check_output(['pdftotext','-enc','UTF-8',str(path),'-']).decode('utf8')
        title=url.split('/')[-1]
    elif 'raw.githubusercontent.com' in url or url.endswith('.txt'):txt=data.decode('utf8','replace');title=url.split('/')[-1]
    else:
        html=BeautifulSoup(data,'html.parser',from_encoding='utf-8')
        title=html.title.get_text(strip=True) if html.title else url.split('/')[-1]
        for tag in html.select('nav,script,style,footer'):tag.decompose()
        txt=(html.find('main') or html).get_text(' ',strip=True)
    obj=dict(final=p.stdout,title=norm(title),sha256=digest(data),utc=datetime.now(timezone.utc).isoformat(timespec='seconds'),body=norm(txt))
    if len(obj['body'])>300:record.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8')
    return obj
def run():
    rows=[r.split('|') for r in (D/'sources.txt').read_text(encoding='utf8').splitlines() if r]
    # A separate reading log covers sources read via web tools where curl did not retrieve the document.
    manual={r['url']:r for r in csv.DictReader((D/'web.csv').open(encoding='utf8'))}
    urls=sorted(set(u.split('#')[0] for _,u,_ in rows if u not in manual))
    with ThreadPoolExecutor(8) as pool:data=dict(zip(urls,pool.map(fetch,urls)))
    out=[]
    for case,url,needle in rows:
        if url in manual:
            r=manual[url]
            assert case==r['case']
            out.append([case,url,needle,r['title'],'','',r['date'],None,r['method']])
            continue
        rec=data[url.split('#')[0]]
        body=rec.get('body','')
        matches=[m.start() for m in re.finditer(re.escape(needle.split('~')[0]),body,re.I)]
        occ=int(needle.split('~')[1]) if '~' in needle else 1
        found=len(matches)>=occ
        if not found or '--all' in sys.argv or case in sys.argv:
            focus=matches[occ-1] if found else 0
            print(case, 'OK' if found else 'MISS',rec.get('error',body[max(0,focus-45):focus+175] if found else needle+' '+rec.get('title','')[:45]))
        out.append([case,url,needle,*[rec.get(k,'') for k in ('title','final','sha256','utc')],int(found),'curl'])
    report=cache/'retrieval.csv'
    with report.open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f);w.writerow(['case','url','locator','source_title','resolved','sha256','retrieved_utc','located','method']);w.writerows(out)
    print(len(out),'readings',len(urls),'documents',sum(r[-2] or 0 for r in out),'located')
if __name__=='__main__':run()
