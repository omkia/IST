"""Obtain/verify the Zenodo release. Record checksums of the locally minimized public query results."""
from pathlib import Path
import sys,json,time,csv,hashlib,requests,os
D=Path(__file__).resolve().parent
cache=D.parents[1]/'analysis/cache/legacy/field'
cache.mkdir(parents=True,exist_ok=True)
os.chdir(cache)
def get(url,target):
    if Path(target).exists():return
    for i in range(5):
        try:
            r=requests.get(url,timeout=(20,180))
            if r.status_code==429:
                time.sleep(int(r.headers.get('Retry-After','60')));continue
            r.raise_for_status()
            Path(target).write_bytes(r.content)
            return
        except requests.RequestException:time.sleep(2+i)
    raise RuntimeError(url)
for id,name in [(15719919,'jira.json'),(19411554,'itemlet.json')]:
    get('https://zenodo.org/api/records/'+str(id),name)
    assert json.loads(Path(name).read_bytes())['doi'].endswith(str(id))
for k in ['itemlet_dataset.parquet','extraction_pipeline.ipynb','data_dictionary.csv']:
    f='itemlet.parquet' if k.endswith('parquet') else k
    get('https://zenodo.org/records/19411554/files/'+k+'?download=1',f)
    ent=next(v for v in json.loads(Path('itemlet.json').read_bytes())['files'] if v['key']==k)
    assert Path(f).stat().st_size==ent['size']
    assert 'md5:'+hashlib.md5(Path(f).read_bytes()).hexdigest()==ent['checksum']
if '--manifest' in sys.argv:
    (D/'results').mkdir(exist_ok=True)
    with (D/'results/snapshots.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(['input','bytes','sha256'])
        for name in ['itemlet.parquet','extraction_pipeline.ipynb','data_dictionary.csv','issues.json','merge_requests.json','integrations.csv','MOSIP_search.json','OLMIS_search.json','OKAPI_search.json','MOSIP_sample.json','OLMIS_sample.json','OKAPI_sample.json','jira_issues.csv','jira_refs.json']:
            path=Path(name)
            with path.open('rb') as h:w.writerow([name,path.stat().st_size,hashlib.file_digest(h,'sha256').hexdigest()])
    print('14 checksums')
