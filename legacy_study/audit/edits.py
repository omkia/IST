"""Check reconstruction and retain separate follow-up edit indicators. Private records only."""
from revisions import review,cache,cut,csv,json,hashlib,dt
from collections import defaultdict,Counter
from pathlib import Path
end=int(dt.datetime(2026,1,1,tzinfo=dt.timezone.utc).timestamp())
o=Path('legacy_study/audit/results')
links=json.loads((review/'linked.json').read_bytes())
versions=json.loads((review/'versions.json').read_bytes())
raw=defaultdict(list)
for f in csv.DictReader((review/'pages.csv').open()):
    b=(cache/f['file']).read_bytes()
    assert hashlib.sha256(b).hexdigest()==f['sha256']
    for z in json.loads(b)['items']:
        if z.get('revision_number',0)>0:raw[z['post_id']].append(z)
rows=[];validation=Counter()
for record in links:
    code=record['case']
    fields=[code]
    for k,kind in [('a','answer'),('q','question')]:
        rev=sorted(raw[record[k]],key=lambda r:r['revision_number'])
        assert [r['revision_number'] for r in rev]==list(range(1,len(rev)+1))
        assert len(set(r['revision_guid'] for r in rev))==len(rev)
        assert all(r['post_type']==kind for r in rev)
        for key in ['body','title','tags']:
            records=[r for r in rev if key in r and r['creation_date']<cut]
            if not records:continue
            u=max(records,key=lambda r:(r['creation_date'],r['revision_number']))
            assert u['revision_guid']==versions[code][kind][key][0]
            validation[kind+'_'+key]+=1
        bodies=[r for r in rev if 'body' in r and r['creation_date']<end]
        assert bodies[0]['creation_date']<cut and all(a['creation_date']<=b['creation_date'] for a,b in zip(bodies,bodies[1:]))
        changes=[r for p,r in zip(bodies,bodies[1:]) if cut<=r['creation_date']<end and r['body']!=p['body']]
        fields.extend([int(bool(changes)),len(changes)])
    rows.append(fields)
with (review/'edits.csv').open('w',encoding='utf8',newline='') as h:
    w=csv.writer(h,lineterminator='\n');w.writerow('case edited revisions question_edited question_revisions'.split());w.writerows(rows)
print(validation,[sum(row[n] for row in rows) for n in range(1,5)])
