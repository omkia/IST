"""Trace one public issue through component tags. Read only, no checkout or execution of external code."""
from pathlib import Path
import subprocess as sp, requests,hashlib,csv,re,datetime,json
C=Path('analysis/cache/legacy/bridge')
O=Path(__file__).parent/'data'
def git(*args):
    return sp.check_output(['git','-C',str(C/'olm.git'),*args]).decode('utf8')
rows=[]
for rel in ['3.3.0','3.3.1']:
    uri='https://raw.githubusercontent.com/OpenLMIS/openlmis-ref-distro/v'+rel+'/.env'
    response=requests.get(uri,timeout=30)
    response.raise_for_status()
    version=re.search(r'^OL_REQUISITION_VERSION=([.0-9]+)',response.text,flags=re.M)[1]
    rev=git('rev-parse','v'+version+'^{}').strip()
    changes=git('log','--format=%H','--grep=OLMIS-4728','v6.0.0..'+rev).splitlines()
    def exists(s):
        return bool(git('log','-1','--format=%H','-S'+s,rev,'--','src').strip()) and sp.run(['git','-C',str(C/'olm.git'),'grep','-q','-F',s,rev,'--','src']).returncode==0
    source=git('show',rev+':src/main/java/org/openlmis/requisition/domain/requisition/Requisition.java')
    rows.append([rel,version,rev,len(changes),int('@Version' in source),
                 int(exists('shouldFailSavingRequisitionWithTheSameVersionTwice')),
                 int(exists('shouldFailValidationIfVersionsAreDifferent')),hashlib.sha256(response.content).hexdigest()])
    print(rows[-1])
ticket=next(r['fields'] for r in json.loads((C/'openlmis.json').read_bytes()) if r['key']=='OLMIS-4728')
def date(t):return datetime.datetime.fromisoformat(t)
refs=[c for c in ticket['comment']['comments'] if 'stackoverflow.com' in c['body']]
logs=ticket['worklog']['worklogs']
assert len(refs)==1 and len(logs)==16 and sum(r['timeSpentSeconds'] for r in logs)==59*3600
assert date(refs[0]['updated'])<min(date(r['started']) for r in logs)
with (O/'patch.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow('distribution component commit changes version_annotation stale_test mismatched_header_test config_sha256'.split())
    w.writerows(rows)
