"""Download two original public 2024 Stack Exchange data files. Verify catalog metadata and extract four fixed XML members."""
import hashlib,requests,time,json,subprocess,os,shutil
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
d=Path('analysis/cache/legacy/sites')
d.mkdir(exist_ok=True,parents=True)
base='https://archive.org'
catalog=d/'catalog.json'
def stream(url,target,expected=None):
    for i in range(5):
        try:
            with requests.get(url,timeout=(15,100),stream=True) as r:
                r.raise_for_status()
                temp=target.with_suffix('.partial')
                with temp.open('wb') as h:
                    for part in r.iter_content(2**20):h.write(part)
                if expected:assert temp.stat().st_size==expected
                assert not target.exists()
                temp.rename(target)
                return
        except (requests.RequestException,AssertionError) as err:
            print(err,flush=True)
            if i>=4:raise
            time.sleep(i+2)
if not catalog.exists():stream(base+'/metadata/stackexchange',catalog)
metadata=json.loads(catalog.read_bytes())
members=['Posts.xml','Comments.xml','PostHistory.xml','Votes.xml']
manifest=Path('legacy_study/results/external_sources.json')
previous=json.loads(manifest.read_text()) if manifest.exists() else {}
info={}
for site in ['softwareengineering','codereview']:
    name=site+'.stackexchange.com.7z'
    rec=next(t for t in metadata['files'] if t['name']==name)
    assert '2024-04'==time.strftime('%Y-%m',time.gmtime(int(rec['mtime'])))
    url=base+'/download/stackexchange/'+name
    info[site]=dict(url=url,**{k:rec[k] for k in ('size','mtime','sha1')})
    print(info[site],flush=True)
    file=d/name
    if not file.exists():stream(url,file,int(rec['size']))
    for algo in ['sha1','sha256']:
        with file.open('rb') as h:digest=hashlib.file_digest(h,algo).hexdigest()
        if algo=='sha1':assert digest==rec['sha1']
        info[site][algo]=digest
    if previous:assert info[site]==previous[site]
    sitepath=d/site
    sitepath.mkdir(exist_ok=True)
    if not (sitepath/'complete.txt').exists():
        subprocess.run(['tar','-xf',str(file),'-C',str(sitepath),*members],check=True)
        assert all((sitepath/m).stat().st_size>10000 for m in members)
        (sitepath/'complete.txt').write_text(digest)
    print('verified',site,flush=True)
manifest.write_text(json.dumps(info,indent=2)+'\n',encoding='utf8')
