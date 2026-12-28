"""Freeze independent passes and prepare a masked, group-free disagreement file."""
import csv,hashlib,json,sys,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[2])
d=Path('analysis/cache/legacy/review');o=Path('legacy_study/audit/results')
labels=['valid','limited','incorrect','indeterminate','unavailable']
def loadcsv(f):return list(csv.DictReader(f.open(encoding='utf-8-sig',newline='')))
def read(n):
    path=d/f'pass{n}/decisions.tsv'
    data=list(csv.DictReader(path.open(encoding='utf-8-sig',newline=''),delimiter='\t',quoting=csv.QUOTE_NONE))
    order=[z['case'] for z in loadcsv(d/f'rater_{n}.csv')]
    assert len(data)==180 and len({z['case'] for z in data})==180
    assert set(r['case'] for r in data)==set(order)
    for r in data:
        assert len(r)==6 and None not in r and all(x and x.strip() for x in r.values()),r['case']
        assert r['status'] in labels and r['evidence'] in ['checked','reference','uncertain'],(r['case'],r['evidence'],r['status'])
    return data,hashlib.sha256(path.read_bytes()).hexdigest(),order==[z['case'] for z in data]
def finalize():
    artifact=o/'freeze.csv'
    inputs=[]
    for n in (1,2):
        data,digest,order=read(n)
        inputs.append([f'pass{n}',len(data),digest,str(order)])
    for name in ['material.csv','pages.csv','versions.json']:
        inputs.append([name,'',hashlib.sha256((d/name).read_bytes()).hexdigest(),''])
    if artifact.exists():
        assert [x['sha256'] for x in loadcsv(artifact)]==[x[2] for x in inputs],'A frozen input changed'
    else:
        with artifact.open('x',encoding='utf8',newline='') as h:
            w=csv.writer(h,lineterminator='\n');w.writerow(['input','cases','sha256','order_preserved']);w.writerows(inputs)
    a,b=[{r['case']:r for r in read(n)[0]} for n in (1,2)]
    masked=json.loads((d/'masked.json').read_bytes())
    disputed=[k for k in sorted(a) if a[k]['status']!=b[k]['status']]
    def reasons(k):return '\n'.join(' '.join(t[k][field] for field in ('status','rationale','source')) for t in (a,b))
    (d/'contrast.txt').write_text('\n'.join(k+' '+masked[k].splitlines()[1][:100]+'\n'+reasons(k) for k in disputed),encoding='utf8')
    print(len(disputed),'disputed',inputs[:2])
if __name__=='__main__':finalize()
