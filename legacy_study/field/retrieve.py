"""Fetch only a predetermined 128 MiB compressed prefix (16 ranges). Never claim a complete Jira frame."""
from pathlib import Path
import requests,time,hashlib,concurrent.futures as cf,os,csv
root=Path(__file__).resolve().parents[2]
work=root/'analysis/cache/legacy/field'
work.mkdir(exist_ok=True,parents=True)
base='https://zenodo.org/api/records/15719919/files/2025-06-23%20ThePublicJiraDataset.zip/content'
step=8388608
def one(i):
    f=work/('first.part' if not i else f'jira{i:03d}.part')
    for j in range(6):
        if f.exists() and f.stat().st_size==step:break
        try:
            a=i*step;b=a+step-1
            r=requests.get(base,headers={'Range':f'bytes={a}-{b}'},timeout=(12,105))
            if r.status_code==429:
                time.sleep(int(r.headers.get('Retry-After','60')));continue
            r.raise_for_status()
            assert r.status_code==206 and r.headers['Content-Range']==f'bytes {a}-{b}/5813135238',r.headers.get('Content-Range')
            assert len(r.content)==step
            f.write_bytes(r.content)
            print('obtained',i,flush=True)
            break
        except Exception as e:
            print(i,str(e)[:110],flush=True);time.sleep(3*(j+1))
    assert f.stat().st_size==step
    return (i,i*step,step,hashlib.sha256(f.read_bytes()).hexdigest())
with cf.ThreadPoolExecutor(4) as pool:out=list(pool.map(one,range(16)))
assert len({t[-1] for t in out})==16
with (Path(__file__).parent/'results/ranges.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(['part','start_byte','n_bytes','sha256']);w.writerows(out)
