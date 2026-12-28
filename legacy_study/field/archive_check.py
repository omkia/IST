"""Authenticate the two SO 7z inputs against the April catalog. No full re-extraction implied."""
import sys,hashlib,csv,json
from pathlib import Path
from datetime import datetime,timezone
here=Path(__file__).resolve().parent
cache=here.parents[1]/'analysis/cache/legacy/sites'
ref={f['name']:f for f in json.loads((cache/'catalog.json').read_bytes())['files']}
rows=[]
for item in ['Posts','Votes']:
    src=Path(sys.argv[1])/f'stackoverflow.com-{item}.7z'
    rec=ref[src.name]
    dig,extra=hashlib.sha1(),hashlib.sha256()
    with src.open('rb') as f:
        while b:=f.read(4*1024*1024):dig.update(b);extra.update(b)
    assert src.stat().st_size==int(rec['size']) and dig.hexdigest()==rec['sha1']
    rows.append([src.name,src.stat().st_size,datetime.fromtimestamp(int(rec['mtime']),timezone.utc).isoformat(),dig.hexdigest(),extra.hexdigest()])
    print(rows[-1],flush=True)
(here/'results').mkdir(exist_ok=True)
with (here/'results/archive.csv').open('w',newline='',encoding='utf8') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow('archive bytes catalog_utc sha1 sha256'.split());w.writerows(rows)
