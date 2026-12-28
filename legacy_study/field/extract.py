"""Stream complete records from the fixed archive prefix, retain only reduced research fields in the private cache."""
from pathlib import Path
import sys,zlib,hashlib,struct,csv,re,collections,datetime,json
D=Path(__file__).resolve().parent
cache=D.parents[1]/'analysis/cache/legacy/field'
sys.path.insert(0,str(cache/'py'))
import bson
UTC=datetime.timezone.utc
def stamp(x):
    return datetime.datetime.fromisoformat(x).astimezone(UTC).isoformat() if x else ''
def docs():
    outer=zlib.decompressobj(-15);inner=zlib.decompressobj(31)
    left=b''
    for row in csv.DictReader((D/'results/ranges.csv').open()):
        i=int(row['part'])
        data=(cache/('first.part' if i==0 else f'jira{i:03d}.part')).read_bytes()
        assert hashlib.sha256(data).hexdigest()==row['sha256']
        if i==0:
            assert b'mongodump-JiraReposAnon.archive' in data[473653:473765]
            data=data[473765:]
        b=left+inner.decompress(outer.decompress(data))
        j=4 if i==0 else 0
        while j+4<=len(b):
            n=struct.unpack_from('<i',b,j)[0]
            if n==-1:j+=4;continue
            assert 4<n<17*1024**2
            if j+n>len(b):break
            x=bson.decode(b[j:j+n]);j+=n
            if 'collection' in x:
                col=x['collection'];continue
            if 'fields' in x:yield col,x
            else:assert 'concurrent_collections' in x
        left=b[j:]
    print('unused bytes of final incomplete message',len(left),flush=True)
def extract():
    counts=collections.Counter()
    refs=[]
    with (cache/'jira_issues.csv').open('w',newline='',encoding='utf8') as fp:
        w=csv.writer(fp,lineterminator='\n');w.writerow('repo key created updated project kind resolution resolved seconds reopened'.split())
        for col,x in docs():
            counts[col]+=1
            f=x['fields']
            changes=(x.get('changelog') or {}).get('histories',[])
            reopened=any(v.get('field')=='status' and str(v.get('toString')).lower()=='reopened' for a in changes for v in a.get('items',[]))
            w.writerow([col,x['key'],stamp(f['created']),stamp(f['updated']),f['project']['key'],f['issuetype']['name'],(f.get('resolution') or {}).get('name',''),stamp(f.get('resolutiondate')),f.get('timespent'),int(reopened)])
            for where,body,ts in [('description',(f.get('summary') or '')+' '+(f.get('description') or ''),f['created'])]+[('comment',a.get('body') or '',a['created']) for a in (f.get('comments') or [])]:
                if 'stackoverflow.com' in body.lower():
                    refs.append(dict(repo=col,key=x['key'],where=where,ts=stamp(ts),body=body))
    (cache/'jira_refs.json').write_text(json.dumps(refs,ensure_ascii=False),encoding='utf8')
    print(counts,len(refs))
if __name__=='__main__':extract()
