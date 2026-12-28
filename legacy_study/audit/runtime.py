"""Download an isolated official CPython archive into the private working cache. Do not install it."""
import os,hashlib,time,requests,zipfile,base64,json
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[2])
d=Path('analysis/cache/legacy/review/cpython')
d.mkdir(parents=True,exist_ok=True)
url='https://www.python.org/ftp/python/3.12.1/python-3.12.1-embed-amd64.zip'
def get(s):
    for i in range(4):
        try:
            r=requests.get(url+s,timeout=40)
            r.raise_for_status()
            return r.content
        except requests.RequestException:
            if i==3:raise
            time.sleep(i+1)
data=get('')
assert hashlib.md5(data,usedforsecurity=False).hexdigest()=='019788d34af2c60a7be45bf8273e361f'
s=json.loads(get('.sigstore'))
dg=s['messageSignature']['messageDigest']
assert dg['algorithm']=='SHA2_256' and hashlib.sha256(data).digest()==base64.b64decode(dg['digest'])
print('SHA256 matches the digest in the release sidecar',hashlib.sha256(data).hexdigest())
(d/'dist.zip').write_bytes(data)
with zipfile.ZipFile(d/'dist.zip') as archive:
    assert all((d/f).resolve().is_relative_to(d.resolve()) for f in archive.namelist())
    archive.extractall(d)
