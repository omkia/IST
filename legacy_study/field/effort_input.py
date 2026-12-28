"""Aggregate independent archival effort and verify a fixed sample of current public timesheets."""
import json,hashlib,os,pandas as pd,duckdb,numpy as np
from pathlib import Path
D=Path(__file__).resolve().parent
r=D/'results'
p=D.parents[1]/'analysis/cache/legacy/field'
def read(name):return json.loads((p/name).read_bytes())
meta=read('itemlet.json')
for name in ['itemlet_dataset.parquet','extraction_pipeline.ipynb','data_dictionary.csv']:
    f=p/('itemlet.parquet' if name.endswith('.parquet') else name)
    expected=next(v['checksum'] for v in meta['files'] if v['key']==name)
    assert 'md5:'+hashlib.md5(f.read_bytes()).hexdigest()==expected
db=duckdb.connect()
db.execute("set timezone='UTC'")
db.execute(f"""create view archive as select * from '{(p/'itemlet.parquet').as_posix()}'""")
x=db.execute("""select issue_key,project_key as project,year(created::timestamptz) as yr,coalesce("Total Time Logged (hours)",0) as h,
    "Worklog Count" as entries,coalesce(resolution_name='Fixed',false) as fixed,
    coalesce("Reopen Count"=0,false) as clean, resolutiondate is not null as dated, resolution_name is null as unresolved,
    coalesce(status_statusCategory_name='Done',false) as complete from archive where issuetype_name='Bug' and
    year(created::timestamptz) between 2015 and 2023""").df()
assert x.issue_key.is_unique and x.project.notna().all() and (x.h>=0).all() and x.loc[x.h>0,'entries'].gt(0).all()
def summarize(a):
    t=a[a.h>0]
    return [len(a),int(a.fixed.sum()),len(t),t.h.sum(),int(t.fixed.sum()),int((t.fixed&t.clean).sum()),int((t.fixed&t.dated).sum()),int((t.fixed&t.complete).sum()),int((t.fixed&(t.h<=80)).sum()),t.h[t.h<=80].sum(),int(t.unresolved.sum()),int((t.h>80).sum())]
out=[]
for k,a in x.groupby('project'):
    out.append([k]+summarize(a))
u=pd.DataFrame(out,columns='project bugs all_fixed timed hours fixed clean dated done fixed80 hours80 unresolved over80'.split())
u.to_csv(r/'project_totals.csv',index=False,lineterminator='\n',float_format='%.14g')
print('field duration audit',db.execute("""select count(*), countif(worklog_total>0),countif(worklog_total>0 and worklog_total="Worklog Count"),countif("Total Time Logged (hours)">0) from archive""").fetchall())
valid=[];cloud=[]
for site in ['MOSIP','OLMIS','OKAPI']:
    y=read(site+'_sample.json')
    v=x[(x.project==site)&(x.h>0)].sort_values('issue_key').iloc[1:]
    selected=sorted(v.issue_key,key=lambda t:hashlib.sha256((t+'field2026').encode()).hexdigest())[:20]
    assert selected==[a[0] for a in y]
    valid.append([site,len(y),sum(v[5] for v in y),sum(a[3] is not None and abs(a[1]*3600-a[3])<=1 for a in y),sum(a[5] and a[2]==a[4] for a in y)])
    z=read(site+'_search.json')
    t=[a for a in z if a['seconds'] and a['seconds']>0]
    cloud.append([site if site!='OKAPI' else 'FOLIO',len(z),len(t),sum(a['seconds'] for a in t),sum(a['resolution']=='Fixed' for a in t),sum(a['resolution']=='Done' for a in t),sum(a['resolution']==None for a in t)])
pd.DataFrame(valid,columns='project drawn found time_match resolution_match'.split()).to_csv(r/'external_check.csv',index=False,lineterminator='\n')
pd.DataFrame(cloud,columns='instance_or_project searched positive seconds fixed done unresolved'.split()).to_csv(r/'cloud_search.csv',index=False,lineterminator='\n')
direct=db.execute("""select count(*), countif("Total Time Logged (hours)">0),sum("Total Time Logged (hours)"),
 countif(resolution_name='Fixed' and "Total Time Logged (hours)">0)
 from archive where issuetype_name='Bug' and year(created::timestamptz) between 2015 and 2023""").fetchone()
assert np.allclose(direct,u[['bugs','timed','hours','fixed']].sum())
print(direct,valid,cloud)
