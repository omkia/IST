"""Verify retained inputs and distinguish catalog records from locally recomputed hashes."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,csv,json,os
os.chdir(Path(__file__).resolve().parents[2])
C=Path('analysis/cache/legacy/sites')
D=Path('legacy_study/evidence/results')
M={r['name']:r for r in json.loads((C/'catalog.json').read_bytes())['files']}
B={r['source']:r for r in csv.DictReader(Path('analysis/validation/source_manifest.csv').open(encoding='utf-8-sig'))}
def hashfile(p,algo):
    with p.open('rb') as f:return hashlib.file_digest(f,algo).hexdigest()
report=[]
for name in ['stackoverflow.com-Posts.7z','stackoverflow.com-Votes.7z','codereview.stackexchange.com.7z','softwareengineering.stackexchange.com.7z']:
    info=M[name]
    ts=datetime.fromtimestamp(int(info['mtime']),timezone.utc).isoformat()
    assert ts.startswith('2024-04-0')
    h=''
    if not name.startswith('stackoverflow.com'):
        p=C/name
        assert p.stat().st_size==int(info['size']) and hashfile(p,'sha1')==info['sha1']
        h=hashfile(p,'sha256')
    report.append([name,ts,info['size'],info['sha1'],h,'archive verified' if h else 'catalog only',''])
for name,n in [('posts',59705427),('votes',238984011)]:
    p=Path('results/nnn')/(name+'.csv')
    h=hashfile(p,'sha256')
    assert h==B[p.as_posix()]['sha256'] and p.stat().st_size==int(B[p.as_posix()]['bytes'])
    t=(p.parent/(name+'_summary.txt')).read_text(encoding='utf8')
    assert ('kept '+str(n)) in t and 'max_creation 2024-03-31' in t
    report.append([p.name,'',p.stat().st_size,'',h,'retained CSV verified',n])
with (D/'provenance.csv').open('w',encoding='utf8',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['input','catalog_modified_utc','bytes','catalog_sha1','local_sha256','basis','retained_rows']);w.writerows(report)
print('Two archive and two CSV digests verified. Stack Overflow compressed files identified from catalog.')
