"""One selected question requires the December 2023 release of NumPy. Private portable runtime only."""
from pathlib import Path
import requests,hashlib,time,io,zipfile
import os
os.chdir(Path(__file__).resolve().parents[2])
d=Path('analysis/cache/legacy/review/cpython')
def get(url):
    for i in range(5):
        try:
            r=requests.get(url,timeout=60)
            r.raise_for_status()
            return r
        except requests.RequestException:
            if i>=4:raise
            time.sleep(i+1)
meta=get('https://pypi.org/pypi/numpy/1.26.2/json').json()
f=next(x for x in meta['urls'] if x['filename']=='numpy-1.26.2-cp312-cp312-win_amd64.whl')
assert f['upload_time']<'2024' and f['url'].startswith('https://files.pythonhosted.org/')
whl=get(f['url']).content
assert hashlib.sha256(whl).hexdigest()==f['digests']['sha256']
print(f['upload_time'],f['filename'],f['digests']['sha256'])
with zipfile.ZipFile(io.BytesIO(whl)) as z:
    assert all((d/k).resolve().is_relative_to(d.resolve()) for k in z.namelist())
    for k in z.namelist():
        if k.startswith(('numpy/','numpy.libs/','numpy-1.26.2.dist-info/')):z.extract(k,d)
